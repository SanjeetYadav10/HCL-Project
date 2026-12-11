"""Unit tests for customer segmentation rules, edge cases, and reconciliation."""

from __future__ import annotations

import pandas as pd
import pytest

from config import SEGMENT_ORDER
from src.customer_segmentation import (
    assign_segment_label,
    build_segment_summary,
    segment_customers,
)


def test_all_edge_cases_receive_valid_non_null_segment() -> None:
    scored = pd.DataFrame(
        [
            # Champion
            {"CustomerID": "C1", "Recency": 2, "Frequency": 10, "Monetary": 2000.0, "R_Score": 5, "F_Score": 5, "M_Score": 5, "RFM_Score": "555", "Total_RFM_Score": 15},
            # Loyal Customer
            {"CustomerID": "C2", "Recency": 20, "Frequency": 4, "Monetary": 300.0, "R_Score": 3, "F_Score": 4, "M_Score": 3, "RFM_Score": "343", "Total_RFM_Score": 10},
            # Potential Loyalist (single-order recent)
            {"CustomerID": "C3", "Recency": 4, "Frequency": 1, "Monetary": 80.0, "R_Score": 5, "F_Score": 1, "M_Score": 2, "RFM_Score": "512", "Total_RFM_Score": 8},
            # At Risk (lapsed high spender)
            {"CustomerID": "C4", "Recency": 90, "Frequency": 5, "Monetary": 1500.0, "R_Score": 2, "F_Score": 5, "M_Score": 5, "RFM_Score": "255", "Total_RFM_Score": 12},
            # Lost Customer (old single order)
            {"CustomerID": "C5", "Recency": 300, "Frequency": 1, "Monetary": 25.0, "R_Score": 1, "F_Score": 1, "M_Score": 1, "RFM_Score": "111", "Total_RFM_Score": 3},
            # Refund-only customer (Frequency == 0)
            {"CustomerID": "C6", "Recency": 3, "Frequency": 0, "Monetary": -40.0, "R_Score": 5, "F_Score": 1, "M_Score": 1, "RFM_Score": "511", "Total_RFM_Score": 7},
            # Zero monetary value customer
            {"CustomerID": "C7", "Recency": 5, "Frequency": 1, "Monetary": 0.0, "R_Score": 4, "F_Score": 1, "M_Score": 1, "RFM_Score": "411", "Total_RFM_Score": 6},
            # Negative monetary value customer with 1 purchase + excess refund
            {"CustomerID": "C8", "Recency": 6, "Frequency": 1, "Monetary": -15.0, "R_Score": 4, "F_Score": 1, "M_Score": 1, "RFM_Score": "411", "Total_RFM_Score": 6},
        ]
    )

    segmented = segment_customers(scored)
    assert segmented["Segment"].isna().sum() == 0
    assert set(segmented["Segment"]).issubset(set(SEGMENT_ORDER))

    seg_map = segmented.set_index("CustomerID")["Segment"].to_dict()
    assert seg_map["C1"] == "Champions"
    assert seg_map["C2"] == "Loyal Customers"
    assert seg_map["C3"] == "Potential Loyalists"
    assert seg_map["C4"] == "At Risk"
    assert seg_map["C5"] == "Lost Customers"
    assert seg_map["C6"] == "Lost Customers"
    assert seg_map["C7"] == "Lost Customers"
    assert seg_map["C8"] == "Lost Customers"


def test_every_125_rfm_score_combination_maps_cleanly() -> None:
    for r in range(1, 6):
        for f in range(1, 6):
            for m in range(1, 6):
                label = assign_segment_label(r, f, m, frequency=f, monetary=100.0)
                assert label in SEGMENT_ORDER


def test_empty_dataframe_and_empty_segments_summary() -> None:
    with pytest.raises(ValueError):
        segment_customers(pd.DataFrame())

    # Subset containing only Champions leaves other 4 segments empty without crashing
    subset = pd.DataFrame(
        [
            {"CustomerID": "C1", "Recency": 1, "Frequency": 5, "Monetary": 500.0, "R_Score": 5, "F_Score": 5, "M_Score": 5, "RFM_Score": "555", "Total_RFM_Score": 15, "Segment": "Champions"},
            {"CustomerID": "C2", "Recency": 2, "Frequency": 4, "Monetary": 400.0, "R_Score": 5, "F_Score": 4, "M_Score": 4, "RFM_Score": "544", "Total_RFM_Score": 13, "Segment": "Champions"},
        ]
    )
    summary = build_segment_summary(subset)
    assert len(summary) == 1
    assert summary["CustomerCount"].sum() == 2
    assert summary["TotalRevenue"].sum() == 900.0


def test_sql_ntile_and_case_parity() -> None:
    """Verify Python NTILE(5) + CASE segmentation matches SQL window/CASE logic row-for-row."""
    import sqlite3

    from src.rfm_scoring import score_rfm

    rfm_df = pd.DataFrame(
        [
            {"CustomerID": f"CUST_{i:03d}", "Recency": (i * 17) % 120 + 1, "Frequency": (i % 7), "Monetary": round((i - 3) * 45.25, 2)}
            for i in range(42)
        ]
    )
    py_seg = segment_customers(score_rfm(rfm_df)).sort_values("CustomerID").reset_index(drop=True)

    conn = sqlite3.connect(":memory:")
    rfm_df.to_sql("customer_rfm", conn, index=False, if_exists="replace")
    sql_query = """
    WITH scored AS (
        SELECT
            CustomerID,
            Recency,
            Frequency,
            Monetary,
            NTILE(5) OVER (ORDER BY Recency DESC, CustomerID ASC) AS R_Score,
            NTILE(5) OVER (ORDER BY Frequency ASC, CustomerID ASC) AS F_Score,
            NTILE(5) OVER (ORDER BY Monetary ASC, CustomerID ASC) AS M_Score
        FROM customer_rfm
    )
    SELECT
        CustomerID,
        R_Score,
        F_Score,
        M_Score,
        CASE
            WHEN Frequency <= 0 OR Monetary <= 0 THEN 'Lost Customers'
            WHEN R_Score >= 4 AND F_Score >= 4 AND M_Score >= 4 THEN 'Champions'
            WHEN R_Score >= 3 AND F_Score >= 3 THEN 'Loyal Customers'
            WHEN (R_Score >= 4 AND F_Score <= 2)
              OR (R_Score = 3 AND F_Score <= 2 AND M_Score >= 3) THEN 'Potential Loyalists'
            WHEN R_Score = 2
              OR (R_Score = 3 AND F_Score <= 2 AND M_Score <= 2) THEN 'At Risk'
            ELSE 'Lost Customers'
        END AS Segment
    FROM scored
    ORDER BY CustomerID ASC
    """
    sql_seg = pd.read_sql_query(sql_query, conn)
    conn.close()

    assert py_seg["R_Score"].equals(sql_seg["R_Score"])
    assert py_seg["F_Score"].equals(sql_seg["F_Score"])
    assert py_seg["M_Score"].equals(sql_seg["M_Score"])
    assert py_seg["Segment"].equals(sql_seg["Segment"])

