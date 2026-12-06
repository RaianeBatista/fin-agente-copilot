"""Database tables and engine helpers for SQLite and PostgreSQL."""

from functools import lru_cache

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    Table,
    create_engine,
    event,
)
from sqlalchemy.engine import Engine

from src.config import get_database_url

metadata = MetaData()

customers = Table(
    "customers",
    metadata,
    Column("customer_id", String(32), primary_key=True),
    Column("customer_name", String(200), nullable=False),
)

receivables = Table(
    "receivables",
    metadata,
    Column("invoice_id", String(32), primary_key=True),
    Column(
        "customer_id",
        String(32),
        ForeignKey("customers.customer_id"),
        nullable=False,
    ),
    Column("issue_date", Date, nullable=False),
    Column("due_date", Date, nullable=False),
    Column("paid_date", Date),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("amount_paid", Numeric(12, 2), nullable=False, default=0),
    Column("status", String(16), nullable=False),
    CheckConstraint("amount > 0", name="ck_receivables_positive_amount"),
    CheckConstraint(
        "amount_paid >= 0 AND amount_paid <= amount",
        name="ck_receivables_valid_paid_amount",
    ),
    CheckConstraint(
        "status IN ('open', 'partial', 'paid')",
        name="ck_receivables_valid_status",
    ),
)
Index("idx_receivables_due_date", receivables.c.due_date)
Index("idx_receivables_customer_id", receivables.c.customer_id)


@lru_cache(maxsize=4)
def get_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, future=True, connect_args=connect_args)
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def initialize_database(engine: Engine | None = None) -> None:
    target = engine or get_engine()
    metadata.create_all(target)
