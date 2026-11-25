# A evolução dos gastos com transferências e o desempenho no Brasileirão

**Autor:** Pedro Vinicius Cardim

## Pergunta Norteadora
O aumento do valor gasto com contratações nos grandes clubes brasileiros garante melhor desempenho e posições mais altas na tabela do Campeonato Brasileiro?

## Fontes de dados
| Fonte | Formato | Acesso | Extraído | Link |
|---|---|---|---|---|
| Transfermarkt | CSV | token | (10/09/2026) | https://www.kaggle.com/datasets/davidcariboo/player-scores |
| Brasileirão | CSV | token | (17/09/2026) | https://www.kaggle.com/datasets/adaoduque/campeonato-brasileiro-de-futebol |

## Defeitos conhecidos das fontes

### Transfermarkt

* Coluna 'transfer_fee' possui 35,1% de valores ausentes e 54,9% iguais a zero.
* Coluna 'market_value_in_eur' possui 38,9% de valores ausentes.
* O calendario registrado em 'transfer_season' reflete a temporada europeia, incompatível com o calendário do futebol brasileiro.
* A base apresenta viés de sobrevivência nos anos mais antigos (2018 a 2021). Como a coleta parte dos jogadores em atividade nos elencos monitorados recentemente, atletas já aposentados ou fora dessas ligas (como Filipe Luís, Rodrigo Caio, Henrique Dourado e Piris da Motta) não aparecem nos registros, subestimando os gastos desses anos em relação ao período de 2022 a 2025.
* Existem clubes estrangeiros com nomes iguais ou muito parecidos aos clubes brasileiros (como Santos FC da Costa Rica, Atl. Paraná da Argentina, Vasco da Gama de Portugal e FK Internacional da Sérvia), além de variações de grafia para um mesmo clube (como Atlético-PR e Athletico-PR, ou Bragantino e RB Bragantino).
* A base contém registros de 2026 (incluindo datas futuras, como retornos de empréstimo agendados para o fim do ano), fora do período coberto pela base do Brasileirão (2018 a 2025).

### Brasileirão

* A coluna arrecadacao é inutilizável na prática, com quase 96% de dados ausentes.
* Faltam informações sobre formacao_mandante, formacao_visitante, tecnico_mandante e tecnico_visitante em mais de 50% dos jogos.
* Redundância de informações e excesso de colunas de contexto pontual (como horário e arena) que não agregam para a análise anual.
* Por conta da pandemia de COVID-19, 112 partidas da reta final do Brasileirão 2020 foram disputadas em janeiro e fevereiro de 2021. Utilizar apenas o ano civil da data deixaria 2020 com 268 jogos e 2021 com 492 jogos.

## Chaves das fontes

* Transfermarkt: chave composta por player_id, transfer_date, from_club_id e to_club_id (uma linha representa uma movimentação de um jogador entre dois clubes em uma data).
* Brasileirão: coluna ID (uma linha representa uma partida do campeonato).
* Chave de cruzamento entre as fontes: par clube padronizado e ano da temporada (2018 a 2025), após agregação anual de cada base.

## Decisões de tratamento (Camada Prata)

### Transfermarkt

* Total de registros lidos da camada Bronze: 175.165 linhas. Total mantido na camada Prata: 116.827 linhas (0 chaves repetidas encontradas na conferência de unicidade).
* A coluna transfer_season (temporada europeia) foi eliminada por ser redundante e incompatível com o calendário brasileiro. A rastreabilidade foi garantida através da manutenção da coluna original transfer_date.
* A coluna transfer_date foi formatada para o tipo datetime e, a partir dela, foi extraída a nova coluna transfer_year (ano civil da transação).
* Foram apagadas 58.338 linhas fora do intervalo de 2018 a 2025 (incluindo registros antigos e 8.231 registros de 2026 com datas futuras), alinhando o recorte temporal com a base do Brasileirão.
* Foram criadas as colunas to_club_name_padrao e from_club_name_padrao através do mapeamento por club_id (utilizando o dicionário MAPA_CLUBES_TM_ID sobre to_club_id e from_club_id) para os 31 clubes brasileiros da Série A entre 2018 e 2025 (totalizando 2.785 registros de chegada aos clubes brasileiros no período). Essa abordagem evita colisões com clubes estrangeiros homônimos e agrupa automaticamente variações de nome do mesmo clube. Clubes fora do recorte permanecem como NaN nessas colunas.
* As colunas originais (to_club_name e from_club_name) foram mantidas intactas, utilizando as versões padronizadas apenas como chave de cruzamento.
* Foram criadas duas colunas numéricas, transfer_fee_num e market_value_in_eur_num, que guardam os dados financeiros tratados. Textos indicando ausência de custo direto (como "free transfer" e "loan") foram convertidos para 0.0. Foram mantidos 37.124 valores ausentes em transfer_fee_num como NaN para evitar a exclusão indevida das linhas de jogadores na base.
* Foi implementada uma validação de domínio para remoção exclusiva de erros financeiros físicos (valores negativos ou superiores a 300 milhões de Euros em transfer_fee_num e market_value_in_eur_num), resultando em 0 registros removidos.

