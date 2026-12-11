-- ============================================================================
-- 04_rfm_scoring.sql
-- Purpose : Compute quantile-based R, F, M scores (1..5) using NTILE(5) with
--           deterministic tie-breaking by customer_id ASC.
-- ============================================================================

CREATE OR REPLACE VIEW vw_rfm_scores AS
WITH scored_cte AS (
    SELECT
        customer_id,
        country,
        recency_days,
        frequency,
        monetary,
        -- Reversed Recency: lowest recency_days gets R_Score = 5
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_id ASC) AS r_score,
        -- Higher frequency gets F_Score = 5
        NTILE(5) OVER (ORDER BY frequency ASC, customer_id ASC) AS f_score,
        -- Higher net monetary value gets M_Score = 5
        NTILE(5) OVER (ORDER BY monetary ASC, customer_id ASC) AS m_score
    FROM customer_rfm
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
    TO_CHAR(r_score) || TO_CHAR(f_score) || TO_CHAR(m_score) AS rfm_score,
    (r_score + f_score + m_score) AS total_rfm_score
FROM scored_cte;
