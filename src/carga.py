"""Carga da camada Prata para o DuckDB e construcao da camada Ouro em esquema estrela."""

import logging
import duckdb

import config
import ouro_brasileirao
import ouro_transfers

log = logging.getLogger(__name__)


def conectar():
    """Abre (ou cria) o arquivo do banco DuckDB na camada Ouro."""
    config.OURO.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(config.BANCO))
    log.info("Conectado ao banco: %s", config.BANCO)
    return con


def criar_esquemas(con):
    """Garante a existencia dos esquemas prata e ouro no banco."""
    con.execute("CREATE SCHEMA IF NOT EXISTS prata")
    con.execute("CREATE SCHEMA IF NOT EXISTS ouro")


def carregar_prata(con):
    """Carrega os arquivos Parquet da camada Prata para o esquema prata."""
    tabelas = {
        "partidas": config.PRATA / "partidas.parquet",
        "transfers": config.PRATA / "transfers.parquet",
    }

    for nome, caminho in tabelas.items():
        if not caminho.exists():
            raise FileNotFoundError(f"Arquivo da Prata nao encontrado: {caminho}")
        caminho_sql = caminho.as_posix()
        con.execute(f"""
            CREATE OR REPLACE TABLE prata.{nome} AS
            SELECT * FROM read_parquet('{caminho_sql}')
        """)
        total = um_valor(con, f"SELECT COUNT(*) FROM prata.{nome}")
        log.info("Carregada prata.%s: %d linhas", nome, total)


def construir_ouro(con):
    """Orquestra as agregacoes por fonte e monta o esquema estrela no esquema ouro."""
    # 1. Agregacoes especificas de cada fonte
    ouro_brasileirao.criar_desempenho_anual(con)
    ouro_transfers.criar_financas_anuais(con)

    # 2. Dimensao de clubes (1 linha por clube da Serie A entre 2018 e 2025)
    con.execute("""
        CREATE OR REPLACE TABLE ouro.dim_clube AS
        WITH nomes_br AS (
            SELECT mandante_padrao AS clube_id, mandante AS nome_original
            FROM prata.partidas
            UNION ALL
            SELECT visitante_padrao AS clube_id, visitante AS nome_original
            FROM prata.partidas
        ),
        nome_canonico AS (
            SELECT
                clube_id,
                MODE(nome_original) AS nome_clube
            FROM nomes_br
            GROUP BY clube_id
        ),
        ids_tm AS (
            SELECT
                to_club_name_padrao AS clube_id,
                MIN(to_club_id) AS transfermarkt_club_id
            FROM prata.transfers
            WHERE to_club_name_padrao IS NOT NULL
            GROUP BY to_club_name_padrao
        )
        SELECT
            n.clube_id,
            n.nome_clube,
            t.transfermarkt_club_id
        FROM nome_canonico n
        LEFT JOIN ids_tm t USING (clube_id)
        ORDER BY n.clube_id
    """)

    # 3. Tabela fato (grao: 1 linha por clube e edicao do Brasileirao, 2018 a 2025)
    con.execute("""
        CREATE OR REPLACE TABLE ouro.fato_desempenho_gastos AS
        WITH base_unificada AS (
            SELECT
                d.clube_id,
                d.ano,
                d.posicao,
                d.zona_tabela,
                d.jogos,
                d.pontos,
                d.vitorias,
                d.empates,
                d.derrotas,
                d.gols_pro,
                d.gols_contra,
                d.saldo_gols,
                d.aproveitamento_pct,
                COALESCE(f.gasto_contratacoes_eur, 0.0) AS gasto_contratacoes_eur,
                COALESCE(f.qtd_contratacoes_pagas, 0) AS qtd_contratacoes_pagas,
                COALESCE(f.qtd_chegadas_total, 0) AS qtd_chegadas_total,
                f.valor_mercado_medio_chegadas_eur,
                COALESCE(f.receita_vendas_eur, 0.0) AS receita_vendas_eur,
                COALESCE(f.qtd_vendas_pagas, 0) AS qtd_vendas_pagas,
                COALESCE(f.qtd_saidas_total, 0) AS qtd_saidas_total,
                COALESCE(f.saldo_transferencias_eur, 0.0) AS saldo_transferencias_eur,
                CASE WHEN COALESCE(f.tem_registro_chegadas_tm, FALSE) THEN FALSE ELSE TRUE END AS sem_registro_chegadas_tm
            FROM ouro.desempenho_anual d
            LEFT JOIN ouro.financas_anuais f USING (clube_id, ano)
        )
        SELECT
            *,
            ROUND(gasto_contratacoes_eur / NULLIF(pontos, 0), 2) AS custo_por_ponto_eur,
            ROUND(
                gasto_contratacoes_eur * 100.0
                / NULLIF(SUM(gasto_contratacoes_eur) OVER (PARTITION BY ano), 0),
                2
            ) AS part_gasto_liga_pct,
            RANK() OVER (PARTITION BY ano ORDER BY gasto_contratacoes_eur DESC) AS ranking_gasto
        FROM base_unificada
        ORDER BY ano, posicao
    """)

    # 4. View achatada juntando fato e dimensao para consulta direta
    con.execute("""
        CREATE OR REPLACE VIEW ouro.vw_desempenho_completo AS
        SELECT
            f.*,
            d.nome_clube,
            d.transfermarkt_club_id
        FROM ouro.fato_desempenho_gastos f
        JOIN ouro.dim_clube d USING (clube_id)
    """)

    log.info("Camada Ouro construida no DuckDB (dim_clube, fato_desempenho_gastos, vw_desempenho_completo)")


