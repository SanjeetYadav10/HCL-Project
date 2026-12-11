"""End-to-end RFM Customer Segmentation pipeline entrypoint.

Run from the repository root with:
    python -m src.main
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from config import (
    CLEANED_TRANSACTIONS_FILE,
    CUSTOMER_RFM_FILE,
    CUSTOMER_SEGMENTS_FILE,
    DASHBOARD_ASSETS_DIR,
    DATA_QUALITY_REPORT_FILE,
    DIM_CUSTOMER_FILE,
    DIM_DATE_FILE,
    DIM_SEGMENT_FILE,
    FACT_TRANSACTIONS_FILE,
    HAND_VERIFICATION_FILE,
    INSIGHTS_SUMMARY_FILE,
    POWERBI_DATA_DIR,
    RAW_DATA_FILE,
    SEGMENT_ACTIONS,
    SEGMENT_DESCRIPTIONS,
    SEGMENT_ORDER,
    VALIDATION_REPORT_FILE,
)
from src.customer_segmentation import (
    build_segment_summary,
    save_customer_segments,
    segment_customers,
)
from src.data_cleaning import run_cleaning_pipeline
from src.rfm_calculation import calculate_rfm, save_customer_rfm
from src.rfm_scoring import score_rfm


def export_powerbi_star_schema(
    cleaned_df: pd.DataFrame,
    segmented_df: pd.DataFrame,
    output_dir: Path = POWERBI_DATA_DIR,
) -> dict[str, Path]:
    """Export star-schema CSV files ready for Power BI Desktop import."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. DimSegment
    segment_key_map = {name: idx + 1 for idx, name in enumerate(SEGMENT_ORDER)}
    dim_segment = pd.DataFrame(
        [
            {
                "SegmentKey": segment_key_map[name],
                "SegmentName": name,
                "DisplayOrder": segment_key_map[name],
                "Description": SEGMENT_DESCRIPTIONS[name],
                "RecommendedAction": SEGMENT_ACTIONS[name],
            }
            for name in SEGMENT_ORDER
        ]
    )
    dim_segment.to_csv(DIM_SEGMENT_FILE, index=False)

    # 2. DimCustomer
    dim_customer = segmented_df.copy()
    dim_customer["SegmentKey"] = dim_customer["Segment"].map(segment_key_map)
    dim_customer_cols = [
        "CustomerID",
        "Country",
        "SegmentKey",
        "Segment",
        "FirstPurchaseDate",
        "LastPurchaseDate",
        "EffectiveLastDate",
        "Recency",
        "Frequency",
        "Monetary",
        "GrossSales",
        "RefundAmount",
        "R_Score",
        "F_Score",
        "M_Score",
        "RFM_Score",
        "Total_RFM_Score",
    ]
    dim_customer = dim_customer[dim_customer_cols]
    dim_customer.to_csv(DIM_CUSTOMER_FILE, index=False)

    # 3. DimDate
    dates = pd.to_datetime(cleaned_df["InvoiceDate"]).dt.normalize()
    unique_dates = pd.date_range(dates.min(), dates.max(), freq="D")
    dim_date = pd.DataFrame(
        {
            "DateKey": unique_dates.strftime("%Y%m%d").astype(int),
            "FullDate": unique_dates.strftime("%Y-%m-%d"),
            "Year": unique_dates.year,
            "Quarter": "Q" + unique_dates.quarter.astype(str),
            "MonthNumber": unique_dates.month,
            "MonthName": unique_dates.strftime("%B"),
            "YearMonth": unique_dates.strftime("%Y-%m"),
            "DayOfMonth": unique_dates.day,
            "DayOfWeek": unique_dates.day_of_week + 1,
            "DayName": unique_dates.strftime("%A"),
            "IsWeekend": unique_dates.day_of_week >= 5,
        }
    )
    dim_date.to_csv(DIM_DATE_FILE, index=False)

    # 4. FactTransactions
    cust_seg_map = dim_customer.set_index("CustomerID")["SegmentKey"]
    fact = cleaned_df.copy()
    fact_dates = pd.to_datetime(fact["InvoiceDate"])
    fact["DateKey"] = fact_dates.dt.strftime("%Y%m%d").astype(int)
    fact["SegmentKey"] = fact["CustomerID"].astype(str).map(cust_seg_map)
    fact["TransactionID"] = range(1, len(fact) + 1)
    fact_cols = [
        "TransactionID",
        "DateKey",
        "CustomerID",
        "SegmentKey",
        "InvoiceNo",
        "StockCode",
        "Description",
        "InvoiceDate",
        "Quantity",
        "UnitPrice",
        "LineTotal",
        "TransactionType",
        "IsCancelled",
        "Country",
    ]
    fact = fact[fact_cols]
    fact.to_csv(FACT_TRANSACTIONS_FILE, index=False)

    return {
        "FactTransactions": FACT_TRANSACTIONS_FILE,
        "DimCustomer": DIM_CUSTOMER_FILE,
        "DimDate": DIM_DATE_FILE,
        "DimSegment": DIM_SEGMENT_FILE,
    }


