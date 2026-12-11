"""Interactive Streamlit Dashboard for Customer Segmentation | RFM Analytics.

Launch from repository root:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Ensure repository root is importable regardless of launch directory
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import (
    CLEANED_TRANSACTIONS_FILE,
    CUSTOMER_SEGMENTS_FILE,
    SEGMENT_ACTIONS,
    SEGMENT_ORDER,
)

SEGMENT_COLORS: dict[str, str] = {
    "Champions": "#1B9E77",
    "Loyal Customers": "#2B6CB0",
    "Potential Loyalists": "#D97706",
    "At Risk": "#DC2626",
    "Lost Customers": "#64748B",
}

st.set_page_config(
    page_title="CUSTOMER SEGMENTATION | RFM ANALYTICS",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle business-analytics styling
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
    }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 12px 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading processed RFM datasets...")
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load processed customer_segments.csv and cleaned_transactions.csv."""
    if not CUSTOMER_SEGMENTS_FILE.exists() or not CLEANED_TRANSACTIONS_FILE.exists():
        raise FileNotFoundError(
            "Processed CSV files not found. Run `python -m src.main` first."
        )

    seg_df = pd.read_csv(CUSTOMER_SEGMENTS_FILE, dtype={"CustomerID": str})
    tx_df = pd.read_csv(
        CLEANED_TRANSACTIONS_FILE,
        dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": str},
        low_memory=False,
    )
    tx_df["InvoiceDate"] = pd.to_datetime(tx_df["InvoiceDate"])
    tx_df["InvoiceDateOnly"] = tx_df["InvoiceDate"].dt.date
    seg_df["EffectiveLastDate_dt"] = pd.to_datetime(seg_df["EffectiveLastDate"]).dt.date
    return seg_df, tx_df


