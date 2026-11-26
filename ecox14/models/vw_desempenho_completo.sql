{{ config(materialized='view') }}

select
    f.*,
    d.nome_clube,
    d.transfermarkt_club_id
from {{ ref('fato_desempenho_gastos') }} f
join {{ ref('dim_clube') }} d using (clube_id)