def generate_dashboard_charts(
    segmented_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    assets_dir: Path = DASHBOARD_ASSETS_DIR,
) -> list[Path]:
    """Save clean publication-grade Matplotlib/Seaborn charts for documentation."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="viridis")
    saved_paths: list[Path] = []

    # 1. Customer Count & Revenue by Segment
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.barplot(
        data=summary_df,
        x="Segment",
        y="CustomerCount",
        hue="Segment",
        legend=False,
        ax=axes[0],
        palette="Blues_d",
    )
    axes[0].set_title("Customer Count by Segment", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Customers")
    axes[0].tick_params(axis="x", rotation=20)

    sns.barplot(
        data=summary_df,
        x="Segment",
        y="TotalRevenue",
        hue="Segment",
        legend=False,
        ax=axes[1],
        palette="Greens_d",
    )
    axes[1].set_title("Net Revenue by Segment", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("Net Revenue")
    axes[1].tick_params(axis="x", rotation=20)

    plt.tight_layout()
    chart1 = assets_dir / "segment_overview.png"
    fig.savefig(chart1, dpi=150)
    plt.close(fig)
    saved_paths.append(chart1)

    # 2. Recency vs Monetary Scatter + Total RFM Score Distribution
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.scatterplot(
        data=segmented_df,
        x="Recency",
        y="Monetary",
        hue="Segment",
        hue_order=SEGMENT_ORDER,
        alpha=0.65,
        s=40,
        ax=axes[0],
    )
    axes[0].set_title("Recency vs. Monetary by Segment", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Recency (Days)")
    axes[0].set_ylabel("Monetary (Net Spend)")

    sns.histplot(
        data=segmented_df,
        x="Total_RFM_Score",
        bins=range(3, 17),
        kde=False,
        color="#2E86AB",
        ax=axes[1],
    )
    axes[1].set_title("Total RFM Score Distribution", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Total RFM Score (R + F + M)")
    axes[1].set_ylabel("Customer Count")

    plt.tight_layout()
    chart2 = assets_dir / "rfm_distributions.png"
    fig.savefig(chart2, dpi=150)
    plt.close(fig)
    saved_paths.append(chart2)

    return saved_paths


def generate_20_customer_hand_verification(
    cleaned_df: pd.DataFrame,
    segmented_df: pd.DataFrame,
    output_path: Path = HAND_VERIFICATION_FILE,
) -> pd.DataFrame:
    """Select 20 diverse customers (across segments & edge cases), independently
    recompute their RFM metrics from raw cleaned transactions, and verify exact match.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    selected_ids: list[str] = []

    # Pick up to 3 from each segment first
    for seg in SEGMENT_ORDER:
        seg_ids = (
            segmented_df.loc[segmented_df["Segment"] == seg, "CustomerID"]
            .head(3)
            .tolist()
        )
        selected_ids.extend(seg_ids)

    # Ensure edge cases (refund-only, partial refund, single-order) are included
    refund_only = segmented_df.loc[
        segmented_df["Frequency"] == 0, "CustomerID"
    ].head(2)
    partial_refund = segmented_df.loc[
        (segmented_df["Frequency"] > 0) & (segmented_df["RefundAmount"] > 0),
        "CustomerID",
    ].head(2)
    single_order = segmented_df.loc[
        segmented_df["Frequency"] == 1, "CustomerID"
    ].head(2)

    for series in [refund_only, partial_refund, single_order]:
        for cid in series.tolist():
            if cid not in selected_ids:
                selected_ids.append(cid)

    # Top up to exactly 20 if needed
    for cid in segmented_df["CustomerID"].tolist():
        if len(selected_ids) >= 20:
            break
        if cid not in selected_ids:
            selected_ids.append(cid)
    selected_ids = selected_ids[:20]

    work = cleaned_df.copy()
    work["InvoiceDate"] = pd.to_datetime(work["InvoiceDate"])
    work["InvoiceDateOnly"] = work["InvoiceDate"].dt.normalize()

    rows: list[dict[str, Any]] = []
    for cid in selected_ids:
        prog_row = segmented_df.loc[segmented_df["CustomerID"] == cid].iloc[0]
        cust_tx = work[work["CustomerID"] == cid]
        sales_tx = cust_tx[cust_tx["TransactionType"] == "Sale"]
        refund_tx = cust_tx[cust_tx["TransactionType"] == "Refund"]

        ref_dt = pd.Timestamp(prog_row["ReferenceDate"])
        last_purchase = (
            sales_tx["InvoiceDateOnly"].max()
            if not sales_tx.empty
            else cust_tx["InvoiceDateOnly"].max()
        )
        manual_recency = int((ref_dt - last_purchase).days)
        manual_freq = int(sales_tx["InvoiceNo"].nunique())
        manual_monetary = round(float(cust_tx["LineTotal"].sum()), 2)

        tx_summary = (
            f"{len(sales_tx)} sale lines ({manual_freq} inv), "
            f"{len(refund_tx)} refund lines"
        )
        matches = (
            manual_recency == int(prog_row["Recency"])
            and manual_freq == int(prog_row["Frequency"])
            and abs(manual_monetary - float(prog_row["Monetary"])) < 0.01
        )
        rows.append(
            {
                "CustomerID": cid,
                "SourceTransactionsSummary": tx_summary,
                "ReferenceDate": prog_row["ReferenceDate"],
                "LastPurchaseDate": str(last_purchase.date()),
                "Manual_Recency": manual_recency,
                "Program_Recency": int(prog_row["Recency"]),
                "Manual_Frequency": manual_freq,
                "Program_Frequency": int(prog_row["Frequency"]),
                "Manual_Monetary": manual_monetary,
                "Program_Monetary": float(prog_row["Monetary"]),
                "R_Score": int(prog_row["R_Score"]),
                "F_Score": int(prog_row["F_Score"]),
                "M_Score": int(prog_row["M_Score"]),
                "RFM_Score": prog_row["RFM_Score"],
                "FinalSegment": prog_row["Segment"],
                "ExactMatch": matches,
            }
        )

    verif_df = pd.DataFrame(rows)
    verif_df.to_csv(output_path, index=False)
    return verif_df


