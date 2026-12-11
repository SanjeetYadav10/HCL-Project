"""Rule-based customer segmentation module using RFM scores."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config import CUSTOMER_SEGMENTS_FILE, SEGMENT_ORDER


def assign_segment_label(
    r_score: int,
    f_score: int,
    m_score: int,
    frequency: int,
    monetary: float,
) -> str:
    """Assign exactly one of the 5 documented customer segments.

    Rules (evaluated top-to-bottom):
    1. Zero valid purchases or non-positive net spend (Frequency <= 0 or Monetary <= 0):
       -> 'Lost Customers'
    2. Champions: R >= 4 and F >= 4 and M >= 4
    3. Loyal Customers: R >= 3 and F >= 3
    4. Potential Loyalists: (R >= 4 and F <= 2) or (R == 3 and F <= 2 and M >= 3)
    5. At Risk: R == 2 or (R == 3 and F <= 2 and M <= 2)
    6. Lost Customers: All remaining customers (i.e., R == 1)
    """
    if frequency <= 0 or monetary <= 0:
        return "Lost Customers"
    if r_score >= 4 and f_score >= 4 and m_score >= 4:
        return "Champions"
    if r_score >= 3 and f_score >= 3:
        return "Loyal Customers"
    if (r_score >= 4 and f_score <= 2) or (
        r_score == 3 and f_score <= 2 and m_score >= 3
    ):
        return "Potential Loyalists"
    if r_score == 2 or (r_score == 3 and f_score <= 2 and m_score <= 2):
        return "At Risk"
    return "Lost Customers"


def segment_customers(scored_df: pd.DataFrame) -> pd.DataFrame:
    """Assign Segment to every customer and validate zero NULLs."""
    if scored_df.empty:
        raise ValueError("Cannot segment an empty DataFrame.")

    segmented = scored_df.copy()
    segmented["Segment"] = [
        assign_segment_label(
            int(r), int(f), int(m), int(freq), float(mon)
        )
        for r, f, m, freq, mon in zip(
            segmented["R_Score"],
            segmented["F_Score"],
            segmented["M_Score"],
            segmented["Frequency"],
            segmented["Monetary"],
        )
    ]

    if segmented["Segment"].isna().any():
        raise ValueError("Segmentation produced NULL segment values.")

    invalid = set(segmented["Segment"].unique()) - set(SEGMENT_ORDER)
    if invalid:
        raise ValueError(f"Unexpected segment labels found: {invalid}")

    return segmented


def build_segment_summary(segmented_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate customer counts, revenue, and averages per segment."""
    total_customers = len(segmented_df)
    total_revenue = float(segmented_df["Monetary"].sum())

    grouped = (
        segmented_df.groupby("Segment", as_index=False)
        .agg(
            CustomerCount=("CustomerID", "count"),
            TotalRevenue=("Monetary", "sum"),
            AvgRecency=("Recency", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgMonetary=("Monetary", "mean"),
            AvgRFMScore=("Total_RFM_Score", "mean"),
        )
    )

    # Ensure deterministic segment ordering
    order_map = {name: idx for idx, name in enumerate(SEGMENT_ORDER)}
    grouped["_sort"] = grouped["Segment"].map(order_map)
    grouped = grouped.sort_values("_sort").drop(columns=["_sort"]).reset_index(
        drop=True
    )

    grouped["CustomerSharePct"] = (
        grouped["CustomerCount"] / total_customers * 100.0
    ).round(2)
    grouped["RevenueSharePct"] = (
        (grouped["TotalRevenue"] / total_revenue * 100.0).round(2)
        if total_revenue != 0
        else 0.0
    )
    for col in [
        "TotalRevenue",
        "AvgRecency",
        "AvgFrequency",
        "AvgMonetary",
        "AvgRFMScore",
    ]:
        grouped[col] = grouped[col].round(2)

    return grouped


def save_customer_segments(
    segmented_df: pd.DataFrame, output_path: Path = CUSTOMER_SEGMENTS_FILE
) -> Path:
    """Persist customer_segments.csv."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    segmented_df.to_csv(output_path, index=False)
    return output_path
