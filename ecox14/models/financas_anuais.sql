with compras as (
    select
        to_club_name_padrao as clube_id,
        transfer_year as ano,
        coalesce(sum(transfer_fee_num), 0.0) as gasto_contratacoes_eur,
        count(*) filter (where transfer_fee_num > 0) as qtd_contratacoes_pagas,
        count(*) as qtd_chegadas_total,
        round(avg(market_value_in_eur_num), 2) as valor_mercado_medio_chegadas_eur
    from {{ source('prata', 'transfers') }}
    where to_club_name_padrao is not null
    group by to_club_name_padrao, transfer_year
),

vendas as (
    select
        from_club_name_padrao as clube_id,
        transfer_year as ano,
        coalesce(sum(transfer_fee_num), 0.0) as receita_vendas_eur,
        count(*) filter (where transfer_fee_num > 0) as qtd_vendas_pagas,
        count(*) as qtd_saidas_total
    from {{ source('prata', 'transfers') }}
    where from_club_name_padrao is not null
    group by from_club_name_padrao, transfer_year
)

select
    coalesce(c.clube_id, v.clube_id) as clube_id,
    coalesce(c.ano, v.ano) as ano,
    coalesce(c.gasto_contratacoes_eur, 0.0) as gasto_contratacoes_eur,
    coalesce(c.qtd_contratacoes_pagas, 0) as qtd_contratacoes_pagas,
    coalesce(c.qtd_chegadas_total, 0) as qtd_chegadas_total,
    c.valor_mercado_medio_chegadas_eur,
    coalesce(v.receita_vendas_eur, 0.0) as receita_vendas_eur,
    coalesce(v.qtd_vendas_pagas, 0) as qtd_vendas_pagas,
    coalesce(v.qtd_saidas_total, 0) as qtd_saidas_total,
    coalesce(v.receita_vendas_eur, 0.0) - coalesce(c.gasto_contratacoes_eur, 0.0) as saldo_transferencias_eur,
    case when c.clube_id is not null then true else false end as tem_registro_chegadas_tm
from compras c
full outer join vendas v using (clube_id, ano)
order by ano, clube_id
