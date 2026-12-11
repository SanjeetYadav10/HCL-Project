-- ============================================================================
-- 05_customer_segments.sql
-- Purpose : Assign every customer to exactly one of the 5 RFM segments using
--           transparent CASE logic matching src/customer_segmentation.py.
-- ============================================================================

DELETE FROM customer_segments;

INSERT INTO customer_segments (
    customer_id,
    country,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    rfm_score,
    total_rfm_score,
    segment
)
WITH segmented_cte AS (
    SELECT
        s.customer_id,
        s.country,
        s.recency_days,
        s.frequency,
        s.monetary,
        s.r_score,
        s.f_score,
        s.m_score,
        s.rfm_score,
        s.total_rfm_score,
        CASE
            WHEN s.frequency <= 0 OR s.monetary <= 0 THEN 'Lost Customers'
            WHEN s.r_score >= 4 AND s.f_score >= 4 AND s.m_score >= 4 THEN 'Champions'
            WHEN s.r_score >= 3 AND s.f_score >= 3 THEN 'Loyal Customers'
            WHEN (s.r_score >= 4 AND s.f_score <= 2)
              OR (s.r_score = 3 AND s.f_score <= 2 AND s.m_score >= 3) THEN 'Potential Loyalists'
            WHEN s.r_score = 2
              OR (s.r_score = 3 AND s.f_score <= 2 AND s.m_score <= 2) THEN 'At Risk'
            ELSE 'Lost Customers'
        END AS segment
    FROM vw_rfm_scores s
)
SELECT
    customer_id,
    country,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    rfm_score,
    total_rfm_score,
    segment
FROM segmented_cte;

COMMIT;
