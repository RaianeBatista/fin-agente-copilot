"""Database queries used by analytics and the Streamlit interface."""

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Engine

from src.database import customers, get_engine, receivables


def fetch_receivables(engine: Engine | None = None) -> list[dict[str, Any]]:
    target = engine or get_engine()
    statement = (
        select(
            receivables.c.invoice_id,
            receivables.c.customer_id,
            customers.c.customer_name,
            receivables.c.issue_date,
            receivables.c.due_date,
            receivables.c.paid_date,
            receivables.c.amount,
            receivables.c.amount_paid,
            receivables.c.status,
        )
        .join(customers, receivables.c.customer_id == customers.c.customer_id)
        .order_by(receivables.c.due_date)
    )
    with target.connect() as connection:
        return [dict(row._mapping) for row in connection.execute(statement)]


def count_receivables(engine: Engine | None = None) -> int:
    target = engine or get_engine()
    with target.connect() as connection:
        from sqlalchemy import func

        return int(connection.execute(select(func.count()).select_from(receivables)).scalar_one())


def get_metrics(as_of: date, engine: Engine | None = None):
    from src.analytics.delinquency_metrics import calculate_delinquency_metrics

    return calculate_delinquency_metrics(fetch_receivables(engine), as_of)
