# Dashboard de Vendas — Streamlit

Versão web do meu dashboard de vendas em Power BI. O projeto original tinha a modelagem e as análises em SQL Server; aqui a mesma lógica foi reescrita em pandas e publicada como app interativo.

**Demo:**: https://dashboard-vendas-streamlit.onrender.com/

## O que o app mostra

- **KPIs:** faturamento, pedidos, clientes, ticket médio e tempo médio de entrega
- **Filtros:** intervalo de datas, clientes e valor do pedido
- **Vendas:** ticket médio diário e faturamento x pedidos por dia
- **Clientes e Receita:** maiores gastos, recorrência, ticket médio e produtos por cliente
- **Operação e Entrega:** tempo de entrega por dia e volume de pedidos por prazo
- **Distribuição:** boxplot e faixas de valor dos pedidos, tabela filtrada e download em CSV

## Tratamento dos dados

Igual ao script SQL do projeto: imposto de 10% sobre `preço × quantidade`, total = subtotal + imposto e prazo de entrega = `data de envio − data do pedido`.

## Rodar localmente

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Estrutura

```
app.py            # interface e gráficos (Streamlit + Altair)
dados.py          # carga, tratamento e métricas (pandas)
data/order.csv    # base de pedidos
assets/           # ícones dos cards
render.yaml       # deploy no Render
Dockerfile        # deploy no Google Cloud Run
```

## Stack

Python · pandas · Streamlit · Altair · SQL Server (projeto original) · Power BI (projeto original)