def save_insights_summary(
    cleaned_df: pd.DataFrame,
    segmented_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    output_path: Path = INSIGHTS_SUMMARY_FILE,
) -> Path:
    """Write executive business insights computed directly from segmented data."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_customers = len(segmented_df)
    total_revenue = float(segmented_df["Monetary"].sum())
    total_orders = int(segmented_df["Frequency"].sum())
    aov = total_revenue / total_orders if total_orders > 0 else 0.0
    avg_recency = float(segmented_df["Recency"].mean())
    repeat_customers = int((segmented_df["Frequency"] >= 2).sum())
    repeat_rate = repeat_customers / total_customers * 100.0

    # Top 20% Pareto check
    sorted_rev = segmented_df.sort_values("Monetary", ascending=False)
    top_20_count = max(1, int(round(total_customers * 0.2)))
    top_20_rev = float(sorted_rev.head(top_20_count)["Monetary"].sum())
    top_20_share = (top_20_rev / total_revenue * 100.0) if total_revenue != 0 else 0.0

    # Country breakdown (top 5)
    country_rev = (
        segmented_df.groupby("Country", as_index=False)
        .agg(Customers=("CustomerID", "count"), NetRevenue=("Monetary", "sum"))
        .sort_values("NetRevenue", ascending=False)
        .head(5)
    )
    country_table = "\n".join(
        f"| {row['Country']} | {int(row['Customers']):,} | {row['NetRevenue']:,.2f} |"
        for _, row in country_rev.iterrows()
    )

    seg_table = "\n".join(
        f"| {row['Segment']} | {int(row['CustomerCount']):,} | {row['CustomerSharePct']:.2f}% | "
        f"{row['TotalRevenue']:,.2f} | {row['RevenueSharePct']:.2f}% | {row['AvgRecency']:.1f} | "
        f"{row['AvgFrequency']:.2f} | {row['AvgMonetary']:,.2f} |"
        for _, row in summary_df.iterrows()
    )

    champ_row = summary_df.loc[summary_df["Segment"] == "Champions"]
    at_risk_row = summary_df.loc[summary_df["Segment"] == "At Risk"]
    lost_row = summary_df.loc[summary_df["Segment"] == "Lost Customers"]

    champ_share = float(champ_row["RevenueSharePct"].iloc[0]) if not champ_row.empty else 0.0
    champ_cust_share = float(champ_row["CustomerSharePct"].iloc[0]) if not champ_row.empty else 0.0
    at_risk_cnt = int(at_risk_row["CustomerCount"].iloc[0]) if not at_risk_row.empty else 0
    at_risk_rev = float(at_risk_row["TotalRevenue"].iloc[0]) if not at_risk_row.empty else 0.0
    lost_cnt = int(lost_row["CustomerCount"].iloc[0]) if not lost_row.empty else 0

    content = f"""# Customer Segmentation & Business Insights Summary

