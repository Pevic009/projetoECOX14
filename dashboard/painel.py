"""Painel interativo em Streamlit (consumidor da camada Ouro, sem SQL)."""

import streamlit as st
import consultas

st.set_page_config(
    page_title="Brasileirao x Transferencias (2018-2025)",
    layout="wide",
)

st.title("Gastos com transferencias e desempenho no Brasileirao (2018-2025)")
st.markdown(
    "Analise da pergunta norteadora: **o aumento do valor gasto com contratacoes "
    "garante melhor desempenho e posicoes mais altas na tabela?**"
)

# Filtros na barra lateral
df_anos = consultas.anos()
df_clubes = consultas.clubes()

ano = st.sidebar.selectbox("Temporada", df_anos["ano"].tolist())
mapa_clubes = dict(zip(df_clubes["nome_clube"], df_clubes["clube_id"]))
nome_clube_sel = st.sidebar.selectbox("Clube (historico individual)", list(mapa_clubes.keys()))
clube_id_sel = mapa_clubes[nome_clube_sel]

dados_ano = consultas.tabela_temporada(ano)
dados_clube = consultas.historico_clube(clube_id_sel)
campeoes = consultas.resumo_campeoes()
por_zona = consultas.gasto_medio_por_zona()

# Indicadores principais da temporada selecionada
campeao_ano = dados_ano.iloc[0]
maior_gastador = dados_ano.sort_values("gasto_mi_eur", ascending=False).iloc[0]
gasto_total_ano = dados_ano["gasto_mi_eur"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Campeao", campeao_ano["nome_clube"], f"{int(campeao_ano['pontos'])} pts")
c2.metric(
    "Gasto do campeao",
    f"EUR {campeao_ano['gasto_mi_eur']:.2f}M",
    f"{int(campeao_ano['ranking_gasto'])}o em gastos",
)
c3.metric(
    "Maior gastador do ano",
    maior_gastador["nome_clube"],
    f"EUR {maior_gastador['gasto_mi_eur']:.2f}M ({int(maior_gastador['posicao'])}o lugar)",
)
c4.metric("Total gasto na Serie A", f"EUR {gasto_total_ano:.2f}M")

st.divider()

# Visao da temporada selecionada
col1, col2 = st.columns([3, 2])
with col1:
    st.subheader(f"Gasto em contratacoes x Pontos ({ano})")
    st.scatter_chart(
        dados_ano,
        x="gasto_mi_eur",
        y="pontos",
        color="zona_tabela",
        size="gasto_mi_eur",
    )

with col2:
    st.subheader(f"Top 10 maiores gastos ({ano})")
    top_gastos = dados_ano.sort_values("gasto_mi_eur", ascending=False).head(10)
    st.bar_chart(top_gastos, x="nome_clube", y="gasto_mi_eur")

st.subheader(f"Tabela completa da temporada {ano}")
st.dataframe(dados_ano, hide_index=True, use_container_width=True)

st.divider()

# Comparativo historico: campeoes e medias por zona
col3, col4 = st.columns([3, 2])
with col3:
    st.subheader("Campeoes do Brasileirao (2018-2025)")
    st.dataframe(campeoes, hide_index=True, use_container_width=True)

with col4:
    st.subheader("Gasto medio por zona da tabela (2018-2025)")
    st.bar_chart(por_zona, x="zona_tabela", y="gasto_medio_mi_eur")
    st.dataframe(por_zona, hide_index=True, use_container_width=True)

st.divider()

# Historico individual do clube selecionado
st.subheader(f"Evolucao historica: {nome_clube_sel}")
col5, col6 = st.columns(2)
with col5:
    st.caption("Gasto anual com contratacoes (EUR milhoes)")
    st.bar_chart(dados_clube, x="ano", y="gasto_mi_eur")
with col6:
    st.caption("Pontuacao anual na Serie A")
    st.line_chart(dados_clube, x="ano", y="pontos")

st.dataframe(dados_clube, hide_index=True, use_container_width=True)

st.caption(
    f"Fontes: Transfermarkt (Kaggle - davidcariboo/player-scores) e Campeonato Brasileiro "
    f"(Kaggle - adaoduque/campeonato-brasileiro-de-futebol). "
    f"Exibindo {len(dados_ano)} clubes na temporada {ano} (base Ouro com 160 clube-temporadas, 2018-2025)."
)
