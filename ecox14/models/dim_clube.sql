with nomes_br as (
    select mandante_padrao as clube_id, mandante as nome_original
    from {{ source('prata', 'partidas') }}
    union all
    select visitante_padrao as clube_id, visitante as nome_original
    from {{ source('prata', 'partidas') }}
),

nome_canonico as (
    select
        clube_id,
        mode(nome_original) as nome_clube
    from nomes_br
    group by clube_id
),

ids_tm as (
    select
        to_club_name_padrao as clube_id,
        min(to_club_id) as transfermarkt_club_id
    from {{ source('prata', 'transfers') }}
    where to_club_name_padrao is not null
    group by to_club_name_padrao
)

select
    n.clube_id,
    n.nome_clube,
    t.transfermarkt_club_id
from nome_canonico n
left join ids_tm t using (clube_id)
order by n.clube_id
