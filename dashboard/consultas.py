"""Consultas SQL de leitura na camada Ouro (DuckDB em modo read_only) para o dashboard."""

from pathlib import Path
import duckdb

RAIZ = Path(__file__).resolve().parent.parent
BANCO = RAIZ / "dados" / "ouro" / "projeto.duckdb"


def _consultar(sql, parametros=None):
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        return con.execute(sql, parametros or []).df()
    finally:
        con.close()


def anos():
    """Lista todas as edicoes disponiveis do Brasileirao."""
    return _consultar(
        """
        select distinct ano
        from ouro.vw_desempenho_completo
        order by ano desc
        """
    )


def clubes():
    """Lista os clubes da dimensao em ordem alfabetica."""
    return _consultar(
        """
        select clube_id, nome_clube
        from ouro.dim_clube
        order by nome_clube
        """
    )


def tabela_temporada(ano):
    """Classificacao e indicadores financeiros de todos os clubes em uma temporada."""
    return _consultar(
        """
        select
            posicao,
            nome_clube,
            zona_tabela,
            pontos,
            vitorias,
            empates,
            derrotas,
            saldo_gols,
            aproveitamento_pct,
            round(gasto_contratacoes_eur / 1e6, 2) as gasto_mi_eur,
            round(receita_vendas_eur / 1e6, 2) as receita_mi_eur,
            round(saldo_transferencias_eur / 1e6, 2) as saldo_mi_eur,
            qtd_contratacoes_pagas,
            ranking_gasto,
            part_gasto_liga_pct,
            custo_por_ponto_eur
        from ouro.vw_desempenho_completo
        where ano = ?
        order by posicao
        """,
        [int(ano)],
    )


def historico_clube(clube_id):
    """Evolucao anual de desempenho e gastos de um clube especifico."""
    return _consultar(
        """
        select
            ano,
            posicao,
            zona_tabela,
            pontos,
            vitorias,
            saldo_gols,
            round(gasto_contratacoes_eur / 1e6, 2) as gasto_mi_eur,
            round(receita_vendas_eur / 1e6, 2) as receita_mi_eur,
            round(saldo_transferencias_eur / 1e6, 2) as saldo_mi_eur,
            ranking_gasto,
            part_gasto_liga_pct,
            custo_por_ponto_eur
        from ouro.vw_desempenho_completo
        where clube_id = ?
        order by ano
        """,
        [clube_id],
    )


def resumo_campeoes():
    """Lista os campeoes de cada edicao com seus gastos e ranking de investimento."""
    return _consultar(
        """
        select
            ano,
            nome_clube,
            pontos,
            vitorias,
            saldo_gols,
            round(gasto_contratacoes_eur / 1e6, 2) as gasto_mi_eur,
            round(receita_vendas_eur / 1e6, 2) as receita_mi_eur,
            round(saldo_transferencias_eur / 1e6, 2) as saldo_mi_eur,
            ranking_gasto,
            part_gasto_liga_pct
        from ouro.vw_desempenho_completo
        where posicao = 1
        order by ano
        """
    )


def gasto_medio_por_zona():
    """Compara media de gasto e pontos por faixa da tabela no periodo 2018-2025."""
    return _consultar(
        """
        select
            zona_tabela,
            count(*) as clube_temporadas,
            round(avg(pontos), 1) as media_pontos,
            round(avg(gasto_contratacoes_eur) / 1e6, 2) as gasto_medio_mi_eur,
            round(avg(part_gasto_liga_pct), 2) as media_part_gasto_pct
        from ouro.vw_desempenho_completo
        group by zona_tabela
        order by media_pontos desc
        """
    )
