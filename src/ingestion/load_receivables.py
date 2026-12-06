"""Validate and load receivables from the project's CSV format."""

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Engine

from src.database import customers, get_engine, initialize_database, receivables

DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "raw" / "sample_receivables.csv"
)


def _parse_date(value: str, field: str, invoice_id: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{invoice_id}: data invalida em {field}: {value!r}") from exc


def _parse_amount(value: str, field: str, invoice_id: str) -> Decimal:
    try:
        amount = Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{invoice_id}: valor invalido em {field}: {value!r}") from exc
    if not amount.is_finite():
        raise ValueError(f"{invoice_id}: valor nao finito em {field}")
    return amount.quantize(Decimal("0.01"))


def parse_receivable_row(row: dict[str, str]) -> dict[str, Any]:
    invoice_id = row["invoice_id"].strip()
    if not invoice_id:
        raise ValueError("invoice_id nao pode ficar vazio")

    amount = _parse_amount(row["amount"], "amount", invoice_id)
    amount_paid = _parse_amount(row["amount_paid"], "amount_paid", invoice_id)
    status = row["status"].strip().lower()
    expected_status = (
        "paid" if amount_paid == amount else "partial" if amount_paid > 0 else "open"
    )
    if amount <= 0 or amount_paid < 0 or amount_paid > amount:
        raise ValueError(f"{invoice_id}: valores de cobranca ou pagamento invalidos")
    if status != expected_status:
        raise ValueError(
            f"{invoice_id}: status {status!r} inconsistente; "
            f"esperado {expected_status!r}"
        )

    customer_id = row["customer_id"].strip()
    customer_name = row["customer_name"].strip()
    if not customer_id or not customer_name:
        raise ValueError(f"{invoice_id}: cliente sem identificador ou nome")

    issue_date = _parse_date(row["issue_date"], "issue_date", invoice_id)
    due_date = _parse_date(row["due_date"], "due_date", invoice_id)
    paid_date = _parse_date(row["paid_date"], "paid_date", invoice_id)
    if issue_date is None or due_date is None:
        raise ValueError(f"{invoice_id}: issue_date e due_date sao obrigatorias")
    if (amount_paid == amount) != (paid_date is not None):
        raise ValueError(
            f"{invoice_id}: paid_date deve existir somente para cobrancas quitadas"
        )

    return {
        "invoice_id": invoice_id,
        "customer_id": customer_id,
        "customer_name": customer_name,
        "issue_date": issue_date,
        "due_date": due_date,
        "paid_date": paid_date,
        "amount": amount,
        "amount_paid": amount_paid,
        "status": status,
    }


def load_receivables(
    csv_path: str | Path = DEFAULT_CSV_PATH,
    engine: Engine | None = None,
) -> int:
    """Insert or update CSV records without deleting data already in the database."""
    target = engine or get_engine()
    initialize_database(target)
    loaded_count = 0

    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required_columns = {
            "invoice_id",
            "customer_id",
            "customer_name",
            "issue_date",
            "due_date",
            "paid_date",
            "amount",
            "amount_paid",
            "status",
        }
        missing_columns = required_columns.difference(reader.fieldnames or [])
        if missing_columns:
            raise ValueError(
                "Colunas ausentes no CSV: " + ", ".join(sorted(missing_columns))
            )

        with target.begin() as connection:
            for raw_row in reader:
                row = parse_receivable_row(raw_row)
                customer = {
                    "customer_id": row["customer_id"],
                    "customer_name": row["customer_name"],
                }
                existing_customer = connection.execute(
                    select(customers.c.customer_id).where(
                        customers.c.customer_id == customer["customer_id"]
                    )
                ).first()
                if existing_customer:
                    connection.execute(
                        customers.update()
                        .where(customers.c.customer_id == customer["customer_id"])
                        .values(customer_name=customer["customer_name"])
                    )
                else:
                    connection.execute(customers.insert().values(**customer))

                values = {key: value for key, value in row.items() if key != "customer_name"}
                existing_invoice = connection.execute(
                    select(receivables.c.invoice_id).where(
                        receivables.c.invoice_id == row["invoice_id"]
                    )
                ).first()
                if existing_invoice:
                    connection.execute(
                        receivables.update()
                        .where(receivables.c.invoice_id == row["invoice_id"])
                        .values(**values)
                    )
                else:
                    connection.execute(receivables.insert().values(**values))
                loaded_count += 1

    return loaded_count


if __name__ == "__main__":
    print(f"Registros carregados/atualizados: {load_receivables()}")
