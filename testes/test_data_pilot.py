"""Confere a limpeza, as métricas e o agente. Para rodar: python -m pytest"""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import agente
import metricas
from ferramentas import executar
from limpeza import limpar


@pytest.fixture
def df():
    """Base pequena, com valores fáceis de conferir de cabeça."""
    colunas = ["pedido_id", " data", "categoria", "cliente_id", "quantidade",
               "preco_unitario", " status", "produto", "cidade", "canal"]
    linhas = [
        ["P1", "2025-01-10", "Móveis", "C1", " 2", "100", "CONCLUIDO", "Mesa", "Recife", "site"],
        ["P2", "2025-02-10", "Móveis", "C1", "1", "300", " concluido", "Mesa", "Recife", "site"],
        ["P2", "2025-02-10", "Móveis", "C1", "1", "300", " concluido", "Mesa", "Recife", "site"],
        ["P3", "2025-02-28", "Acessórios", "C2", "1", "100", "Concluido", "Mouse", "Natal", "site"],
        ["P4", "data-invalida", "Móveis", "C3", "1", "999", "Cancelado", "Mesa", "Natal", "site"],
    ]
    return limpar(pd.DataFrame(linhas, columns=colunas))


def test_limpeza(df):
    assert len(df) == 4                       # tirou o P2 repetido
    assert set(df["status"]) == {"concluido", "cancelado"}
    assert df["data"].isnull().sum() == 1     # data inválida ficou vazia


def test_metricas(df):
    assert metricas.receita_total(df) == 600
    assert metricas.total_pedidos(df) == 3
    assert metricas.ticket_medio(df) == 200
    assert metricas.clientes_unicos(df) == 2
    assert metricas.taxa_cancelamento(df) == 25
    assert metricas.receita_por_mes(df) == {"2025-01": 200, "2025-02": 400}


def test_comparar_meses(df):
    resultado = metricas.comparar_meses(df, "2025-01", "2025-02")
    assert resultado["variacao_percentual"] == 100
    assert resultado["resultado"] == "subiu"
    # Mês base sem venda: não existe variação em %
    assert metricas.comparar_meses(df, "2024-12", "2025-01")["variacao_percentual"] is None


def test_ferramenta_com_erro_nao_derruba_o_app(df):
    assert "erro" in executar("apagar_tudo", "{}", df)
    assert "erro" in executar("receita_total", '{"categoria": "Brinquedos"}', df)
    assert executar("receita_total", '{"categoria": "móveis"}', df) == {"resultado": 500}


def test_agente_usa_a_ferramenta(df, monkeypatch):
    """Simula o modelo: primeiro pede a ferramenta, depois responde."""
    respostas = [
        {"tool_calls": [{"id": "1", "type": "function",
                         "function": {"name": "receita_total", "arguments": "{}"}}]},
        {"content": "A receita foi de R$ 600,00."},
    ]
    recebidas = []

    def modelo_falso(mensagens):
        recebidas.append(list(mensagens))
        return respostas.pop(0)

    monkeypatch.setattr(agente, "chamar_modelo", modelo_falso)
    texto, usadas = agente.perguntar("Quanto vendemos?", [], df)

    assert texto == "A receita foi de R$ 600,00."
    assert usadas[0]["retorno"] == {"resultado": 600}
    assert json.loads(recebidas[1][-1]["content"]) == {"resultado": 600}
