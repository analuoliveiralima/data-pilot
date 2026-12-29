"""Etapa 4: conversa com o modelo de IA pelo OpenRouter.

O caminho de cada pergunta:
1. A pergunta vai para o modelo, junto com a lista de ferramentas.
2. O modelo diz qual ferramenta quer usar.
3. O Python executa e devolve o resultado.
4. O modelo escreve a resposta com esse resultado.
"""
import json
import os

import requests
from dotenv import load_dotenv

from ferramentas import FERRAMENTAS, executar

load_dotenv()   # lê a chave e o modelo do arquivo .env

URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_PADRAO = "openrouter/free"
MAXIMO_DE_VOLTAS = 5   # evita que o modelo chame ferramentas sem parar
TEMPO_LIMITE = 90      # segundos


class ErroDoAgente(Exception):
    """Erro com mensagem que o usuário entende."""


def instrucoes(df):
    """Explica ao modelo o papel dele e o que existe na base."""
    return (
        "Você é o Data Pilot, assistente de vendas de uma loja. Responda em português, "
        "de forma curta e direta.\n"
        "Regras:\n"
        "- Nunca calcule nem invente números. Todo número deve vir de uma ferramenta.\n"
        "- Se nenhuma ferramenta responder à pergunta, diga que não tem essa informação.\n"
        "- Mostre valores em reais no formato R$ 1.234,56.\n"
        f"- Os dados vão de {df['data'].min():%d/%m/%Y} a {df['data'].max():%d/%m/%Y}. "
        "Se a pergunta citar um mês sem o ano, use o ano dos dados.\n"
        f"- Categorias: {', '.join(sorted(df['categoria'].unique()))}."
    )


def chamar_modelo(mensagens):
    """Faz a requisição ao OpenRouter e trata os erros mais comuns."""
    chave = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not chave or chave == "cole-sua-chave-aqui":
        raise ErroDoAgente("Falta a chave do OpenRouter. Coloque a sua no arquivo .env.")

    try:
        resposta = requests.post(
            URL,
            headers={"Authorization": f"Bearer {chave}"},
            json={
                "model": os.getenv("OPENROUTER_MODEL", MODELO_PADRAO),
                "messages": mensagens,
                "tools": FERRAMENTAS,
            },
            timeout=TEMPO_LIMITE,
        )
    except requests.Timeout:
        raise ErroDoAgente("O modelo demorou demais. Tente de novo.")
    except requests.RequestException:
        raise ErroDoAgente("Não consegui falar com o OpenRouter. Confira a internet.")

    if resposta.status_code == 401:
        raise ErroDoAgente("O OpenRouter recusou a chave. Confira o arquivo .env.")
    if resposta.status_code == 429:
        raise ErroDoAgente("O limite do modelo gratuito foi atingido. Espere um pouco e tente de novo.")

    try:
        return resposta.json()["choices"][0]["message"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise ErroDoAgente(f"O modelo não respondeu (código {resposta.status_code}). Tente de novo.")


def perguntar(pergunta, historico, df):
    """Devolve a resposta e a lista de ferramentas usadas."""
    mensagens = [{"role": "system", "content": instrucoes(df)}]
    mensagens += [{"role": m["role"], "content": m["content"]} for m in historico]
    mensagens.append({"role": "user", "content": pergunta})
    usadas = []

    for _ in range(MAXIMO_DE_VOLTAS):
        mensagem = chamar_modelo(mensagens)
        pedidos = mensagem.get("tool_calls") or []

        # Sem pedido de ferramenta, o texto é a resposta final
        if not pedidos:
            texto = (mensagem.get("content") or "").strip()
            if not texto:
                raise ErroDoAgente("O modelo devolveu uma resposta vazia. Tente de novo.")
            return texto, usadas

        mensagens.append({"role": "assistant", "content": mensagem.get("content") or "",
                          "tool_calls": pedidos})
        for pedido in pedidos:
            nome = pedido["function"]["name"]
            argumentos = pedido["function"].get("arguments") or "{}"
            resultado = executar(nome, argumentos, df)
            usadas.append({"ferramenta": nome, "parametros": argumentos, "retorno": resultado})
            mensagens.append({"role": "tool", "tool_call_id": pedido["id"],
                              "content": json.dumps(resultado, ensure_ascii=False)})

    raise ErroDoAgente("Não cheguei a uma resposta. Tente perguntar de outro jeito.")
