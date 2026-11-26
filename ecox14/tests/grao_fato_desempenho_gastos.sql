-- Passa quando devolve ZERO linhas: garante que nao ha (clube_id, ano) repetido na fato.
select
    clube_id,
    ano,
    count(*) as repeticoes
from {{ ref('fato_desempenho_gastos') }}
group by clube_id, ano
having count(*) > 1
