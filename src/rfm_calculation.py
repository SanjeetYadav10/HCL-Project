"""Customer-level RFM (Recency, Frequency, Monetary) calculation module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config import CUSTOMER_RFM_FILE


def compute_reference_date(cleaned_df: pd.DataFrame) -> pd.Timestamp:
    """Compute Reference Date = max valid Sale InvoiceDate (normalized) + 1 day.

    Falls back to max overall InvoiceDate + 1 day if a dataset contains only refunds.
    """
    if cleaned_df.empty:
        raise ValueError("Cannot compute reference date on empty DataFrame.")

    dates = pd.to_datetime(cleaned_df["InvoiceDate"])
    sales_mask = cleaned_df["TransactionType"] == "Sale"
    if sales_mask.any():
        max_valid_date = dates.loc[sales_mask].dt.normalize().max()
    else:
        max_valid_date = dates.dt.normalize().max()

    return max_valid_date + pd.Timedelta(days=1)


def calculate_rfm(
    cleaned_df: pd.DataFrame,
    reference_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Calculate Recency, Frequency, and Monetary metrics per CustomerID.

    Refund Policy:
    - Frequency counts only distinct valid purchase invoices (TransactionType == 'Sale').
      Refund-only customers receive Frequency = 0.
    - Monetary equals net revenue (Gross Sales - Refund Amount = sum of LineTotal).
      Partial refunds reduce Monetary; full refunds yield Monetary = 0; excess refunds
      can yield negative Monetary.
    - Recency equals (ReferenceDate - LastPurchaseDate) in days. For refund-only
      customers with no valid purchase, LastActivityDate is used as a deterministic
      fallback so Recency is never NULL.
    """
    if cleaned_df.empty:
        raise ValueError("Cannot calculate RFM metrics on empty DataFrame.")

    work = cleaned_df.copy()
    work["InvoiceDate"] = pd.to_datetime(work["InvoiceDate"])
    work["InvoiceDateOnly"] = work["InvoiceDate"].dt.normalize()
    work["CustomerID"] = work["CustomerID"].astype(str)

    ref_date = (
        pd.Timestamp(reference_date).normalize()
        if reference_date is not None
        else compute_reference_date(work)
    )

    # Sort deterministically so latest Country selection is reproducible
    work = work.sort_values(["InvoiceDate", "InvoiceNo", "StockCode"]).reset_index(
        drop=True
    )

    all_customers = pd.DataFrame(
        {"CustomerID": sorted(work["CustomerID"].unique())}
    )

    # Overall activity summary per customer
    overall = (
        work.groupby("CustomerID", as_index=False)
        .agg(
            LastActivityDate=("InvoiceDateOnly", "max"),
            Monetary=("LineTotal", "sum"),
            Country=("Country", "last"),
            TotalLineItems=("InvoiceNo", "count"),
        )
    )

    # Valid purchase metrics
    sales = work[work["TransactionType"] == "Sale"]
    if not sales.empty:
        sales_agg = (
            sales.groupby("CustomerID", as_index=False)
            .agg(
                FirstPurchaseDate=("InvoiceDateOnly", "min"),
                LastPurchaseDate=("InvoiceDateOnly", "max"),
                Frequency=("InvoiceNo", "nunique"),
                GrossSales=("LineTotal", "sum"),
            )
        )
    else:
        sales_agg = pd.DataFrame(
            columns=[
                "CustomerID",
                "FirstPurchaseDate",
                "LastPurchaseDate",
                "Frequency",
                "GrossSales",
            ]
        )

    # Refund metrics
    refunds = work[work["TransactionType"] == "Refund"]
    if not refunds.empty:
        refunds_agg = (
            refunds.groupby("CustomerID", as_index=False)
            .agg(
                RefundInvoices=("InvoiceNo", "nunique"),
                RefundLineTotal=("LineTotal", "sum"),
            )
        )
        refunds_agg["RefundAmount"] = refunds_agg["RefundLineTotal"].abs()
        refunds_agg = refunds_agg.drop(columns=["RefundLineTotal"])
    else:
        refunds_agg = pd.DataFrame(
            columns=["CustomerID", "RefundInvoices", "RefundAmount"]
        )

    rfm = (
        all_customers.merge(overall, on="CustomerID", how="left")
        .merge(sales_agg, on="CustomerID", how="left")
        .merge(refunds_agg, on="CustomerID", how="left")
    )

    rfm["Frequency"] = rfm["Frequency"].fillna(0).astype(int)
    rfm["RefundInvoices"] = rfm["RefundInvoices"].fillna(0).astype(int)
    rfm["GrossSales"] = rfm["GrossSales"].fillna(0.0).round(2)
    rfm["RefundAmount"] = rfm["RefundAmount"].fillna(0.0).round(2)
    rfm["Monetary"] = rfm["Monetary"].fillna(0.0).round(2)

    effective_last_date = rfm["LastPurchaseDate"].fillna(rfm["LastActivityDate"])
    rfm["EffectiveLastDate"] = effective_last_date
    rfm["ReferenceDate"] = ref_date
    rfm["Recency"] = (ref_date - effective_last_date).dt.days.astype(int)

    # Format dates cleanly for CSV portability
    for col in [
        "FirstPurchaseDate",
        "LastPurchaseDate",
        "LastActivityDate",
        "EffectiveLastDate",
        "ReferenceDate",
    ]:
        rfm[col] = pd.to_datetime(rfm[col]).dt.strftime("%Y-%m-%d")

    ordered_cols = [
        "CustomerID",
        "Country",
        "ReferenceDate",
        "FirstPurchaseDate",
        "LastPurchaseDate",
        "LastActivityDate",
        "EffectiveLastDate",
        "Recency",
        "Frequency",
        "Monetary",
        "GrossSales",
        "RefundAmount",
        "RefundInvoices",
        "TotalLineItems",
    ]
    return rfm[ordered_cols].sort_values("CustomerID").reset_index(drop=True)


def save_customer_rfm(
    rfm_df: pd.DataFrame, output_path: Path = CUSTOMER_RFM_FILE
) -> Path:
    """Persist customer_rfm.csv."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rfm_df.to_csv(output_path, index=False)
    return output_path
