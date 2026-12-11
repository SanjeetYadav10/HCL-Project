"""Central configuration for the RFM Customer Segmentation project.

All file paths are resolved relative to the repository root so the pipeline,
dashboard, and tests run cleanly from any working directory without hardcoded
local paths.
"""

from pathlib import Path

# Project root directory
BASE_DIR: Path = Path(__file__).resolve().parent

# Data directories
DATA_DIR: Path = BASE_DIR / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
POWERBI_DATA_DIR: Path = DATA_DIR / "powerbi"

# Input & processed dataset paths
RAW_DATA_FILE: Path = RAW_DATA_DIR / "online_retail.csv"
CLEANED_TRANSACTIONS_FILE: Path = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
CUSTOMER_RFM_FILE: Path = PROCESSED_DATA_DIR / "customer_rfm.csv"
CUSTOMER_SEGMENTS_FILE: Path = PROCESSED_DATA_DIR / "customer_segments.csv"

# Power BI star-schema CSV outputs
FACT_TRANSACTIONS_FILE: Path = POWERBI_DATA_DIR / "FactTransactions.csv"
DIM_CUSTOMER_FILE: Path = POWERBI_DATA_DIR / "DimCustomer.csv"
DIM_DATE_FILE: Path = POWERBI_DATA_DIR / "DimDate.csv"
DIM_SEGMENT_FILE: Path = POWERBI_DATA_DIR / "DimSegment.csv"

# Reports & dashboard asset directories
REPORTS_DIR: Path = BASE_DIR / "reports"
DATA_QUALITY_REPORT_FILE: Path = REPORTS_DIR / "data_quality_report.md"
INSIGHTS_SUMMARY_FILE: Path = REPORTS_DIR / "insights_summary.md"
VALIDATION_REPORT_FILE: Path = REPORTS_DIR / "validation_report.md"
HAND_VERIFICATION_FILE: Path = REPORTS_DIR / "hand_verification_20_customers.csv"

DASHBOARD_ASSETS_DIR: Path = BASE_DIR / "dashboard" / "assets"

# UCI Online Retail dataset URL (Dataset ID 352)
UCI_ONLINE_RETAIL_ZIP_URL: str = (
    "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
)

# RFM Scoring & Segmentation parameters
RFM_QUANTILES: int = 5
SEGMENT_ORDER: list[str] = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Lost Customers",
]

SEGMENT_DESCRIPTIONS: dict[str, str] = {
    "Champions": "Bought recently, buy often, and spend the most.",
    "Loyal Customers": "Regular buyers with strong recency and frequency.",
    "Potential Loyalists": "Recent buyers with promising spend or growth potential.",
    "At Risk": "Previously active customers who have not purchased recently.",
    "Lost Customers": "Lowest recency, or zero valid purchases / non-positive net spend.",
}

SEGMENT_ACTIONS: dict[str, str] = {
    "Champions": "Reward with VIP tiers, early product access, and referral incentives.",
    "Loyal Customers": "Upsell higher-margin items and offer loyalty points bonuses.",
    "Potential Loyalists": "Send onboarding sequences, cross-sell bundles, and second-order offers.",
    "At Risk": "Trigger personalized win-back campaigns and time-limited reactivation discounts.",
    "Lost Customers": "Run low-cost re-engagement surveys or suppress from high-cost ad spend.",
}
