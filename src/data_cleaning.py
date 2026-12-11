"""Data loading, cleaning, and data quality reporting for Online Retail RFM analysis."""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import (
    CLEANED_TRANSACTIONS_FILE,
    DATA_QUALITY_REPORT_FILE,
    RAW_DATA_FILE,
    UCI_ONLINE_RETAIL_ZIP_URL,
)


REQUIRED_COLUMNS: list[str] = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]


def generate_synthetic_retail_data(
    output_path: Path = RAW_DATA_FILE, seed: int = 42
) -> Path:
    """Generate a realistic synthetic e-commerce dataset with >= 500 customers
    and >= 2,000 transactions, including all required RFM edge cases.
    """
    rng = np.random.default_rng(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    products = [
        ("85123A", "WHITE HANGING HEART T-LIGHT HOLDER", 2.55),
        ("71053", "WHITE METAL LANTERN", 3.39),
        ("84406B", "CREAM CUPID HEARTS COAT HANGER", 2.75),
        ("84029G", "KNITTED UNION FLAG HOT WATER BOTTLE", 3.39),
        ("22752", "SET 7 BABUSHKA NESTING BOXES", 7.65),
        ("21730", "GLASS STAR FROSTED T-LIGHT HOLDER", 4.25),
        ("22633", "HAND WARMER UNION JACK", 1.85),
        ("22960", "JAM MAKING SET WITH JARS", 4.25),
        ("22913", "RED COAT RACK PARIS FASHION", 4.95),
        ("22423", "REGENCY CAKESTAND 3 TIER", 12.75),
        ("47566", "PARTY BUNTING", 4.95),
        ("23298", "SPOTTY BUNTING", 4.95),
    ]
    countries = [
        "United Kingdom",
        "Germany",
        "France",
        "EIRE",
        "Spain",
        "Netherlands",
        "Belgium",
        "Switzerland",
    ]
    country_weights = [0.75, 0.06, 0.05, 0.04, 0.03, 0.03, 0.02, 0.02]

    rows: list[dict[str, Any]] = []
    start_date = pd.Timestamp("2010-12-01")
    end_date = pd.Timestamp("2011-12-09")
    total_days = (end_date - start_date).days
    invoice_counter = 536365

    # 550 customers with varied behavior across recency/frequency/monetary tiers
    customer_ids = [str(12347 + i) for i in range(550)]

    for idx, cid in enumerate(customer_ids):
        country = str(rng.choice(countries, p=country_weights))

        if idx < 10:
            # Refund-only customers (zero valid purchases)
            invoice_counter += 1
            code, desc, price = products[idx % len(products)]
            dt = start_date + pd.Timedelta(days=int(rng.integers(50, total_days)))
            rows.append(
                {
                    "InvoiceNo": f"C{invoice_counter}",
                    "StockCode": code,
                    "Description": desc,
                    "Quantity": -int(rng.integers(1, 5)),
                    "InvoiceDate": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "UnitPrice": price,
                    "CustomerID": cid,
                    "Country": country,
                }
            )
            continue

        if idx < 90:
            # Single-order customers across different recencies
            n_orders = 1
            day_low, day_high = 1, total_days
        elif idx < 220:
            # Champions / Loyal high-frequency recent buyers
            n_orders = int(rng.integers(5, 12))
            day_low, day_high = total_days - 90, total_days
        elif idx < 360:
            # At-risk lapsed frequent/mid buyers
            n_orders = int(rng.integers(2, 6))
            day_low, day_high = 30, total_days - 120
        else:
            # General / Lost mix
            n_orders = int(rng.integers(1, 5))
            day_low, day_high = 1, total_days - 60

        for order_i in range(n_orders):
            invoice_counter += 1
            inv_no = str(invoice_counter)
            dt = start_date + pd.Timedelta(
                days=int(rng.integers(day_low, max(day_low + 1, day_high))),
                hours=int(rng.integers(8, 19)),
                minutes=int(rng.integers(0, 60)),
            )
            n_items = int(rng.integers(1, 5))
            for _ in range(n_items):
                code, desc, price = products[int(rng.integers(0, len(products)))]
                qty = int(rng.integers(1, 15))
                rows.append(
                    {
                        "InvoiceNo": inv_no,
                        "StockCode": code,
                        "Description": desc,
                        "Quantity": qty,
                        "InvoiceDate": dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "UnitPrice": price,
                        "CustomerID": cid,
                        "Country": country,
                    }
                )
            # Inject partial refunds for ~10% of multi-order transactions
            if order_i == 0 and idx % 11 == 0:
                invoice_counter += 1
                code, desc, price = products[0]
                rows.append(
                    {
                        "InvoiceNo": f"C{invoice_counter}",
                        "StockCode": code,
                        "Description": desc,
                        "Quantity": -1,
                        "InvoiceDate": (dt + pd.Timedelta(days=2)).strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "UnitPrice": price,
                        "CustomerID": cid,
                        "Country": country,
                    }
                )

    # Inject duplicate rows (50 duplicates)
    rows.extend(rows[:50])

    # Inject missing CustomerID rows (120 rows)
    for _ in range(120):
        invoice_counter += 1
        code, desc, price = products[int(rng.integers(0, len(products)))]
        dt = start_date + pd.Timedelta(days=int(rng.integers(0, total_days)))
        rows.append(
            {
                "InvoiceNo": str(invoice_counter),
                "StockCode": code,
                "Description": desc,
                "Quantity": int(rng.integers(1, 10)),
                "InvoiceDate": dt.strftime("%Y-%m-%d %H:%M:%S"),
                "UnitPrice": price,
                "CustomerID": np.nan,
                "Country": "United Kingdom",
            }
        )

    # Inject zero-price / negative quantity edge rows
    rows.append(
        {
            "InvoiceNo": "599998",
            "StockCode": "22423",
            "Description": "DAMAGED STOCK ADJUSTMENT",
            "Quantity": -5,
            "InvoiceDate": "2011-06-15 10:00:00",
            "UnitPrice": 0.0,
            "CustomerID": np.nan,
            "Country": "United Kingdom",
        }
    )

    df = pd.DataFrame(rows, columns=REQUIRED_COLUMNS)
    df.to_csv(output_path, index=False)
    return output_path


def download_or_generate_raw_data(raw_path: Path = RAW_DATA_FILE) -> Path:
    """Ensure the raw CSV exists. Never overwrites an existing raw dataset.

    Attempts to download the UCI Online Retail dataset (ID 352) and convert it
    to CSV. Falls back to synthetic data generation if the download fails.
    """
    if raw_path.exists() and raw_path.stat().st_size > 0:
        return raw_path

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(
            UCI_ONLINE_RETAIL_ZIP_URL,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            zip_bytes = resp.read()

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            excel_names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if excel_names:
                with zf.open(excel_names[0]) as fh:
                    df = pd.read_excel(io.BytesIO(fh.read()), dtype={"InvoiceNo": str, "StockCode": str})
            elif csv_names:
                with zf.open(csv_names[0]) as fh:
                    df = pd.read_csv(fh, dtype={"InvoiceNo": str, "StockCode": str})
            else:
                raise ValueError("Archive contained no .xlsx or .csv file.")

        df = df[REQUIRED_COLUMNS].copy()
        df.to_csv(raw_path, index=False)
        return raw_path
    except Exception as exc:
        print(
            f"[WARN] Could not download UCI Online Retail dataset ({exc}). "
            "Generating synthetic fallback dataset instead."
        )
        return generate_synthetic_retail_data(raw_path)


def _format_customer_id(series: pd.Series) -> pd.Series:
    """Convert CustomerID values like 17850.0 or '17850.0' into clean strings '17850'."""
    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.str.replace(r"\.0$", "", regex=True)
    cleaned = cleaned.replace({"nan": np.nan, "None": np.nan, "": np.nan, "<NA>": np.nan})
    return cleaned


def load_raw_data(raw_path: Path = RAW_DATA_FILE) -> pd.DataFrame:
    """Load the raw retail CSV while preserving string identifiers."""
    return pd.read_csv(
        raw_path,
        dtype={
            "InvoiceNo": str,
            "StockCode": str,
            "Description": str,
            "CustomerID": str,
            "Country": str,
        },
        low_memory=False,
    )


def clean_transactions(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw retail transactions and collect detailed data quality metrics.

    Rules:
    1. Validate required schema columns.
    2. Record initial missing values before transformations.
    3. Remove exact duplicate transaction rows.
    4. Parse and validate InvoiceDate, Quantity, and UnitPrice.
    5. Exclude rows with missing CustomerID from customer-level RFM data.
    6. Exclude rows with Quantity == 0 or UnitPrice <= 0.
    7. Classify invoices starting with 'C' or negative Quantity as 'Refund';
       ensure Refund quantities are negative and Sale quantities are positive.
    8. Compute LineTotal = Quantity * UnitPrice.
    """
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    work = df.copy()
    raw_rows = int(len(work))

    # Inspect missing values on raw input
    raw_missing_counts = {
        col: int(work[col].isna().sum() + (work[col].astype(str).str.strip() == "").sum())
        if work[col].dtype == object
        else int(work[col].isna().sum())
        for col in REQUIRED_COLUMNS
    }

    # Normalize string columns
    for col in ["InvoiceNo", "StockCode", "Description", "Country"]:
        work[col] = work[col].astype(str).str.strip()
        work.loc[work[col].isin(["nan", "None", "<NA>", ""]), col] = np.nan

    work["CustomerID"] = _format_customer_id(work["CustomerID"])
    work["Description"] = work["Description"].fillna("Unknown Product")
    work["Country"] = work["Country"].fillna("Unknown")

    # Remove exact duplicates
    before_dedup = len(work)
    work = work.drop_duplicates(subset=REQUIRED_COLUMNS, keep="first").copy()
    duplicates_removed = int(before_dedup - len(work))

    # Parse dates & numeric fields
    work["InvoiceDate"] = pd.to_datetime(work["InvoiceDate"], errors="coerce")
    invalid_dates = int(work["InvoiceDate"].isna().sum())
    work = work.dropna(subset=["InvoiceDate", "InvoiceNo"]).copy()

    work["Quantity"] = pd.to_numeric(work["Quantity"], errors="coerce")
    work["UnitPrice"] = pd.to_numeric(work["UnitPrice"], errors="coerce")
    invalid_numeric = int(work["Quantity"].isna().sum() + work["UnitPrice"].isna().sum())
    work = work.dropna(subset=["Quantity", "UnitPrice"]).copy()

    # Exclude missing CustomerID
    missing_customer_id_rows = int(work["CustomerID"].isna().sum())
    work = work.dropna(subset=["CustomerID"]).copy()

    # Exclude Quantity == 0 or UnitPrice <= 0
    zero_qty_rows = int((work["Quantity"] == 0).sum())
    non_positive_price_rows = int((work["UnitPrice"] <= 0).sum())
    work = work[(work["Quantity"] != 0) & (work["UnitPrice"] > 0)].copy()

    # Identify cancellations and refunds
    is_cancelled_prefix = work["InvoiceNo"].str.upper().str.startswith("C")
    is_negative_qty = work["Quantity"] < 0
    work["IsCancelled"] = is_cancelled_prefix | is_negative_qty
    work["TransactionType"] = np.where(work["IsCancelled"], "Refund", "Sale")

    # Enforce sign convention: Refund -> negative Quantity, Sale -> positive Quantity
    work.loc[work["IsCancelled"], "Quantity"] = -work.loc[
        work["IsCancelled"], "Quantity"
    ].abs()
    work.loc[~work["IsCancelled"], "Quantity"] = work.loc[
        ~work["IsCancelled"], "Quantity"
    ].abs()

    work["Quantity"] = work["Quantity"].astype(int)
    work["UnitPrice"] = work["UnitPrice"].round(4)
    work["LineTotal"] = (work["Quantity"] * work["UnitPrice"]).round(2)
    work["InvoiceDateOnly"] = work["InvoiceDate"].dt.normalize()

    work = work.sort_values(["InvoiceDate", "InvoiceNo", "StockCode"]).reset_index(
        drop=True
    )

    sale_rows = int((work["TransactionType"] == "Sale").sum())
    refund_rows = int((work["TransactionType"] == "Refund").sum())

    metrics: dict[str, Any] = {
        "raw_row_count": raw_rows,
        "raw_missing_counts": raw_missing_counts,
        "duplicates_removed": duplicates_removed,
        "invalid_dates_removed": invalid_dates,
        "invalid_numeric_removed": invalid_numeric,
        "missing_customer_id_removed": missing_customer_id_rows,
        "zero_quantity_removed": zero_qty_rows,
        "non_positive_price_removed": non_positive_price_rows,
        "cleaned_row_count": int(len(work)),
        "valid_sale_rows": sale_rows,
        "refund_cancellation_rows": refund_rows,
        "distinct_customers": int(work["CustomerID"].nunique()),
        "distinct_valid_invoices": int(
            work.loc[work["TransactionType"] == "Sale", "InvoiceNo"].nunique()
        ),
        "distinct_refund_invoices": int(
            work.loc[work["TransactionType"] == "Refund", "InvoiceNo"].nunique()
        ),
        "gross_sales_revenue": float(
            round(work.loc[work["TransactionType"] == "Sale", "LineTotal"].sum(), 2)
        ),
        "refund_revenue_impact": float(
            round(work.loc[work["TransactionType"] == "Refund", "LineTotal"].sum(), 2)
        ),
        "net_revenue": float(round(work["LineTotal"].sum(), 2)),
        "min_date": str(work["InvoiceDate"].min()),
        "max_date": str(work["InvoiceDate"].max()),
    }
    return work, metrics


def save_data_quality_report(
    metrics: dict[str, Any], output_path: Path = DATA_QUALITY_REPORT_FILE
) -> Path:
    """Write a comprehensive Markdown Data Quality Report from cleaning metrics."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    missing_rows = "\n".join(
        f"| `{col}` | {cnt:,} |"
        for col, cnt in metrics["raw_missing_counts"].items()
    )

    excluded_total = (
        metrics["raw_row_count"] - metrics["cleaned_row_count"]
    )
    retention_pct = (
        (metrics["cleaned_row_count"] / metrics["raw_row_count"] * 100.0)
        if metrics["raw_row_count"] > 0
        else 0.0
    )

    content = f"""# Data Quality Report

## 1. Executive Summary

- **Raw Transaction Rows**: {metrics['raw_row_count']:,}
- **Cleaned Transaction Rows**: {metrics['cleaned_row_count']:,} ({retention_pct:.2f}% retained)
- **Total Excluded Rows**: {excluded_total:,}
- **Distinct Identified Customers**: {metrics['distinct_customers']:,}
- **Transaction Date Range**: `{metrics['min_date']}` to `{metrics['max_date']}`

## 2. Raw Missing Value Inspection

| Column | Missing / Blank Count |
| --- | ---: |
{missing_rows}

## 3. Cleaning & Exclusion Breakdown

| Cleaning Step | Rows Removed / Affected | Rationale |
| --- | ---: | --- |
| Exact Duplicate Removal | {metrics['duplicates_removed']:,} | Prevent double-counting identical line items. |
| Invalid `InvoiceDate` | {metrics['invalid_dates_removed']:,} | Cannot compute Recency without a valid timestamp. |
| Invalid Numeric `Quantity` / `UnitPrice` | {metrics['invalid_numeric_removed']:,} | Non-numeric values cannot contribute to Monetary totals. |
| Missing `CustomerID` | {metrics['missing_customer_id_removed']:,} | Guest / unidentified transactions cannot be assigned to customer RFM profiles. |
| Zero `Quantity` | {metrics['zero_quantity_removed']:,} | Zero-quantity rows represent non-monetary ledger artifacts. |
| Non-Positive `UnitPrice` (`<= 0`) | {metrics['non_positive_price_removed']:,} | Free promotional items or manual write-offs (`UnitPrice <= 0`) are excluded from revenue calculations. |

## 4. Refunds, Cancellations, and Revenue Reconciliation

- **Valid Sale Line Items (`TransactionType = 'Sale'`)**: {metrics['valid_sale_rows']:,} across {metrics['distinct_valid_invoices']:,} distinct invoices
- **Refund / Cancellation Line Items (`TransactionType = 'Refund'`)**: {metrics['refund_cancellation_rows']:,} across {metrics['distinct_refund_invoices']:,} distinct credit invoices
- **Gross Valid Sales Revenue**: {metrics['gross_sales_revenue']:,.2f}
- **Refund / Cancellation Revenue Impact**: {metrics['refund_revenue_impact']:,.2f}
- **Net Revenue (Sales + Refunds)**: {metrics['net_revenue']:,.2f}

> [!NOTE]
> **Refund Policy**: Invoices starting with `'C'` or having negative `Quantity` are explicitly tagged as `Refund` (`IsCancelled = True`) with negative `LineTotal`. They do **not** increment `Frequency` (distinct valid purchase invoices), and they deduct from `Monetary` so partial refunds, full refunds, and refund-only customers are accurately reflected without inflating purchase counts.
"""
    output_path.write_text(content, encoding="utf-8")
    return output_path


def run_cleaning_pipeline(
    raw_path: Path = RAW_DATA_FILE,
    cleaned_path: Path = CLEANED_TRANSACTIONS_FILE,
    report_path: Path = DATA_QUALITY_REPORT_FILE,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run the full ingestion and cleaning stage and persist cleaned CSV + report."""
    download_or_generate_raw_data(raw_path)
    raw_df = load_raw_data(raw_path)
    cleaned_df, metrics = clean_transactions(raw_df)

    cleaned_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(cleaned_path, index=False)
    save_data_quality_report(metrics, report_path)
    return cleaned_df, metrics
