"""Etapa 1: limpa a planilha de vendas e salva o arquivo pronto para uso."""
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent / "dados"
ARQUIVO_BRUTO = PASTA / "sales.csv"
ARQUIVO_LIMPO = PASTA / "sales_limpo.csv"


def limpar(df):
    """Recebe a planilha bruta e devolve a versão limpa."""
    df = df.copy()

    # Tira espaços sobrando nos nomes das colunas e nos textos
    df.columns = df.columns.str.strip()
    for coluna in df.columns:
        df[coluna] = df[coluna].astype(str).str.strip()

    # "CONCLUIDO", " concluido" e "Concluido" viram a mesma coisa
    df["status"] = df["status"].str.lower()

    # Data inválida vira vazia. O pedido fica, porque conta no cancelamento
    df["data"] = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")

    df["quantidade"] = df["quantidade"].astype(int)
    df["preco_unitario"] = df["preco_unitario"].astype(float)

    # Cada pedido deve aparecer uma vez só
    df = df.drop_duplicates(subset="pedido_id")

    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df.reset_index(drop=True)


def salvar(df):
    """Salva no padrão brasileiro: ; separa as colunas e a vírgula é o decimal."""
    df.to_csv(ARQUIVO_LIMPO, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def carregar():
    """Lê o arquivo limpo. Se ele ainda não existir, cria a partir do bruto."""
    if not ARQUIVO_LIMPO.exists():
        salvar(limpar(pd.read_csv(ARQUIVO_BRUTO, dtype=str)))
    return pd.read_csv(ARQUIVO_LIMPO, sep=";", decimal=",",
                       encoding="utf-8-sig", parse_dates=["data"])


if __name__ == "__main__":
    limpo = limpar(pd.read_csv(ARQUIVO_BRUTO, dtype=str))
    salvar(limpo)
    print("Pedidos:", len(limpo))
    print("Sem data válida:", limpo["data"].isnull().sum())
    print(limpo["status"].value_counts())
