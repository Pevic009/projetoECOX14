-- Passa quando devolve ZERO linhas: garante que todo clube disputou exatamente 38 jogos por edicao.
select
    clube_id,
    ano,
    jogos
from {{ ref('fato_desempenho_gastos') }}
where jogos != 38
