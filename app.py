import base64
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from dados import (
    calcular_kpis,
    carregar_pedidos,
    filtrar,
    formatar_moeda,
    formatar_num,
    por_cliente,
    por_dia,
)

AZUL = "#1565C0"
AZUL_CLARO = "#1E90FF"
AZUL_ESCURO = "#0D2A8A"
ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title="Dashboard de Vendas", page_icon="📊", layout="wide")


# ---------------------------------------------------------------- estilo
def icone_b64(nome: str) -> str:
    return base64.b64encode((ASSETS / f"{nome}.png").read_bytes()).decode()


st.markdown(
    f"""
    <style>
      .block-container {{ padding-top: 2rem; }}
      .kpi {{
        background: {AZUL}; border: 2px solid #0b1f3a; border-radius: 16px;
        padding: 14px 16px; display: flex; align-items: center; gap: 14px;
        color: #fff; min-height: 96px;
      }}
      .kpi img {{ width: 52px; height: 52px; object-fit: contain; }}
      .kpi .rotulo {{ font-size: 0.85rem; font-weight: 600; opacity: .9; }}
      .kpi .valor  {{ font-size: 1.45rem; font-weight: 700; line-height: 1.2; }}
      section[data-testid="stSidebar"] h2 {{ color: {AZUL}; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def card(col, icone: str, rotulo: str, valor: str) -> None:
    col.markdown(
        f"""<div class="kpi">
              <img src="data:image/png;base64,{icone_b64(icone)}" alt="">
              <div><div class="rotulo">{rotulo}</div><div class="valor">{valor}</div></div>
            </div>""",
        unsafe_allow_html=True,
    )


def barras_horizontais(df: pd.DataFrame, campo: str, titulo: str, fmt: str = ",.0f"):
    return (
        alt.Chart(df, title=titulo)
        .mark_bar(color=AZUL_CLARO, cornerRadiusEnd=3)
        .encode(
            x=alt.X(f"{campo}:Q", title=None),
            y=alt.Y("cliente:N", sort="-x", title=None),
            tooltip=["cliente", alt.Tooltip(f"{campo}:Q", format=fmt)],
        )
        .properties(height=220)
    )


# ---------------------------------------------------------------- dados
@st.cache_data
def dados() -> pd.DataFrame:
    return carregar_pedidos()


df = dados()
data_min, data_max = df["data_pedido"].min().date(), df["data_pedido"].max().date()

# ---------------------------------------------------------------- filtros
with st.sidebar:
    st.header("Filtros")
    intervalo = st.date_input(
        "Intervalo de tempo",
        value=(data_min, data_max),
        min_value=data_min,
        max_value=data_max,
        format="DD/MM/YYYY",
    )
    clientes = st.multiselect("Clientes", sorted(df["cliente"].unique()), placeholder="Todos")
    precos = st.multiselect(
        "Valor do pedido",
        sorted(df["preco"].unique()),
        format_func=lambda v: f"${v:,.2f}",
        placeholder="Todos",
    )
    st.caption("Fonte: order.csv · imposto de 10% aplicado como no tratamento SQL.")

# Enquanto o usuário escolhe a 2ª data, o date_input devolve só uma
if isinstance(intervalo, (tuple, list)) and len(intervalo) == 2:
    inicio, fim = intervalo
else:
    inicio = fim = intervalo[0] if isinstance(intervalo, (tuple, list)) else intervalo

sel = filtrar(df, inicio, fim, clientes, precos)

# ---------------------------------------------------------------- cabeçalho + KPIs
st.title("Performance de Vendas")

if sel.empty:
    st.warning("Nenhum pedido para os filtros escolhidos.")
    st.stop()

k = calcular_kpis(sel)
c1, c2, c3, c4, c5 = st.columns(5)
card(c1, "receita", "Faturamento", formatar_moeda(k["faturamento"]))
card(c2, "pedidos", "Pedidos", formatar_num(k["pedidos"]))
card(c3, "user", "Clientes", formatar_num(k["clientes"]))
card(c4, "ticket", "Ticket Médio", formatar_moeda(k["ticket_medio"]))
card(c5, "delivery", "Entrega em dias", formatar_num(k["entrega_media"], 2))
st.write("")

diario = por_dia(sel)
clientes_agg = por_cliente(sel)
x_dia = alt.X("data_pedido:T", title=None, axis=alt.Axis(format="%d/%m"))

aba_vendas, aba_clientes, aba_entrega, aba_dist = st.tabs(
    ["Vendas", "Clientes e Receita", "Operação e Entrega", "Distribuição dos pedidos"]
)

# ---------------------------------------------------------------- Vendas
with aba_vendas:
    ticket = (
        alt.Chart(diario, title="Ticket médio por dia")
        .mark_line(color=AZUL_CLARO, strokeWidth=3, point=True)
        .encode(
            x=x_dia,
            y=alt.Y("ticket_medio:Q", title="US$"),
            tooltip=[alt.Tooltip("data_pedido:T", format="%d/%m/%Y"), alt.Tooltip("ticket_medio:Q", format=",.2f")],
        )
        .properties(height=230)
    )
    st.altair_chart(ticket, use_container_width=True)

    base = alt.Chart(diario, title="Faturamento x Pedidos por dia").encode(x=x_dia)
    barras = base.mark_bar(color=AZUL_CLARO).encode(
        y=alt.Y("faturamento:Q", title="Faturamento (US$)"),
        tooltip=[
            alt.Tooltip("data_pedido:T", format="%d/%m/%Y"),
            alt.Tooltip("faturamento:Q", format=",.2f"),
            "pedidos:Q",
        ],
    )
    linha = base.mark_line(color=AZUL_ESCURO, strokeWidth=3).encode(
        y=alt.Y("pedidos:Q", title="Pedidos", axis=alt.Axis(tickMinStep=1))
    )
    st.altair_chart(
        alt.layer(barras, linha).resolve_scale(y="independent").properties(height=280),
        use_container_width=True,
    )

# ---------------------------------------------------------------- Clientes
with aba_clientes:
    top = st.slider("Quantos clientes mostrar", 3, 15, 5)
    a, b = st.columns(2)
    a.altair_chart(
        barras_horizontais(clientes_agg.nlargest(top, "gasto"), "gasto", "Valor gasto por cliente (US$)", ",.2f"),
        use_container_width=True,
    )
    b.altair_chart(
        barras_horizontais(clientes_agg.nlargest(top, "pedidos"), "pedidos", "Clientes com maior recorrência"),
        use_container_width=True,
    )
    a, b = st.columns(2)
    a.altair_chart(
        barras_horizontais(clientes_agg.nlargest(top, "ticket_medio"), "ticket_medio", "Maior ticket médio (US$)", ",.2f"),
        use_container_width=True,
    )
    b.altair_chart(
        barras_horizontais(clientes_agg.nlargest(top, "produtos"), "produtos", "Quantidade de produtos por cliente"),
        use_container_width=True,
    )

    recorrentes = int((clientes_agg["pedidos"] > 1).sum())
    st.caption(
        f"{recorrentes} de {len(clientes_agg)} clientes compraram mais de uma vez "
        f"({recorrentes / len(clientes_agg):.0%})."
    )

# ---------------------------------------------------------------- Entrega
with aba_entrega:
    linha_entrega = (
        alt.Chart(diario, title="Tempo médio de entrega por dia (dias)")
        .mark_line(color=AZUL_CLARO, strokeWidth=3, point=True)
        .encode(
            x=x_dia,
            y=alt.Y("entrega_media:Q", title="Dias"),
            tooltip=[alt.Tooltip("data_pedido:T", format="%d/%m/%Y"), alt.Tooltip("entrega_media:Q", format=".1f")],
        )
        .properties(height=230)
    )
    st.altair_chart(linha_entrega, use_container_width=True)

    volume = (
        sel.groupby("dias_entrega").size().reset_index(name="pedidos")
    )
    hist = (
        alt.Chart(volume, title="Volume de pedidos por dias de entrega")
        .mark_bar(color=AZUL_CLARO)
        .encode(
            x=alt.X("dias_entrega:O", title="Dias até o envio", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("pedidos:Q", title="Pedidos", axis=alt.Axis(tickMinStep=1)),
            tooltip=["dias_entrega", "pedidos"],
        )
        .properties(height=250)
    )
    st.altair_chart(hist, use_container_width=True)

# ---------------------------------------------------------------- Distribuição
with aba_dist:
    a, b = st.columns(2)
    box = (
        alt.Chart(sel, title="Distribuição do valor dos pedidos (US$)")
        .mark_boxplot(color=AZUL_CLARO, size=60, extent=1.5)
        .encode(y=alt.Y("total:Q", title="Total do pedido"))
        .properties(height=300)
    )
    a.altair_chart(box, use_container_width=True)

    faixas = (
        sel.assign(
            faixa=pd.cut(
                sel["total"],
                bins=[0, 50, 100, 150, 200, 300, float("inf")],
                labels=["até 50", "50–100", "100–150", "150–200", "200–300", "300+"],
            )
        )
        .groupby("faixa", observed=False)
        .size()
        .reset_index(name="pedidos")
    )
    faixas["faixa"] = faixas["faixa"].astype(str)
    b.altair_chart(
        alt.Chart(faixas, title="Pedidos por faixa de valor (US$)")
        .mark_bar(color=AZUL_CLARO)
        .encode(
            x=alt.X("faixa:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("pedidos:Q", title="Pedidos", axis=alt.Axis(tickMinStep=1)),
            tooltip=["faixa", "pedidos"],
        )
        .properties(height=300),
        use_container_width=True,
    )

    st.subheader("Pedidos filtrados")
    st.dataframe(
        sel[["pedido", "data_pedido", "cliente", "preco", "quantidade", "imposto", "total", "dias_entrega"]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "data_pedido": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
            "preco": st.column_config.NumberColumn("Preço", format="$%.2f"),
            "imposto": st.column_config.NumberColumn("Imposto", format="$%.2f"),
            "total": st.column_config.NumberColumn("Total", format="$%.2f"),
        },
    )
    st.download_button(
        "Baixar CSV filtrado",
        sel.to_csv(index=False).encode("utf-8"),
        file_name="pedidos_filtrados.csv",
        mime="text/csv",
    )
