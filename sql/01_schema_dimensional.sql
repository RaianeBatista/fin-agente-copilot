CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_name VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS receivables (
    invoice_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    paid_date DATE,
    amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    amount_paid NUMERIC(12, 2) NOT NULL DEFAULT 0
        CHECK (amount_paid >= 0 AND amount_paid <= amount),
    status VARCHAR(16) NOT NULL
        CHECK (status IN ('open', 'partial', 'paid'))
);

CREATE INDEX IF NOT EXISTS idx_receivables_due_date
    ON receivables(due_date);
CREATE INDEX IF NOT EXISTS idx_receivables_customer_id
    ON receivables(customer_id);