## 1. Executive KPI Snapshot

| KPI | Value |
| --- | ---: |
| Total Eligible Customers | {total_customers:,} |
| Total Valid Orders | {total_orders:,} |
| Total Net Revenue | {total_revenue:,.2f} |
| Average Order Value (AOV) | {aov:,.2f} |
| Average Recency (Days) | {avg_recency:.1f} |
| Repeat Customer Rate (>= 2 Orders) | {repeat_rate:.2f}% |
| Top 20% Customer Revenue Concentration | {top_20_share:.2f}% |

## 2. Segment Performance Breakdown

| Segment | Customers | Customer % | Net Revenue | Revenue % | Avg Recency | Avg Frequency | Avg Monetary |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{seg_table}

## 3. Key Analytical Findings

1. **Revenue Concentration (Pareto Effect)**: The top 20% of customers ({top_20_count:,} buyers) generate **{top_20_share:.2f}%** of total net revenue. Specifically, **Champions** represent **{champ_cust_share:.2f}%** of the customer base while contributing **{champ_share:.2f}%** of net revenue.
2. **Retention Opportunity in At-Risk Cohort**: **{at_risk_cnt:,}** customers are classified as **At Risk**, representing **{at_risk_rev:,.2f}** in historical net revenue. Targeted win-back campaigns (time-bound offers, replenishment reminders) protect high-value repeat buyers from churning.
3. **Churned / Non-Positive Value Cohort**: **{lost_cnt:,}** customers fall under **Lost Customers** (lowest recency quintile, refund-only accounts, or zero/negative net spend). Marketing spend on this segment should be minimized in favor of low-cost automated re-engagement.
4. **Top Geographic Markets**:

| Country | Customers | Net Revenue |
| --- | ---: | ---: |
{country_table}

## 4. Recommended Actions by Segment

