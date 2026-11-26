with jogos_por_clube as (
    -- Perspectiva do mandante
    select
        ano_campeonato as ano,
        mandante_padrao as clube_id,
        mandante_Placar as gols_pro,
        visitante_Placar as gols_contra,
        case when mandante_Placar > visitante_Placar then 1 else 0 end as vitoria,
        case when mandante_Placar = visitante_Placar then 1 else 0 end as empate,
        case when mandante_Placar < visitante_Placar then 1 else 0 end as derrota
    from {{ source('prata', 'partidas') }}

    union all

    -- Perspectiva do visitante
    select
        ano_campeonato as ano,
        visitante_padrao as clube_id,
        visitante_Placar as gols_pro,
        mandante_Placar as gols_contra,
        case when visitante_Placar > mandante_Placar then 1 else 0 end as vitoria,
        case when visitante_Placar = mandante_Placar then 1 else 0 end as empate,
        case when visitante_Placar < mandante_Placar then 1 else 0 end as derrota
    from {{ source('prata', 'partidas') }}
),

resumo as (
    select
        clube_id,
        ano,
        count(*) as jogos,
        sum(vitoria) as vitorias,
        sum(empate) as empates,
        sum(derrota) as derrotas,
        sum(vitoria) * 3 + sum(empate) as pontos,
        sum(gols_pro) as gols_pro,
        sum(gols_contra) as gols_contra,
        sum(gols_pro) - sum(gols_contra) as saldo_gols,
        round((sum(vitoria) * 3 + sum(empate)) * 100.0 / (count(*) * 3), 2) as aproveitamento_pct
    from jogos_por_clube
    group by clube_id, ano
),

classificacao as (
    select
        *,
        row_number() over (
            partition by ano
            order by pontos desc, vitorias desc, saldo_gols desc, gols_pro desc, clube_id asc
        ) as posicao
    from resumo
)

select
    clube_id,
    ano,
    posicao,
    case
        when posicao = 1 then 'Campeao'
        when posicao <= 4 then 'G4'
        when posicao >= 17 then 'Z4'
        else 'Meio'
    end as zona_tabela,
    jogos,
    pontos,
    vitorias,
    empates,
    derrotas,
    gols_pro,
    gols_contra,
    saldo_gols,
    aproveitamento_pct
from classificacao
order by ano, posicao
