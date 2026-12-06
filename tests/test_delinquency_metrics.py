from datetime import date
from decimal import Decimal

from src.analytics.delinquency_metrics import calculate_delinquency_metrics


def test_metrics_use_remaining_balance_and_strict_due_date_boundary():
    records = [
        {
            "amount": Decimal("100.00"),
            "amount_paid": Decimal("25.00"),
            "due_date": date(2026, 11, 5),
            "customer_id": "C-1",
            "customer_name": "Cliente A",
        },
        {
            "amount": Decimal("50.00"),
            "amount_paid": Decimal("0.00"),
            "due_date": date(2026, 12, 6),
            "customer_id": "C-2",
            "customer_name": "Cliente B",
        },
        {
            "amount": Decimal("40.00"),
            "amount_paid": Decimal("40.00"),
            "due_date": date(2026, 10, 1),
            "customer_id": "C-3",
            "customer_name": "Cliente C",
        },
    ]

    metrics = calculate_delinquency_metrics(records, date(2026, 12, 6))

    assert metrics.open_balance == Decimal("125.00")
    assert metrics.overdue_balance == Decimal("75.00")
    assert metrics.delinquency_rate == Decimal("0.6")
    assert metrics.open_invoice_count == 2
    assert metrics.overdue_invoice_count == 1
    assert metrics.aging["31-60 dias"] == Decimal("75.00")
    assert metrics.top_overdue_customers[0]["customer_name"] == "Cliente A"


def test_metrics_assign_exact_aging_boundaries():
    records = [
        {"amount": 10, "amount_paid": 0, "due_date": date(2026, 11, 6)},
        {"amount": 20, "amount_paid": 0, "due_date": date(2026, 10, 7)},
        {"amount": 30, "amount_paid": 0, "due_date": date(2026, 9, 7)},
        {"amount": 40, "amount_paid": 0, "due_date": date(2026, 9, 6)},
    ]

    metrics = calculate_delinquency_metrics(records, date(2026, 12, 6))

    assert metrics.aging == {
        "1-30 dias": Decimal("10.00"),
        "31-60 dias": Decimal("20.00"),
        "61-90 dias": Decimal("30.00"),
        "Mais de 90 dias": Decimal("40.00"),
    }


def test_metrics_return_zero_rate_for_empty_open_portfolio():
    metrics = calculate_delinquency_metrics([], date(2026, 12, 6))

    assert metrics.open_balance == Decimal("0.00")
    assert metrics.overdue_balance == Decimal("0.00")
    assert metrics.delinquency_rate == Decimal("0.00")
