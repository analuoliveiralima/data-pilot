"""Etapa 2: uma função por pergunta de negócio. Só o Python calcula.

Tudo usa apenas pedidos concluídos, menos a taxa de cancelamento.
O painel e o chat chamam estas mesmas funções, por isso os números batem.
"""
import pandas as pd


def filtrar(df, categoria=None, data_inicio=None, data_fim=None):
    """Filtra por categoria e por período. Sem parâmetro, devolve tudo."""
    if categoria:
        opcoes = {c.lower(): c for c in df["categoria"].unique()}
        if categoria.lower() not in opcoes:
            raise ValueError(f"Categoria não encontrada. Opções: {sorted(opcoes.values())}")
        df = df[df["categoria"] == opcoes[categoria.lower()]]
    if data_inicio:
        df = df[df["data"] >= pd.to_datetime(data_inicio)]
    if data_fim:
        df = df[df["data"] <= pd.to_datetime(data_fim)]
    return df


def concluidos(df):
    return df[df["status"] == "concluido"]


def receita_total(df, **filtros):
    """Quanto vendemos?"""
    return round(float(concluidos(filtrar(df, **filtros))["receita"].sum()), 2)


def total_pedidos(df, **filtros):
    """Quantos pedidos foram concluídos?"""
    return int(concluidos(filtrar(df, **filtros))["pedido_id"].nunique())


def ticket_medio(df, **filtros):
    """Quanto vale, em média, cada pedido?"""
    pedidos = total_pedidos(df, **filtros)
    return round(receita_total(df, **filtros) / pedidos, 2) if pedidos else 0.0


def clientes_unicos(df, **filtros):
    """Quantos clientes diferentes compraram?"""
    return int(concluidos(filtrar(df, **filtros))["cliente_id"].nunique())


def taxa_cancelamento(df, **filtros):
    """De todos os pedidos, quantos % foram cancelados?"""
    base = filtrar(df, **filtros)
    if base.empty:
        return 0.0
    return round(float((base["status"] == "cancelado").mean() * 100), 1)


def receita_por_mes(df, **filtros):
    """Receita de cada mês. Mês sem venda aparece com zero."""
    base = concluidos(filtrar(df, **filtros)).dropna(subset=["data"])
    if base.empty:
        return {}
    por_mes = base.groupby(base["data"].dt.to_period("M"))["receita"].sum()
    todos = pd.period_range(por_mes.index.min(), por_mes.index.max(), freq="M")
    por_mes = por_mes.reindex(todos, fill_value=0)
    return {str(mes): round(float(valor), 2) for mes, valor in por_mes.items()}


def ranking_receita(df, agrupar_por, limite=5, **filtros):
    """O que mais vende por produto, categoria, cidade ou canal?"""
    opcoes = ["produto", "categoria", "cidade", "canal"]
    if agrupar_por not in opcoes:
        raise ValueError(f"Agrupamento inválido. Opções: {opcoes}")
    base = concluidos(filtrar(df, **filtros))
    ranking = base.groupby(agrupar_por)["receita"].sum().nlargest(int(limite))
    return {nome: round(float(valor), 2) for nome, valor in ranking.items()}


def comparar_meses(df, mes_base, mes_comparado, categoria=None):
    """Melhoria: a receita subiu ou caiu de um mês para o outro?

    Os meses vêm no formato AAAA-MM, como "2025-10".
    """
    def receita_do_mes(mes):
        periodo = pd.Period(mes, freq="M")
        return receita_total(df, categoria=categoria,
                             data_inicio=periodo.start_time, data_fim=periodo.end_time)

    base = receita_do_mes(mes_base)
    comparado = receita_do_mes(mes_comparado)
    diferenca = round(comparado - base, 2)

    return {
        "mes_base": mes_base,
        "receita_mes_base": base,
        "mes_comparado": mes_comparado,
        "receita_mes_comparado": comparado,
        "diferenca": diferenca,
        # Sem venda no mês base, não existe variação em %
        "variacao_percentual": round(diferenca / base * 100, 1) if base else None,
        "resultado": "subiu" if diferenca > 0 else "caiu" if diferenca < 0 else "ficou igual",
    }
