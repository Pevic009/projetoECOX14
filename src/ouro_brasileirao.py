"""Transformacoes SQL da camada Ouro originadas da tabela prata.partidas (Brasileirao)."""

import logging

log = logging.getLogger(__name__)


def criar_desempenho_anual(con):
    """Agrega prata.partidas por (clube_id, ano) e calcula classificacao e zona na tabela."""
    con.execute("""
        CREATE OR REPLACE TABLE ouro.desempenho_anual AS
        WITH jogos_por_clube AS (
            -- Perspectiva do mandante
            SELECT
                ano_campeonato AS ano,
                mandante_padrao AS clube_id,
                mandante_Placar AS gols_pro,
                visitante_Placar AS gols_contra,
                CASE WHEN mandante_Placar > visitante_Placar THEN 1 ELSE 0 END AS vitoria,
                CASE WHEN mandante_Placar = visitante_Placar THEN 1 ELSE 0 END AS empate,
                CASE WHEN mandante_Placar < visitante_Placar THEN 1 ELSE 0 END AS derrota
            FROM prata.partidas
            UNION ALL
            -- Perspectiva do visitante
            SELECT
                ano_campeonato AS ano,
                visitante_padrao AS clube_id,
                visitante_Placar AS gols_pro,
                mandante_Placar AS gols_contra,
                CASE WHEN visitante_Placar > mandante_Placar THEN 1 ELSE 0 END AS vitoria,
                CASE WHEN visitante_Placar = mandante_Placar THEN 1 ELSE 0 END AS empate,
                CASE WHEN visitante_Placar < mandante_Placar THEN 1 ELSE 0 END AS derrota
            FROM prata.partidas
        ),
        resumo AS (
            SELECT
                clube_id,
                ano,
                COUNT(*) AS jogos,
                SUM(vitoria) AS vitorias,
                SUM(empate) AS empates,
                SUM(derrota) AS derrotas,
                SUM(vitoria) * 3 + SUM(empate) AS pontos,
                SUM(gols_pro) AS gols_pro,
                SUM(gols_contra) AS gols_contra,
                SUM(gols_pro) - SUM(gols_contra) AS saldo_gols,
                ROUND((SUM(vitoria) * 3 + SUM(empate)) * 100.0 / (COUNT(*) * 3), 2) AS aproveitamento_pct
            FROM jogos_por_clube
            GROUP BY clube_id, ano
        ),
        classificacao AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY ano
                    ORDER BY pontos DESC, vitorias DESC, saldo_gols DESC, gols_pro DESC, clube_id ASC
                ) AS posicao
            FROM resumo
        )
        SELECT
            clube_id,
            ano,
            posicao,
            CASE
                WHEN posicao = 1 THEN 'Campeao'
                WHEN posicao <= 4 THEN 'G4'
                WHEN posicao >= 17 THEN 'Z4'
                ELSE 'Meio'
            END AS zona_tabela,
            jogos,
            pontos,
            vitorias,
            empates,
            derrotas,
            gols_pro,
            gols_contra,
            saldo_gols,
            aproveitamento_pct
        FROM classificacao
        ORDER BY ano, posicao
    """)
    total = con.execute("SELECT COUNT(*) FROM ouro.desempenho_anual").fetchone()[0]
    log.info("Criada ouro.desempenho_anual: %d linhas", total)