### Brasileirao 

* Total de registros lidos da camada Bronze: 9.165 linhas. Total mantido na camada Prata: 3.040 linhas (0 chaves repetidas encontradas na conferência da coluna ID).
* Foram eliminadas 9 colunas consideradas inúteis para o objetivo da análise. Excluíram-se dados financeiros (arrecadacao), táticos (formacao_mandante, formacao_visitante, tecnico_mandante, tecnico_visitante), de contexto pontual (hora, arena) e as redundâncias geográficas (mandante_Estado e visitante_Estado).
* As datas foram tratadas para o formato datetime especificando o padrão brasileiro (%d/%m/%Y).
* Foi criada a nova coluna ano_campeonato (no formato Int64), que guarda a edição em que a partida foi disputada. Foram removidas 6.125 partidas anteriores a 2018, e as 112 partidas realizadas entre 01/01/2021 e 28/02/2021 foram atribuídas explicitamente à edição de 2020, garantindo exatamente 380 jogos por campeonato entre 2018 e 2025.
* Foram criadas as colunas mandante_padrao, visitante_padrao e vencedor_padrao, com os nomes dos times tratados (retirados os espaços e acentos, caracteres convertidos para minúsculas e sinônimos uniformizados pelo dicionário MAPA_CLUBES_BR). Em vencedor_padrao, os 835 empates originalmente marcados como "-" foram padronizados para "empate".
* Os placares (mandante_Placar e visitante_Placar) foram tipados para o numérico inteiro do pandas (Int64). Esse tipo foi escolhido por suportar valores ausentes (NaN) nativamente, sem forçar a conversão de gols para números decimais.
* Foi aplicada uma regra estrita de validação de domínio para os placares, removendo sumariamente linhas com valores negativos ou absurdamente altos (superiores a 15 gols), resultando em 0 registros removidos. Isso assegura a exclusão de erros de digitação da fonte original.

## Atributos derivados

### transfer_year

* Ano civil extraído da data exata da transferência. Serve para alinhar o momento do gasto do clube com o ano em que o respectivo campeonato foi disputado, substituindo o dado da temporada europeia.

### ano_campeonato

* Edição do campeonato extraída da data da partida, com ajuste das partidas de janeiro e fevereiro de 2021 para a edição de 2020 devido à pandemia. Serve como chave temporal para permitir o cruzamento dos jogos do campeonato com os investimentos feitos no mesmo período.

## Verificação de chaves e decisão sobre enriquecimento

* As duas fontes da camada Prata possuem grãos de eventos distintos e incompatíveis para uma junção direta sem agregação: em partidas.parquet cada linha representa uma partida (cada clube aparece 38 vezes por temporada), enquanto em transfers.parquet cada linha representa uma movimentação individual de jogador (cada clube aparece diversas vezes no mesmo ano).
* Um cruzamento direto por clube ou por (clube, ano) sem agregação prévia geraria uma relação muitos-para-muitos, multiplicando artificialmente o número de linhas e duplicando placares e valores de transferências.
* Como resumir os jogos em pontuação e posição na tabela e somar os valores de transferências em gasto anual por clube já produz métricas analíticas prontas para responder à pergunta norteadora, decidiu-se manter as duas tabelas no seu grão original na camada Prata e realizar a agregação e a junção diretamente na camada Ouro (DuckDB e dbt).

