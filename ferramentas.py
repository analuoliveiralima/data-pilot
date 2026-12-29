"""Etapa 3: apresenta as funções ao modelo de IA.

O modelo lê o nome e a descrição para escolher qual ferramenta chamar.
Descrição clara = escolha certa.
"""
import json

import metricas

# Filtros que quase todas as ferramentas aceitam
FILTROS = {
    "categoria": {
        "type": "string",
        "description": "Categoria do produto. Só preencha se a pergunta citar uma categoria.",
    },
    "data_inicio": {
        "type": "string",
        "description": "Primeiro dia do período, no formato AAAA-MM-DD. Opcional.",
    },
    "data_fim": {
        "type": "string",
        "description": "Último dia do período, no formato AAAA-MM-DD. Opcional.",
    },
}


def descrever(nome, descricao, parametros, obrigatorios=()):
    """Monta a descrição no formato que o OpenRouter espera."""
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": parametros,
                "required": list(obrigatorios),
            },
        },
    }


FERRAMENTAS = [
    descrever("receita_total",
              "Soma da receita (faturamento, total vendido) em reais dos pedidos concluídos.",
              FILTROS),
    descrever("total_pedidos",
              "Quantidade de pedidos concluídos.",
              FILTROS),
    descrever("ticket_medio",
              "Valor médio por pedido concluído, em reais.",
              FILTROS),
    descrever("clientes_unicos",
              "Quantidade de clientes diferentes que compraram.",
              FILTROS),
    descrever("taxa_cancelamento",
              "Percentual de pedidos cancelados sobre todos os pedidos.",
              FILTROS),
    descrever("receita_por_mes",
              "Receita de cada mês. Use para evolução no tempo ou para achar o melhor ou o pior mês.",
              FILTROS),
    descrever("ranking_receita",
              "Os que mais vendem, em receita. Use para perguntas como 'qual produto vendeu mais' "
              "ou 'quais as cidades que mais compram'.",
              {
                  "agrupar_por": {
                      "type": "string",
                      "enum": ["produto", "categoria", "cidade", "canal"],
                      "description": "O que comparar.",
                  },
                  "limite": {
                      "type": "integer",
                      "description": "Quantos itens mostrar. Padrão: 5.",
                  },
                  **FILTROS,
              },
              ["agrupar_por"]),
    descrever("comparar_meses",
              "Compara a receita de dois meses e diz se subiu ou caiu, com a diferença em reais e em %. "
              "Use sempre que a pergunta comparar um mês com outro.",
              {
                  "mes_base": {
                      "type": "string",
                      "description": "Mês mais antigo, no formato AAAA-MM. Exemplo: 2025-02.",
                  },
                  "mes_comparado": {
                      "type": "string",
                      "description": "Mês mais recente, no formato AAAA-MM. Exemplo: 2025-03.",
                  },
                  "categoria": FILTROS["categoria"],
              },
              ["mes_base", "mes_comparado"]),
]

# Só o que está nesta lista pode ser executado
FUNCOES = {f["function"]["name"]: getattr(metricas, f["function"]["name"]) for f in FERRAMENTAS}


def executar(nome, argumentos_json, df):
    """Executa a ferramenta que o modelo pediu e devolve o resultado."""
    if nome not in FUNCOES:
        return {"erro": f"A ferramenta {nome} não existe."}
    try:
        argumentos = json.loads(argumentos_json or "{}") or {}
        # O modelo às vezes manda parâmetro vazio: melhor ignorar
        argumentos = {k: v for k, v in argumentos.items() if v not in (None, "")}
        return {"resultado": FUNCOES[nome](df, **argumentos)}
    except (ValueError, TypeError) as erro:
        # Devolve o erro para o modelo tentar de novo com o parâmetro certo
        return {"erro": str(erro)}