def main() -> None:
    st.title("CUSTOMER SEGMENTATION | RFM ANALYTICS")
    st.caption(
        "Interactive Retail & E-Commerce Customer Value Analytics powered by Python, "
        "Quantile RFM Scoring, and Star-Schema Exports."
    )

    try:
        seg_df, tx_df = load_dashboard_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.info("Run `python -m src.main` in your terminal, then refresh this page.")
        st.stop()

    # ------------------------------------------------------------------
    # Sidebar Interactive Filters
    # ------------------------------------------------------------------
    st.sidebar.header("Interactive Filters")

    available_segments = [s for s in SEGMENT_ORDER if s in seg_df["Segment"].unique()]
    selected_segments = st.sidebar.multiselect(
        "Customer Segment",
        options=available_segments,
        default=available_segments,
    )

    countries = sorted(seg_df["Country"].dropna().unique().tolist())
    selected_countries = st.sidebar.multiselect(
        "Country (leave empty for All)",
        options=countries,
        default=[],
    )

    min_dt = tx_df["InvoiceDateOnly"].min()
    max_dt = tx_df["InvoiceDateOnly"].max()
    date_range = st.sidebar.date_input(
        "Transaction Date Range",
        value=(min_dt, max_dt),
        min_value=min_dt,
        max_value=max_dt,
    )

    mon_min = float(seg_df["Monetary"].min())
    mon_max = float(seg_df["Monetary"].max())
    monetary_range = st.sidebar.slider(
        "Monetary Range (Net Spend)",
        min_value=mon_min,
        max_value=mon_max,
        value=(mon_min, mon_max),
    )

    freq_min = int(seg_df["Frequency"].min())
    freq_max = int(seg_df["Frequency"].max())
    if freq_min < freq_max:
        frequency_range = st.sidebar.slider(
            "Frequency Range (Valid Orders)",
            min_value=freq_min,
            max_value=freq_max,
            value=(freq_min, freq_max),
        )
    else:
        frequency_range = (freq_min, freq_max)

    # Apply filters
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_d, end_d = date_range
    else:
        start_d, end_d = min_dt, max_dt

    filtered_tx = tx_df[
        (tx_df["InvoiceDateOnly"] >= start_d) & (tx_df["InvoiceDateOnly"] <= end_d)
    ]
    active_cust_in_dates = set(filtered_tx["CustomerID"].unique())

    mask = (
        seg_df["Segment"].isin(selected_segments)
        & (seg_df["Monetary"] >= monetary_range[0])
        & (seg_df["Monetary"] <= monetary_range[1])
        & (seg_df["Frequency"] >= frequency_range[0])
        & (seg_df["Frequency"] <= frequency_range[1])
        & (seg_df["CustomerID"].isin(active_cust_in_dates))
    )
    if selected_countries:
        mask = mask & seg_df["Country"].isin(selected_countries)

    filtered_seg = seg_df.loc[mask].copy()
    filtered_tx = filtered_tx[
        filtered_tx["CustomerID"].isin(set(filtered_seg["CustomerID"]))
    ].copy()

    if filtered_seg.empty:
        st.warning("No customers match the selected filters. Adjust sidebar filters.")
        st.stop()

    # ------------------------------------------------------------------
    # Top KPI Strip (6 Metrics)
    # ------------------------------------------------------------------
    total_customers = int(len(filtered_seg))
    total_orders = int(
        filtered_tx.loc[filtered_tx["TransactionType"] == "Sale", "InvoiceNo"].nunique()
    )
    total_revenue = float(filtered_tx["LineTotal"].sum())
    aov = total_revenue / total_orders if total_orders > 0 else 0.0
    avg_recency = float(filtered_seg["Recency"].mean())
    repeat_rate = float((filtered_seg["Frequency"] >= 2).mean() * 100.0)

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Customers", f"{total_customers:,}")
    k2.metric("Total Orders", f"{total_orders:,}")
    k3.metric("Total Revenue", f"{total_revenue:,.2f}")
    k4.metric("Average Order Value", f"{aov:,.2f}")
    k5.metric("Average Recency", f"{avg_recency:.1f} days")
    k6.metric("Repeat Customer Rate", f"{repeat_rate:.1f}%")

    st.divider()

    # ------------------------------------------------------------------
    # Segment Aggregation Table for Charts
    # ------------------------------------------------------------------
    seg_summary = (
        filtered_seg.groupby("Segment", as_index=False)
        .agg(
            CustomerCount=("CustomerID", "count"),
            TotalRevenue=("Monetary", "sum"),
        )
    )
    order_map = {name: idx for idx, name in enumerate(SEGMENT_ORDER)}
    seg_summary["_sort"] = seg_summary["Segment"].map(order_map)
    seg_summary = seg_summary.sort_values("_sort").drop(columns=["_sort"])
    rev_sum = seg_summary["TotalRevenue"].sum()
    seg_summary["ContributionPct"] = (
        (seg_summary["TotalRevenue"] / rev_sum * 100.0).round(2)
        if rev_sum != 0
        else 0.0
    )

    # Row 1 Charts: Customer Count by Segment | Revenue by Segment | Segment Contribution %
    c1, c2, c3 = st.columns([1, 1, 1])

    with c1:
        fig_count = px.bar(
            seg_summary,
            x="Segment",
            y="CustomerCount",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            text="CustomerCount",
            title="1. Customer Count by Segment",
        )
        fig_count.update_layout(showlegend=False, xaxis_title="", yaxis_title="Customers")
        st.plotly_chart(fig_count, width="stretch")

    with c2:
        fig_rev = px.bar(
            seg_summary,
            x="Segment",
            y="TotalRevenue",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            title="2. Revenue by Segment",
        )
        fig_rev.update_layout(showlegend=False, xaxis_title="", yaxis_title="Net Revenue")
        st.plotly_chart(fig_rev, width="stretch")

    with c3:
        pie_df = seg_summary[seg_summary["TotalRevenue"] > 0]
        if pie_df.empty:
            pie_df = seg_summary.copy()
            pie_df["ChartVal"] = pie_df["CustomerCount"]
            val_col = "ChartVal"
        else:
            val_col = "TotalRevenue"
        fig_pie = px.pie(
            pie_df,
            names="Segment",
            values=val_col,
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            hole=0.45,
            title="7. Segment Contribution %",
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_pie, width="stretch")

    # Row 2 Charts: Recency vs Monetary Scatter | RFM Score Distribution
    c4, c5 = st.columns([1.3, 1])

    with c4:
        scatter_sample = (
            filtered_seg.sample(n=min(len(filtered_seg), 2500), random_state=42)
            if len(filtered_seg) > 2500
            else filtered_seg
        )
        fig_scatter = px.scatter(
            scatter_sample,
            x="Recency",
            y="Monetary",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            size=scatter_sample["Frequency"].clip(lower=1, upper=30),
            hover_data=["CustomerID", "Frequency", "RFM_Score", "Country"],
            title="4. Recency vs. Monetary Scatter Plot",
            opacity=0.72,
        )
        fig_scatter.update_layout(
            xaxis_title="Recency (Days Since Last Purchase)",
            yaxis_title="Monetary (Net Revenue)",
        )
        st.plotly_chart(fig_scatter, width="stretch")

    with c5:
        rfm_dist = (
            filtered_seg.groupby("Total_RFM_Score", as_index=False)
            .agg(Customers=("CustomerID", "count"))
            .sort_values("Total_RFM_Score")
        )
        fig_rfm = px.bar(
            rfm_dist,
            x="Total_RFM_Score",
            y="Customers",
            title="3. RFM Score Distribution (Total RFM Score 3–15)",
            color_discrete_sequence=["#2B6CB0"],
        )
        fig_rfm.update_layout(xaxis_title="Total RFM Score", yaxis_title="Customers")
        st.plotly_chart(fig_rfm, width="stretch")

    # Row 3 Charts: Frequency Distribution | Top 10 Customers by Revenue
    c6, c7 = st.columns(2)

    with c6:
        freq_capped = filtered_seg.copy()
        freq_capped["FrequencyBucket"] = freq_capped["Frequency"].clip(upper=20)
        freq_dist = (
            freq_capped.groupby("FrequencyBucket", as_index=False)
            .agg(Customers=("CustomerID", "count"))
            .sort_values("FrequencyBucket")
        )
        freq_dist["Label"] = freq_dist["FrequencyBucket"].apply(
            lambda x: "20+" if x == 20 else str(x)
        )
        fig_freq = px.bar(
            freq_dist,
            x="Label",
            y="Customers",
            title="5. Frequency Distribution (Orders per Customer, 20+ Capped)",
            color_discrete_sequence=["#0F766E"],
        )
        fig_freq.update_layout(xaxis_title="Valid Order Count", yaxis_title="Customers")
        st.plotly_chart(fig_freq, width="stretch")

    with c7:
        top10 = (
            filtered_seg.sort_values("Monetary", ascending=False)
            .head(10)
            .sort_values("Monetary", ascending=True)
        )
        fig_top10 = px.bar(
            top10,
            x="Monetary",
            y="CustomerID",
            orientation="h",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            hover_data=["Frequency", "Recency", "RFM_Score"],
            title="6. Top 10 Customers by Revenue",
        )
        fig_top10.update_layout(xaxis_title="Net Revenue", yaxis_title="Customer ID")
        st.plotly_chart(fig_top10, width="stretch")

    st.divider()

    # ------------------------------------------------------------------
    # Customer-Level Detail Table + CSV Download
    # ------------------------------------------------------------------
    st.subheader("Customer-Level RFM & Segment Table")

    display_cols = [
        "CustomerID",
        "Country",
        "Recency",
        "Frequency",
        "Monetary",
        "R_Score",
        "F_Score",
        "M_Score",
        "Total_RFM_Score",
        "Segment",
    ]
    detail_df = filtered_seg[display_cols].rename(
        columns={
            "CustomerID": "Customer ID",
            "R_Score": "R Score",
            "F_Score": "F Score",
            "M_Score": "M Score",
            "Total_RFM_Score": "Total RFM Score",
        }
    )

    st.dataframe(
        detail_df.sort_values("Monetary", ascending=False),
        width="stretch",
        height=360,
    )

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="Download Filtered Customer Segments (CSV)",
            data=detail_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_customer_segments.csv",
            mime="text/csv",
        )
    with dl2:
        st.download_button(
            label="Download Filtered Transactions (CSV)",
            data=filtered_tx.to_csv(index=False).encode("utf-8"),
            file_name="filtered_transactions.csv",
            mime="text/csv",
        )

    st.divider()

    # ------------------------------------------------------------------
    # Individual Customer Drill-Down
    # ------------------------------------------------------------------
    st.subheader("Customer Transaction History Drill-Down")
    customer_options = (
        filtered_seg.sort_values("Monetary", ascending=False)["CustomerID"].tolist()
    )
    selected_customer = st.selectbox(
        "Select a Customer ID to inspect profile and full transaction history:",
        options=customer_options,
        index=0,
    )

    cust_profile = filtered_seg[filtered_seg["CustomerID"] == selected_customer].iloc[0]
    cust_history = filtered_tx[filtered_tx["CustomerID"] == selected_customer].sort_values(
        "InvoiceDate", ascending=False
    )

    p1, p2, p3, p4, p5 = st.columns(5)
    p1.metric("Segment", cust_profile["Segment"])
    p2.metric("RFM Score", f"{cust_profile['RFM_Score']} ({int(cust_profile['Total_RFM_Score'])})")
    p3.metric("Recency", f"{int(cust_profile['Recency'])} days")
    p4.metric("Frequency", f"{int(cust_profile['Frequency'])} orders")
    p5.metric("Net Monetary", f"{float(cust_profile['Monetary']):,.2f}")

    st.info(
        f"**Recommended Action ({cust_profile['Segment']})**: "
        f"{SEGMENT_ACTIONS.get(cust_profile['Segment'], '')}"
    )

    st.dataframe(
        cust_history[
            [
                "InvoiceNo",
                "InvoiceDate",
                "StockCode",
                "Description",
                "TransactionType",
                "Quantity",
                "UnitPrice",
                "LineTotal",
                "Country",
            ]
        ],
        width="stretch",
        height=280,
    )

    st.download_button(
        label=f"Download Transaction History for Customer {selected_customer} (CSV)",
        data=cust_history.to_csv(index=False).encode("utf-8"),
        file_name=f"customer_{selected_customer}_transactions.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()
