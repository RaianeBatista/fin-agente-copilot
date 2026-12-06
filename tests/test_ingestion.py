from pathlib import Path

from sqlalchemy import create_engine, select

from src.database import receivables
from src.ingestion.load_receivables import (
    DEFAULT_CSV_PATH,
    load_receivables,
    parse_receivable_row,
)


def _row(**overrides):
    row = {
        "invoice_id": "INV-1",
        "customer_id": "C-1",
        "customer_name": "Cliente A",
        "issue_date": "2026-01-01",
        "due_date": "2026-02-01",
        "paid_date": "",
        "amount": "100.00",
        "amount_paid": "0.00",
        "status": "open",
    }
    row.update(overrides)
    return row


def test_parse_receivable_keeps_money_as_decimal():
    record = parse_receivable_row(_row(amount="123.45"))

    assert str(record["amount"]) == "123.45"
    assert record["paid_date"] is None


def test_parse_receivable_rejects_paid_amount_above_invoice():
    try:
        parse_receivable_row(_row(amount_paid="100.01", status="partial"))
    except ValueError as exc:
        assert "valores de cobranca" in str(exc)
    else:
        raise AssertionError("Esperava rejeitar pagamento acima do valor do titulo")


def test_csv_load_is_repeatable_without_duplicating_receivables():
    engine = create_engine("sqlite://")

    assert load_receivables(Path(DEFAULT_CSV_PATH), engine) == 12
    assert load_receivables(Path(DEFAULT_CSV_PATH), engine) == 12

    with engine.connect() as connection:
        rows = connection.execute(select(receivables)).all()
    assert len(rows) == 12
