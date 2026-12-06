"""Deterministic receivables and delinquency metrics."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Iterable, Mapping

AGING_BUCKETS = ("1-30 dias", "31-60 dias", "61-90 dias", "Mais de 90 dias")
ZERO = Decimal("0.00")


@dataclass(frozen=True)
class DelinquencyMetrics:
    as_of: date
    open_balance: Decimal
    overdue_balance: Decimal
    delinquency_rate: Decimal
    open_invoice_count: int
    overdue_invoice_count: int
    aging: dict[str, Decimal]
    top_overdue_customers: list[dict[str, Any]]


def calculate_delinquency_metrics(
    records: Iterable[Mapping[str, Any]], as_of: date
) -> DelinquencyMetrics:
    """Calculate open balance and overdue aging from invoice-level records.

    Delinquency rate is overdue open balance divided by total open balance.
    A receivable is overdue only when its due date is strictly before ``as_of``.
    """
    aging = {bucket: ZERO for bucket in AGING_BUCKETS}
    customer_overdue: dict[str, Decimal] = defaultdict(lambda: ZERO)
    customer_names: dict[str, str] = {}
    open_balance = ZERO
    overdue_balance = ZERO
    open_invoice_count = 0
    overdue_invoice_count = 0

    for record in records:
        amount = Decimal(str(record["amount"]))
        amount_paid = Decimal(str(record.get("amount_paid", ZERO)))
        balance = max(amount - amount_paid, ZERO)
        if balance == ZERO:
            continue

        due_date = record["due_date"]
        if isinstance(due_date, str):
            due_date = date.fromisoformat(due_date)
        open_balance += balance
        open_invoice_count += 1

        if due_date >= as_of:
            continue

        days_overdue = (as_of - due_date).days
        bucket = (
            AGING_BUCKETS[0]
            if days_overdue <= 30
            else AGING_BUCKETS[1]
            if days_overdue <= 60
            else AGING_BUCKETS[2]
            if days_overdue <= 90
            else AGING_BUCKETS[3]
        )
        overdue_balance += balance
        overdue_invoice_count += 1
        aging[bucket] += balance

        customer_id = str(record.get("customer_id", "Desconhecido"))
        customer_names[customer_id] = str(
            record.get("customer_name", customer_id)
        )
        customer_overdue[customer_id] += balance

    delinquency_rate = (
        overdue_balance / open_balance if open_balance else ZERO
    )
    top_customers = [
        {
            "customer_id": customer_id,
            "customer_name": customer_names[customer_id],
            "overdue_balance": balance,
        }
        for customer_id, balance in sorted(
            customer_overdue.items(), key=lambda item: (-item[1], item[0])
        )[:5]
    ]

    return DelinquencyMetrics(
        as_of=as_of,
        open_balance=open_balance.quantize(Decimal("0.01")),
        overdue_balance=overdue_balance.quantize(Decimal("0.01")),
        delinquency_rate=delinquency_rate,
        open_invoice_count=open_invoice_count,
        overdue_invoice_count=overdue_invoice_count,
        aging=aging,
        top_overdue_customers=top_customers,
    )
