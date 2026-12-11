"""Quantile-based RFM scoring module with deterministic tie-breaking.

Scoring uses exact NTILE(5) partitioning sorted by (metric, CustomerID) so that:
1. Duplicate quantile boundaries never crash the pipeline.
2. Tied values are broken deterministically by CustomerID ascending.
3. Results match Oracle SQL NTILE(5) OVER (ORDER BY ...) 100% row-for-row.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import RFM_QUANTILES


def compute_ntile_scores(
    df: pd.DataFrame,
    value_col: str,
    ascending: bool,
    n_quantiles: int = RFM_QUANTILES,
    tie_breaker_col: str = "CustomerID",
) -> pd.Series:
    """Compute 1..n_quantiles NTILE scores matching SQL NTILE(n_quantiles) OVER (...).

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame containing value_col and tie_breaker_col.
    value_col : str
        Metric column to partition.
    ascending : bool
        If True, higher values receive higher scores (e.g., Frequency, Monetary).
        If False, lower values receive higher scores (e.g., Recency: fewer days = 5).
    n_quantiles : int
        Number of quantile buckets (default 5).
    tie_breaker_col : str
        Secondary sort column for deterministic tie-breaking.
    """
    n_rows = len(df)
    if n_rows == 0:
        return pd.Series(dtype="int64", index=df.index)

    sorted_df = df.sort_values(
        by=[value_col, tie_breaker_col],
        ascending=[ascending, True],
        kind="mergesort",
    )

    q, rem = divmod(n_rows, n_quantiles)
    cutoff = rem * (q + 1)
    positions = np.arange(n_rows)

    buckets = np.where(
        positions < cutoff,
        positions // (q + 1) + 1,
        rem + (positions - cutoff) // max(q, 1) + 1,
    )

    scores = pd.Series(buckets.astype(int), index=sorted_df.index)
    return scores.reindex(df.index)


def score_rfm(
    rfm_df: pd.DataFrame, n_quantiles: int = RFM_QUANTILES
) -> pd.DataFrame:
    """Add R_Score, F_Score, M_Score, RFM_Score, and Total_RFM_Score columns."""
    if rfm_df.empty:
        raise ValueError("Cannot score an empty RFM DataFrame.")

    scored = rfm_df.copy()
    scored["CustomerID"] = scored["CustomerID"].astype(str)

    # Lower Recency (days) -> higher R_Score (sort Recency descending -> bucket 5 is lowest days)
    scored["R_Score"] = compute_ntile_scores(
        scored, "Recency", ascending=False, n_quantiles=n_quantiles
    )
    # Higher Frequency -> higher F_Score
    scored["F_Score"] = compute_ntile_scores(
        scored, "Frequency", ascending=True, n_quantiles=n_quantiles
    )
    # Higher Monetary -> higher M_Score
    scored["M_Score"] = compute_ntile_scores(
        scored, "Monetary", ascending=True, n_quantiles=n_quantiles
    )

    scored["RFM_Score"] = (
        scored["R_Score"].astype(str)
        + scored["F_Score"].astype(str)
        + scored["M_Score"].astype(str)
    )
    scored["Total_RFM_Score"] = (
        scored["R_Score"] + scored["F_Score"] + scored["M_Score"]
    ).astype(int)

    return scored
