-- ============================================================================
-- 03_rfm_calculation.sql
-- Purpose : Calculate customer-level Recency, Frequency, and Monetary metrics
--           matching Python src/rfm_calculation.py business rules.
-- ============================================================================

DELETE FROM customer_segments;
DELETE FROM customer_rfm;

INSERT INTO customer_rfm (
    customer_id,
    country,
    reference_date,
    first_purchase_date,
    last_purchase_date,
    last_activity_date,
    effective_last_date,
    recency_days,
    frequency,
    monetary,
    gross_sales,
    refund_amount,
    refund_invoices,
    total_line_items
)
WITH ref_date_cte AS (
    -- Reference Date = max valid Sale invoice date (truncated to day) + 1 day
    SELECT
        COALESCE(
            TRUNC(MAX(CASE WHEN transaction_type = 'Sale' THEN invoice_date END)),
            TRUNC(MAX(invoice_date))
        ) + 1 AS reference_date
    FROM transactions
),
customer_metrics_cte AS (
    SELECT
        t.customer_id,
        MAX(t.country) KEEP (
            DENSE_RANK LAST ORDER BY t.invoice_date, t.invoice_no, t.stock_code
        ) AS country,
        MIN(CASE WHEN t.transaction_type = 'Sale' THEN TRUNC(t.invoice_date) END) AS first_purchase_date,
        MAX(CASE WHEN t.transaction_type = 'Sale' THEN TRUNC(t.invoice_date) END) AS last_purchase_date,
        TRUNC(MAX(t.invoice_date)) AS last_activity_date,
        COUNT(DISTINCT CASE WHEN t.transaction_type = 'Sale' THEN t.invoice_no END) AS frequency,
        ROUND(SUM(t.line_total), 2) AS monetary,
        ROUND(SUM(CASE WHEN t.transaction_type = 'Sale' THEN t.line_total ELSE 0 END), 2) AS gross_sales,
        ROUND(ABS(SUM(CASE WHEN t.transaction_type = 'Refund' THEN t.line_total ELSE 0 END)), 2) AS refund_amount,
        COUNT(DISTINCT CASE WHEN t.transaction_type = 'Refund' THEN t.invoice_no END) AS refund_invoices,
        COUNT(*) AS total_line_items
    FROM transactions t
    GROUP BY t.customer_id
)
SELECT
    cm.customer_id,
    cm.country,
    r.reference_date,
    cm.first_purchase_date,
    cm.last_purchase_date,
    cm.last_activity_date,
    COALESCE(cm.last_purchase_date, cm.last_activity_date) AS effective_last_date,
    TRUNC(r.reference_date) - TRUNC(COALESCE(cm.last_purchase_date, cm.last_activity_date)) AS recency_days,
    cm.frequency,
    cm.monetary,
    cm.gross_sales,
    cm.refund_amount,
    cm.refund_invoices,
    cm.total_line_items
FROM customer_metrics_cte cm
CROSS JOIN ref_date_cte r;

COMMIT;
