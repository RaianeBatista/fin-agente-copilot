"""Streamlit interface for the receivables copilot."""

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import streamlit as st
from openai import OpenAIError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.financial_copilot import answer_question
from src.analytics.delinquency_metrics import AGING_BUCKETS
from src.analytics.repository import count_receivables, fetch_receivables, get_metrics
from src.database import get_engine, initialize_database
from src.ingestion.load_receivables import load_receivables


def format_brl(value: Decimal) -> str:
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


st.set_page_config(page_title="Fin Agent Copilot", page_icon="📊", layout="wide")
st.title("Fin Agent Copilot")
st.caption("Análise de recebíveis com métricas determinísticas e respostas explicáveis.")

engine = get_engine()
initialize_database(engine)
if count_receivables(engine) == 0:
    load_receivables(engine=engine)

with st.sidebar:
    st.header("Carteira")
    as_of = st.date_input("Data de referência", value=date.today())
    st.caption("Aging e inadimplência consideram somente saldo ainda não pago.")
    if st.button("Recarregar CSV de exemplo"):
        loaded = load_receivables(engine=engine)
        st.success(f"{loaded} títulos carregados ou atualizados.")
        st.rerun()

metrics = get_metrics(as_of, engine)
kpi_columns = st.columns(4)
kpi_columns[0].metric("Saldo em aberto", format_brl(metrics.open_balance))
kpi_columns[1].metric("Saldo vencido", format_brl(metrics.overdue_balance))
kpi_columns[2].metric(
    "Em atraso",
    f"{metrics.delinquency_rate * Decimal('100'):.2f}% do saldo aberto",
)
kpi_columns[3].metric(
    "Títulos vencidos",
    f"{metrics.overdue_invoice_count} / {metrics.open_invoice_count}",
)

left, right = st.columns([1, 1])
with left:
    st.subheader("Aging de recebíveis vencidos")
    st.bar_chart(
        {
            "Saldo vencido (R$)": {
                bucket: float(metrics.aging[bucket]) for bucket in AGING_BUCKETS
            }
        }
    )
with right:
    st.subheader("Maiores exposições vencidas")
    if metrics.top_overdue_customers:
        st.dataframe(
            [
                {
                    "Cliente": item["customer_name"],
                    "Saldo vencido": format_brl(item["overdue_balance"]),
                }
                for item in metrics.top_overdue_customers
            ],
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Nenhum título vencido na data de referência.")

st.subheader("Pergunte sobre a carteira")
st.caption(
    "Exemplos: Qual o valor em aberto? Quais clientes têm maior saldo vencido? "
    "Como está o aging?"
)
question = st.text_input("Sua pergunta", placeholder="Ex.: Qual o valor vencido há mais de 30 dias?")
if st.button("Consultar", type="primary", disabled=not question.strip()):
    with st.spinner("Consultando indicadores..."):
        try:
            st.markdown(answer_question(question, as_of))
        except (OpenAIError, RuntimeError, ValueError) as exc:
            st.error(f"Não foi possível gerar a resposta: {exc}")

with st.expander("Títulos da carteira"):
    st.dataframe(
        [
            {
                "Título": row["invoice_id"],
                "Cliente": row["customer_name"],
                "Vencimento": row["due_date"].isoformat(),
                "Valor": format_brl(row["amount"]),
                "Pago": format_brl(row["amount_paid"]),
                "Status": row["status"],
            }
            for row in fetch_receivables(engine)
        ],
        hide_index=True,
        width="stretch",
    )
