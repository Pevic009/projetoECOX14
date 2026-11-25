"""Transformacoes SQL da camada Ouro originadas da tabela prata.transfers (Transfermarkt)."""

import logging

log = logging.getLogger(__name__)


def criar_financas_anuais(con):
    """Agrega prata.transfers por (clube_id, ano) calculando gastos, vendas e saldo."""
    con.execute("""
        CREATE OR REPLACE TABLE ouro.financas_anuais AS
        WITH compras AS (
            SELECT
                to_club_name_padrao AS clube_id,
                transfer_year AS ano,
                COALESCE(SUM(transfer_fee_num), 0.0) AS gasto_contratacoes_eur,
                COUNT(*) FILTER (WHERE transfer_fee_num > 0) AS qtd_contratacoes_pagas,
                COUNT(*) AS qtd_chegadas_total,
                ROUND(AVG(market_value_in_eur_num), 2) AS valor_mercado_medio_chegadas_eur
            FROM prata.transfers
            WHERE to_club_name_padrao IS NOT NULL
            GROUP BY to_club_name_padrao, transfer_year
        ),
        vendas AS (
            SELECT
                from_club_name_padrao AS clube_id,
                transfer_year AS ano,
                COALESCE(SUM(transfer_fee_num), 0.0) AS receita_vendas_eur,
                COUNT(*) FILTER (WHERE transfer_fee_num > 0) AS qtd_vendas_pagas,
                COUNT(*) AS qtd_saidas_total
            FROM prata.transfers
            WHERE from_club_name_padrao IS NOT NULL
            GROUP BY from_club_name_padrao, transfer_year
        )
        SELECT
            COALESCE(c.clube_id, v.clube_id) AS clube_id,
            COALESCE(c.ano, v.ano) AS ano,
            COALESCE(c.gasto_contratacoes_eur, 0.0) AS gasto_contratacoes_eur,
            COALESCE(c.qtd_contratacoes_pagas, 0) AS qtd_contratacoes_pagas,
            COALESCE(c.qtd_chegadas_total, 0) AS qtd_chegadas_total,
            c.valor_mercado_medio_chegadas_eur,
            COALESCE(v.receita_vendas_eur, 0.0) AS receita_vendas_eur,
            COALESCE(v.qtd_vendas_pagas, 0) AS qtd_vendas_pagas,
            COALESCE(v.qtd_saidas_total, 0) AS qtd_saidas_total,
            COALESCE(v.receita_vendas_eur, 0.0) - COALESCE(c.gasto_contratacoes_eur, 0.0) AS saldo_transferencias_eur,
            CASE WHEN c.clube_id IS NOT NULL THEN TRUE ELSE FALSE END AS tem_registro_chegadas_tm
        FROM compras c
        FULL OUTER JOIN vendas v USING (clube_id, ano)
        ORDER BY ano, clube_id
    """)
    total = con.execute("SELECT COUNT(*) FROM ouro.financas_anuais").fetchone()[0]
    log.info("Criada ouro.financas_anuais: %d linhas", total)
