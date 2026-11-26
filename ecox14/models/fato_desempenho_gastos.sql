with base_unificada as (
    select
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
        coalesce(f.gasto_contratacoes_eur, 0.0) as gasto_contratacoes_eur,
        coalesce(f.qtd_contratacoes_pagas, 0) as qtd_contratacoes_pagas,
        coalesce(f.qtd_chegadas_total, 0) as qtd_chegadas_total,
        f.valor_mercado_medio_chegadas_eur,
        coalesce(f.receita_vendas_eur, 0.0) as receita_vendas_eur,
        coalesce(f.qtd_vendas_pagas, 0) as qtd_vendas_pagas,
        coalesce(f.qtd_saidas_total, 0) as qtd_saidas_total,
        coalesce(f.saldo_transferencias_eur, 0.0) as saldo_transferencias_eur,
        case when coalesce(f.tem_registro_chegadas_tm, false) then false else true end as sem_registro_chegadas_tm
    from {{ ref('desempenho_anual') }} d
    left join {{ ref('financas_anuais') }} f using (clube_id, ano)
)

select
    *,
    round(gasto_contratacoes_eur / nullif(pontos, 0), 2) as custo_por_ponto_eur,
    round(
        gasto_contratacoes_eur * 100.0
        / nullif(sum(gasto_contratacoes_eur) over (partition by ano), 0),
        2
    ) as part_gasto_liga_pct,
    rank() over (partition by ano order by gasto_contratacoes_eur desc) as ranking_gasto
from base_unificada
order by ano, posicao
