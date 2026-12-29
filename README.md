# Data Pilot

Painel de vendas em Python que também conversa. Você pergunta em português, e um agente de IA responde com as métricas calculadas pelo código.

A regra do projeto: **o Python calcula, a IA só explica.** O modelo escolhe qual função chamar e escreve a resposta, mas não faz conta.

## O app

**Painel:** receita, pedidos, ticket médio, clientes únicos, cancelamento e receita por mês, com filtro por categoria.

![Painel de vendas](prints/painel.png)

**Conversa com os dados:** cada resposta mostra a ferramenta usada e o resultado que ela devolveu, para conferir com o painel.

![Conversa com os dados](prints/conversa.png)

## De onde vêm os dados

São 30 pedidos fictícios de 2025, da loja usada nas aulas do desafio da DIO. O arquivo original não foi publicado, então usei a versão que um aluno extraiu do vídeo e compartilhou nos comentários.

Na limpeza (`limpeza.py`):

- espaços sobrando removidos e status padronizado;
- datas convertidas, com a data inválida deixada vazia;
- pedidos duplicados removidos, se houver;
- coluna de receita criada (quantidade x preço);
- arquivo salvo com `;` como separador e vírgula como decimal.

## Como rodar

Precisa de Python 3.10 ou mais novo. No terminal, dentro da pasta do projeto:

```
python -m pip install -r requirements.txt
```

Para usar a conversa, crie uma chave em [openrouter.ai](https://openrouter.ai), copie o `.env.example` com o nome `.env` e coloque a chave nele:

```
OPENROUTER_API_KEY=sua-chave
OPENROUTER_MODEL=openrouter/free
```

O painel funciona sem a chave. Para abrir o app:

```
python -m streamlit run app.py
```

O modelo gratuito tem limite de uso. Se uma resposta falhar, espere um pouco e tente de novo.

## Ferramentas que o modelo pode chamar

| Ferramenta | Responde |
|---|---|
| `receita_total` | Quanto vendemos? |
| `total_pedidos` | Quantos pedidos foram concluídos? |
| `ticket_medio` | Quanto vale, em média, cada pedido? |
| `clientes_unicos` | Quantos clientes diferentes compraram? |
| `taxa_cancelamento` | Quantos % dos pedidos foram cancelados? |
| `receita_por_mes` | Qual foi o melhor mês? |
| `ranking_receita` | Quais produtos, categorias, cidades ou canais vendem mais? |
| `comparar_meses` | A receita subiu ou caiu de um mês para o outro? |

## Minha melhoria: comparar dois meses

Um número sozinho diz pouco: para decidir, é preciso saber se ele subiu ou caiu. Por isso, criei a `comparar_meses`, que recebe dois meses e devolve a diferença em reais e em %.

Ela está nos dois lugares, no painel e na conversa. Exemplo: em novembro, a receita caiu 41,7% em relação a outubro, de R$ 17.572,74 para R$ 10.247,43.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `limpeza.py` | Limpa a planilha |
| `metricas.py` | Uma função para cada pergunta de negócio |
| `ferramentas.py` | Descreve as funções para o modelo e executa a escolhida |
| `agente.py` | Conversa com o OpenRouter |
| `app.py` | Página do app |
| `testes/` | Testes da limpeza, das métricas e do agente: `python -m pytest` |
