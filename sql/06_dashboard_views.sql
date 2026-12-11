-- ============================================================================
-- 06_dashboard_views.sql
-- Purpose : Analytical views for Power BI, executive reporting, and validation.
-- ============================================================================

-- 1. Customer-level RFM Summary View
CREATE OR REPLACE VIEW vw_customer_rfm_summary AS
SELECT
    cs.customer_id,
    cs.country,
    cr.reference_date,
    cr.first_purchase_date,
    cr.last_purchase_date,
    cr.effective_last_date,
    cs.recency_days,
    cs.frequency,
    cs.monetary,
    cr.gross_sales,
    cr.refund_amount,
    cr.refund_invoices,
    cs.r_score,
    cs.f_score,
    cs.m_score,
    cs.rfm_score,
    cs.total_rfm_score,
    cs.segment
FROM customer_segments cs
JOIN customer_rfm cr
  ON cs.customer_id = cr.customer_id;

-- 2. Segment-level Customer Count View
CREATE OR REPLACE VIEW vw_segment_customer_count AS
SELECT
    segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS customer_share_pct
FROM customer_segments
GROUP BY segment;

-- 3. Segment-level Revenue View
CREATE OR REPLACE VIEW vw_segment_revenue AS
SELECT
    cs.segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(cr.gross_sales), 2) AS total_gross_sales,
    ROUND(SUM(cr.refund_amount), 2) AS total_refund_amount,
    ROUND(SUM(cs.monetary), 2) AS total_net_revenue,
    ROUND(AVG(cs.monetary), 2) AS avg_monetary,
    ROUND(AVG(cs.recency_days), 2) AS avg_recency_days,
    ROUND(AVG(cs.frequency), 2) AS avg_frequency,
    ROUND(
        SUM(cs.monetary) * 100.0 / NULLIF(SUM(SUM(cs.monetary)) OVER (), 0),
        2
    ) AS revenue_share_pct
FROM customer_segments cs
JOIN customer_rfm cr
  ON cs.customer_id = cr.customer_id
GROUP BY cs.segment;

-- 4. Overall Business KPIs View
CREATE OR REPLACE VIEW vw_business_kpis AS
SELECT
    COUNT(*) AS total_customers,
    SUM(frequency) AS total_orders,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(SUM(monetary) / NULLIF(SUM(frequency), 0), 2) AS average_order_value,
    ROUND(AVG(recency_days), 2) AS average_recency_days,
    ROUND(
        SUM(CASE WHEN frequency >= 2 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_customer_rate_pct
FROM customer_segments;