## Pipeline e execução

* Caminhos de pastas, padrões de arquivos e parâmetros (recorte de 2018 a 2025 e tetos de validação) ficam centralizados em src/config.py, calculados a partir de RAIZ para não depender de onde o comando é rodado. Nenhum segredo ou credencial entra nesse arquivo.
* Os prints das etapas foram substituídos por logging, separando rotina (INFO), avisos (WARNING) e falhas (ERROR), com saída na tela e no arquivo pipeline.log (mantido no .gitignore).
* O arquivo src/pipeline.py é o ponto de entrada único do projeto: declara a ordem das etapas em ETAPAS (ingestao, exploracao, transformacao, carga e modelagem, com a última ainda como None), registra o erro completo sem falhar em silêncio e permite retomar de uma etapa do meio sem refazer a ingestão.
* Para rodar o pipeline inteiro: `python src/pipeline.py`
* Para retomar a partir de uma etapa específica: `python src/pipeline.py carga`

## Modelagem e Camada Ouro (DuckDB)

* Os arquivos Parquet da camada Prata são carregados em dados/ouro/projeto.duckdb no esquema prata (prata.partidas com 3.040 linhas e grão de 1 partida; prata.transfers com 116.827 linhas e grão de 1 transferência).
* A camada Ouro é construída no esquema ouro em esquema estrela, com as agregações separadas por fonte (src/ouro_brasileirao.py e src/ouro_transfers.py) e integradas em src/carga.py.

### ouro.desempenho_anual (src/ouro_brasileirao.py)

* Grão: 1 clube em 1 edição do Brasileirão (160 linhas, de 2018 a 2025).
* Desdobra cada partida em visão de mandante e visitante (UNION ALL) e agrupa por (clube_id, ano) para calcular jogos, vitórias, empates, derrotas, pontos, gols marcados/sofridos, saldo e aproveitamento.
* Ordena os 20 clubes de cada ano pelos critérios oficiais do campeonato para gerar posicao (1 a 20) e zona_tabela (Campeao, G4, Meio e Z4).

### ouro.financas_anuais (src/ouro_transfers.py)

* Grão: 1 clube brasileiro em 1 ano civil (247 linhas, de 2018 a 2025, incluindo anos fora da Série A).
* Agrupa compras (to_club_name_padrao) e vendas (from_club_name_padrao) separadamente por (clube_id, ano), somando gastos e receitas e contando negociações pagas.
* Une compras e vendas via FULL OUTER JOIN, preenche nulos com 0 e calcula saldo_transferencias_eur (receita menos gasto).

### ouro.dim_clube (src/carga.py)

* Grão: 1 clube da Série A no período (31 linhas).
* Reúne os clubes de prata.partidas escolhendo a grafia original mais frequente como nome_clube e traz o transfermarkt_club_id de prata.transfers via LEFT JOIN.

### ouro.fato_desempenho_gastos (src/carga.py)

* Grão: Uma linha de fato_desempenho_gastos é um clube em uma edição do Brasileirão (160 linhas, chave composta clube_id e ano, ligada a dim_clube por clube_id).
* Faz LEFT JOIN entre ouro.desempenho_anual e ouro.financas_anuais por (clube_id, ano), mantendo apenas os 160 pares da Série A e preenchendo eventuais ausentes financeiros com 0.
* Calcula os indicadores cruzados custo_por_ponto_eur, part_gasto_liga_pct e ranking_gasto.

### ouro.vw_desempenho_completo (src/carga.py)

* Grão: 1 clube em 1 edição do Brasileirão (160 linhas).
* View que junta ouro.fato_desempenho_gastos e ouro.dim_clube por clube_id para entrega direta dos indicadores junto ao nome do clube.

### Conferência de integridade

* Validados em src/carga.py: 0 pares (clube_id, ano) repetidos na fato, 0 fatos órfãos sem dim_clube, 0 clubes com jogos diferentes de 38 e 0 clubes/temporadas da Série A sem registro de chegadas no Transfermarkt.