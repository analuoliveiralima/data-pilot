"""Etapa 5: a página do Data Pilot. Para abrir: streamlit run app.py"""
import pandas as pd
import plotly.express as px
import streamlit as st

import metricas
from agente import ErroDoAgente, perguntar
from limpeza import carregar

AZUL = "#1F5FA8"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")


def reais(valor):
    """1234.5 vira R$ 1.234,50"""
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {texto}" if valor < 0 else f"R$ {texto}"


def percentual(valor):
    return f"{valor:.1f}%".replace(".", ",")


def nome_do_mes(mes):
    """2025-10 vira out/2025"""
    ano, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]}/{ano}"


def mostrar_painel(df):
    st.title("Painel de vendas")

    escolha = st.selectbox("Categoria", ["Todas"] + sorted(df["categoria"].unique()))
    categoria = None if escolha == "Todas" else escolha

    # Cards: os de valor em reais precisam de mais largura
    cards = st.columns([3, 2, 3, 2, 2])
    cards[0].metric("Receita total", reais(metricas.receita_total(df, categoria=categoria)))
    cards[1].metric("Pedidos concluídos", metricas.total_pedidos(df, categoria=categoria))
    cards[2].metric("Ticket médio", reais(metricas.ticket_medio(df, categoria=categoria)))
    cards[3].metric("Clientes únicos", metricas.clientes_unicos(df, categoria=categoria))
    cards[4].metric("Cancelamento", percentual(metricas.taxa_cancelamento(df, categoria=categoria)))

    # Receita por mês
    st.subheader("Receita por mês")
    por_mes = metricas.receita_por_mes(df, categoria=categoria)
    tabela = pd.DataFrame({"Mês": [nome_do_mes(m) for m in por_mes],
                           "Receita": list(por_mes.values())})
    tabela["Rótulo"] = tabela["Receita"].map(reais)
    grafico = px.bar(tabela, x="Mês", y="Receita", custom_data=["Rótulo"],
                     color_discrete_sequence=[AZUL])
    grafico.update_traces(hovertemplate="%{x}<br>%{customdata[0]}<extra></extra>")
    grafico.update_layout(separators=",.", yaxis_tickprefix="R$ ", yaxis_tickformat=",.0f",
                          xaxis_title=None, yaxis_title=None, xaxis_type="category",
                          height=320, margin={"t": 10, "b": 10})
    st.plotly_chart(grafico)

    # Melhoria: comparação entre dois meses
    st.subheader("Comparar dois meses")
    meses = list(metricas.receita_por_mes(df))
    coluna_a, coluna_b, coluna_resultado = st.columns(3)
    base = coluna_a.selectbox("De", meses, index=len(meses) - 2, format_func=nome_do_mes)
    comparado = coluna_b.selectbox("Para", meses, index=len(meses) - 1, format_func=nome_do_mes)
    resultado = metricas.comparar_meses(df, base, comparado, categoria)
    variacao = resultado["variacao_percentual"]
    coluna_resultado.metric(
        f"Receita em {nome_do_mes(comparado)}",
        reais(resultado["receita_mes_comparado"]),
        delta=percentual(variacao) if variacao is not None else None,
    )
    st.caption(f"Em {nome_do_mes(base)}, a receita foi de "
               f"{reais(resultado['receita_mes_base'])}. "
               f"Diferença de {reais(resultado['diferenca'])}.".replace("$", "\\$"))


def mostrar_mensagem(mensagem):
    with st.chat_message(mensagem["role"]):
        # O \ evita que o Streamlit leia o $ como fórmula matemática
        st.markdown(mensagem["content"].replace("$", "\\$"))
        if mensagem.get("ferramentas"):
            with st.expander("De onde veio este número"):
                for uso in mensagem["ferramentas"]:
                    st.write(f"Ferramenta: `{uso['ferramenta']}`")
                    st.write(f"Parâmetros: `{uso['parametros']}`")
                    st.json(uso["retorno"])


def mostrar_conversa(df):
    st.title("Converse com os dados")
    st.caption("O Python calcula e a IA explica. Exemplo: a receita de novembro foi maior que a de outubro?")

    # A conversa fica guardada enquanto a página estiver aberta
    historico = st.session_state.setdefault("historico", [])
    for mensagem in historico:
        mostrar_mensagem(mensagem)

    pergunta = st.chat_input("Pergunte sobre as vendas")
    if not pergunta:
        return

    nova = {"role": "user", "content": pergunta}
    mostrar_mensagem(nova)
    try:
        with st.spinner("Consultando os dados..."):
            texto, ferramentas = perguntar(pergunta, historico, df)
    except ErroDoAgente as erro:
        st.error(str(erro))
        return

    resposta = {"role": "assistant", "content": texto, "ferramentas": ferramentas}
    mostrar_mensagem(resposta)
    historico.extend([nova, resposta])


vendas = carregar()
menu = st.sidebar.radio("Data Pilot", ["Painel", "Conversa com os dados"])
if menu == "Painel":
    mostrar_painel(vendas)
else:
    mostrar_conversa(vendas)