def um_valor(con, sql):
    """Executa uma consulta escalar e devolve o primeiro valor."""
    return con.execute(sql).fetchone()[0]


def conferir(con):
    """Executa as consultas de validacao de grao, orfaos e cobertura da camada Ouro."""
    total_dim = um_valor(con, "SELECT COUNT(*) FROM ouro.dim_clube")
    total_fato = um_valor(con, "SELECT COUNT(*) FROM ouro.fato_desempenho_gastos")
    total_view = um_valor(con, "SELECT COUNT(*) FROM ouro.vw_desempenho_completo")

    grao_repetido = um_valor(con, """
        SELECT COUNT(*) FROM (
            SELECT clube_id, ano, COUNT(*)
            FROM ouro.fato_desempenho_gastos
            GROUP BY clube_id, ano
            HAVING COUNT(*) > 1
        )
    """)

    orfaos = um_valor(con, """
        SELECT COUNT(*)
        FROM ouro.fato_desempenho_gastos f
        LEFT JOIN ouro.dim_clube d USING (clube_id)
        WHERE d.clube_id IS NULL
    """)

    jogos_fora_38 = um_valor(con, """
        SELECT COUNT(*)
        FROM ouro.fato_desempenho_gastos
        WHERE jogos != 38
    """)

    sem_tm = um_valor(con, """
        SELECT COUNT(*)
        FROM ouro.fato_desempenho_gastos
        WHERE sem_registro_chegadas_tm
    """)

    log.info("Conferencia Ouro -> dim_clube: %d | fato: %d | view: %d", total_dim, total_fato, total_view)
    log.info("Pares (clube_id, ano) repetidos na fato: %d", grao_repetido)
    log.info("Fatos orfaos sem dim_clube: %d", orfaos)
    log.info("Clubes/temporadas com jogos != 38: %d", jogos_fora_38)
    log.info("Clubes/temporadas sem registro de chegadas no Transfermarkt: %d", sem_tm)

    if grao_repetido > 0 or orfaos > 0 or jogos_fora_38 > 0:
        log.warning("ATENCAO: conferencia da camada Ouro encontrou inconsistencias!")


def main():
    con = conectar()
    try:
        criar_esquemas(con)
        carregar_prata(con)
        # construir_ouro(con)  <- agora a construcao da camada Ouro e feita pelo dbt (ecox14/)
        existe_ouro = um_valor(con, """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'ouro' AND table_name = 'fato_desempenho_gastos'
        """)
        if existe_ouro:
            conferir(con)
        else:
            log.info("Tabelas da Ouro ainda nao existem; serao criadas na etapa modelagem (dbt).")
    finally:
        con.close()


if __name__ == "__main__":
    config.configurar_log()
    main()
