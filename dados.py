"""Carga, tratamento e métricas dos pedidos.

Replica em pandas o que os scripts SQL do projeto faziam:
- criacaoBD.sql / ImportacaoCSV.sql  -> carregar_pedidos()
- tratamento (imposto de 10% e total)  -> carregar_pedidos()
- fact_orders.delivery_days            -> coluna "dias_entrega"
- AnaliseDosDados.sql                  -> calcular_kpis() e funções de agregação
"""
from pathlib import Path

import pandas as pd

CAMINHO_PADRAO = Path(__file__).parent / "data" / "order.csv"
TAXA_IMPOSTO = 0.10

COLUNAS = {
    "Order No": "pedido",
    "Order Date": "data_pedido",
    "Customer Name": "cliente",
    "Ship Date": "data_envio",
    "Retail Price (USD)": "preco",
    "Order Quantity": "quantidade",
    "Tax (USD)": "imposto",
    "Total (USD)": "total",
}


def carregar_pedidos(caminho: Path | str = CAMINHO_PADRAO) -> pd.DataFrame:
    df = pd.read_csv(caminho, sep=";", encoding="utf-8-sig").rename(columns=COLUNAS)
    df["data_pedido"] = pd.to_datetime(df["data_pedido"])
    df["data_envio"] = pd.to_datetime(df["data_envio"])

    # Mesmo tratamento do SQL: UPDATE tax = preço*qtd*0.1 ; total = preço*qtd + tax
    subtotal = df["preco"] * df["quantidade"]
    df["imposto"] = (subtotal * TAXA_IMPOSTO).round(2)
    df["total"] = (subtotal + df["imposto"]).round(2)

    df["dias_entrega"] = (df["data_envio"] - df["data_pedido"]).dt.days
    return df


def filtrar(df: pd.DataFrame, inicio, fim, clientes=None, precos=None) -> pd.DataFrame:
    mask = df["data_pedido"].between(pd.Timestamp(inicio), pd.Timestamp(fim))
    if clientes:
        mask &= df["cliente"].isin(clientes)
    if precos:
        mask &= df["preco"].isin(precos)
    return df[mask]


def calcular_kpis(df: pd.DataFrame) -> dict:
    n = len(df)
    return {
        "faturamento": float(df["total"].sum()),
        "pedidos": n,
        "clientes": int(df["cliente"].nunique()),
        "ticket_medio": float(df["total"].mean()) if n else 0.0,
        "entrega_media": float(df["dias_entrega"].mean()) if n else 0.0,
        "produtos": int(df["quantidade"].sum()),
        "imposto": float(df["imposto"].sum()),
    }


def por_dia(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("data_pedido")
        .agg(
            faturamento=("total", "sum"),
            pedidos=("pedido", "count"),
            ticket_medio=("total", "mean"),
            dias_entrega=("dias_entrega", "sum"),
            entrega_media=("dias_entrega", "mean"),
        )
        .reset_index()
    )


def por_cliente(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("cliente")
        .agg(
            gasto=("total", "sum"),
            pedidos=("pedido", "count"),
            produtos=("quantidade", "sum"),
            ticket_medio=("total", "mean"),
        )
        .reset_index()
    )


def formatar_moeda(valor: float) -> str:
    if abs(valor) >= 1000:
        return f"${valor / 1000:,.2f} Mil".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"${valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_num(valor: float, casas: int = 0) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
