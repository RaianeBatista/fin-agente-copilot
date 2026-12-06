"""Read-only, deterministic tools exposed to the financial copilot."""

from datetime import date
from decimal import Decimal
from typing import Any

from src.analytics.repository import get_metrics


def get_portfolio_context(as_of: date) -> dict[str, Any]:
    metrics = get_metrics(as_of)
    return {
        "data_de_referencia": metrics.as_of.isoformat(),
        "saldo_total_em_aberto": str(metrics.open_balance),
        "saldo_vencido": str(metrics.overdue_balance),
        "percentual_vencido_do_saldo_aberto": str(
            (metrics.delinquency_rate * Decimal("100")).quantize(Decimal("0.01"))
        ),
        "titulos_em_aberto": metrics.open_invoice_count,
        "titulos_vencidos": metrics.overdue_invoice_count,
        "aging_vencido": {
            bucket: str(amount) for bucket, amount in metrics.aging.items()
        },
        "maiores_exposicoes_vencidas": [
            {
                "cliente": item["customer_name"],
                "saldo_vencido": str(item["overdue_balance"]),
            }
            for item in metrics.top_overdue_customers
        ],
        "limitacao": (
            "A taxa de atraso e o saldo vencido usam somente titulos com saldo "
            "em aberto e vencimento anterior a data de referencia."
        ),
    }
