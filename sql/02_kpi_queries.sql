-- Saldo em aberto e vencido por cliente.
SELECT
    c.customer_id,
    c.customer_name,
    SUM(r.amount - r.amount_paid) AS open_balance,
    SUM(CASE WHEN r.due_date < CURRENT_DATE
        THEN r.amount - r.amount_paid ELSE 0 END) AS overdue_balance
FROM receivables AS r
JOIN customers AS c ON c.customer_id = r.customer_id
WHERE r.amount > r.amount_paid
GROUP BY c.customer_id, c.customer_name
ORDER BY overdue_balance DESC;

-- Aging de saldo vencido. Ajuste CURRENT_DATE para uma data de referencia
-- fixa nos testes ou demonstracoes reproduziveis.
SELECT
    CASE
        WHEN CURRENT_DATE - due_date BETWEEN 1 AND 30 THEN '1-30 dias'
        WHEN CURRENT_DATE - due_date BETWEEN 31 AND 60 THEN '31-60 dias'
        WHEN CURRENT_DATE - due_date BETWEEN 61 AND 90 THEN '61-90 dias'
        ELSE 'Mais de 90 dias'
    END AS aging_bucket,
    SUM(amount - amount_paid) AS open_balance
FROM receivables
WHERE amount > amount_paid
  AND due_date < CURRENT_DATE
GROUP BY aging_bucket
ORDER BY aging_bucket;