- **Champions**: VIP loyalty rewards, early product access, referral programs.
- **Loyal Customers**: Cross-sell complementary SKUs and tiered volume incentives.
- **Potential Loyalists**: Post-purchase onboarding sequence and second-order discount nudges.
- **At Risk**: Personalized win-back emails and limited-time reactivation vouchers.
- **Lost Customers**: Automated feedback survey or exclusion from high-CPA paid retargeting.
"""
    output_path.write_text(content, encoding="utf-8")
    return output_path


def save_validation_report(
    segmented_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    verif_df: pd.DataFrame,
    output_path: Path = VALIDATION_REPORT_FILE,
) -> Path:
    """Write acceptance-criteria verification report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_customers = len(segmented_df)
    sum_segment_customers = int(summary_df["CustomerCount"].sum())
    total_monetary = round(float(segmented_df["Monetary"].sum()), 2)
    sum_segment_revenue = round(float(summary_df["TotalRevenue"].sum()), 2)
    null_segments = int(segmented_df["Segment"].isna().sum())
    distinct_segments = int(segmented_df["Segment"].nunique())
    all_20_match = bool(verif_df["ExactMatch"].all())

    checks = [
        ("Every eligible customer has exactly one segment", total_customers == sum_segment_customers),
        ("At least 4 distinct segments populated", distinct_segments >= 4),
        ("Zero NULL or missing segment labels", null_segments == 0),
        ("Segment customer counts reconcile to total customers", sum_segment_customers == total_customers),
        ("Segment revenue reconciles to customer monetary total", abs(sum_segment_revenue - total_monetary) < 0.05),
        ("20-customer manual verification 100% matched", all_20_match and len(verif_df) == 20),
    ]

    check_rows = "\n".join(
        f"| {label} | {'PASS' if passed else 'FAIL'} |" for label, passed in checks
    )

    verif_preview = "\n".join(
        f"| {r['CustomerID']} | {r['SourceTransactionsSummary']} | {r['LastPurchaseDate']} | "
        f"{r['Program_Recency']} | {r['Program_Frequency']} | {r['Program_Monetary']:.2f} | "
        f"{r['RFM_Score']} | {r['FinalSegment']} | {'PASS' if r['ExactMatch'] else 'FAIL'} |"
        for _, r in verif_df.iterrows()
    )

    content = f"""# Validation & Reconciliation Report

## 1. Mandatory Acceptance Criteria Checks

| Acceptance Check | Status |
| --- | --- |
{check_rows}

### Reconciliation Totals
- **Total Eligible Customers**: {total_customers:,} (Sum of Segment Counts: {sum_segment_customers:,})
- **Total Customer Net Monetary**: {total_monetary:,.2f} (Sum of Segment Revenue: {sum_segment_revenue:,.2f})
- **Distinct Segments Populated**: {distinct_segments} / {len(SEGMENT_ORDER)}

## 2. 20-Customer Hand-Verification Sample

Source reference file: [`hand_verification_20_customers.csv`](hand_verification_20_customers.csv)

| CustomerID | Source Transactions | Last Purchase Date | Recency | Frequency | Monetary | RFM Score | Segment | Match |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
{verif_preview}
"""
    output_path.write_text(content, encoding="utf-8")
    return output_path


def run_pipeline() -> dict[str, Any]:
    """Execute the full end-to-end RFM pipeline."""
    print("[1/6] Cleaning raw retail dataset...")
    cleaned_df, quality_metrics = run_cleaning_pipeline(
        RAW_DATA_FILE, CLEANED_TRANSACTIONS_FILE, DATA_QUALITY_REPORT_FILE
    )
    print(
        f"      Cleaned {len(cleaned_df):,} rows across "
        f"{quality_metrics['distinct_customers']:,} customers."
    )

    print("[2/6] Calculating customer-level RFM metrics...")
    rfm_df = calculate_rfm(cleaned_df)
    save_customer_rfm(rfm_df, CUSTOMER_RFM_FILE)

    print("[3/6] Computing quantile-based R, F, M scores...")
    scored_df = score_rfm(rfm_df)

    print("[4/6] Assigning customer segments...")
    segmented_df = segment_customers(scored_df)
    save_customer_segments(segmented_df, CUSTOMER_SEGMENTS_FILE)
    summary_df = build_segment_summary(segmented_df)

    print("[5/6] Exporting Power BI star-schema datasets & charts...")
    pbi_paths = export_powerbi_star_schema(cleaned_df, segmented_df, POWERBI_DATA_DIR)
    chart_paths = generate_dashboard_charts(segmented_df, summary_df, DASHBOARD_ASSETS_DIR)

    print("[6/6] Generating insights, 20-customer verification, and validation reports...")
    verif_df = generate_20_customer_hand_verification(
        cleaned_df, segmented_df, HAND_VERIFICATION_FILE
    )
    save_insights_summary(cleaned_df, segmented_df, summary_df, INSIGHTS_SUMMARY_FILE)
    save_validation_report(segmented_df, summary_df, verif_df, VALIDATION_REPORT_FILE)

    print("Pipeline complete! Segment summary:")
    print(summary_df[["Segment", "CustomerCount", "CustomerSharePct", "TotalRevenue", "RevenueSharePct"]].to_string(index=False))

    return {
        "cleaned_df": cleaned_df,
        "rfm_df": rfm_df,
        "segmented_df": segmented_df,
        "summary_df": summary_df,
        "quality_metrics": quality_metrics,
        "pbi_paths": pbi_paths,
        "chart_paths": chart_paths,
        "verif_df": verif_df,
    }


if __name__ == "__main__":
    run_pipeline()
