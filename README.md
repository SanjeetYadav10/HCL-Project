# Customer Segmentation Using RFM (Recency, Frequency, Monetary) Analysis

An end-to-end **Retail & E-Commerce Data Analytics** project that transforms raw online retail transactions into actionable customer segments using **Python**, **Oracle SQL**, **Streamlit**, and **Power BI (Star Schema + DAX)**.

---

## 1. Problem Statement

Online retailers accumulate hundreds of thousands of transaction records, yet treat all buyers identically in marketing campaigns—leading to wasted ad spend on churned shoppers and missed retention opportunities for high-value repeat customers.

**Objective:** Segment every identified customer into one of five actionable cohorts using **RFM (Recency, Frequency, Monetary)** analysis while accurately handling real-world data edge cases (missing customer IDs, duplicate rows, cancelled invoices, partial/full refunds, zero/negative net spend, single-order buyers, and tied RFM scores):

1. **Champions** — Recent, frequent, high-spending customers (`R >= 4, F >= 4, M >= 4`).
2. **Loyal Customers** — Consistent repeat buyers (`R >= 3, F >= 3`).
3. **Potential Loyalists** — Recent buyers with growth upside (`(R >= 4, F <= 2)` or `(R = 3, F <= 2, M >= 3)`).
4. **At Risk** — Previously active shoppers slipping away (`R = 2` or `(R = 3, F <= 2, M <= 2)`).
5. **Lost Customers** — Lowest recency (`R = 1`), zero valid purchases (`Frequency = 0`), or non-positive net spend (`Monetary <= 0`).

---

## 2. Key Features

- **Automated Ingestion & Cleaning**: Downloads the UCI Online Retail dataset (with deterministic synthetic fallback), removes duplicates, validates dates/prices, separates valid `Sale` vs `Refund` rows, and produces [`reports/data_quality_report.md`](reports/data_quality_report.md).
- **Consistent Python & Oracle SQL Logic**: Exact `NTILE(5) OVER (ORDER BY ..., customer_id ASC)` quantile scoring and identical `CASE` segmentation rules across Python and Oracle SQL.
- **Interactive Streamlit Dashboard**: 6 KPI cards, 7 interactive Plotly visualizations, multi-filter sidebar, customer-level table, CSV export buttons, and transaction-level drill-down (`dashboard/app.py`).
- **Power BI Star Schema & DAX**: Import-ready `FactTransactions`, `DimCustomer`, `DimDate`, and `DimSegment` CSVs in `data/powerbi/` plus documented DAX measures in [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax).
- **Rigorous Verification**: Automated `pytest` suite (including SQL parity tests) and a 20-customer manual reconciliation file ([`reports/hand_verification_20_customers.csv`](reports/hand_verification_20_customers.csv)).

---

## 3. Technologies Used

- **Python 3** (Pandas, NumPy, Matplotlib, Seaborn, Plotly, Streamlit, Pytest, Jupyter)
- **Oracle SQL** (DDL constraints, virtual columns, indexes, CTEs, `NTILE(5) OVER`, `CASE`, analytical views)
- **Power BI & DAX** (Star Schema data model, 3-page executive report spec, 12 DAX measures)
- **Git & GitHub**

---

## 4. Architecture & Data Model

### Pipeline Flow

```mermaid
flowchart LR
    A["Raw CSV<br/>(data/raw/online_retail.csv)"] --> B["Data Cleaning<br/>(src/data_cleaning.py)"]
    B --> C["Cleaned Transactions<br/>(cleaned_transactions.csv)"]
    C --> D["RFM Calculation<br/>(src/rfm_calculation.py)"]
    D --> E["Quantile Scoring<br/>(src/rfm_scoring.py)"]
    E --> F["Customer Segmentation<br/>(src/customer_segmentation.py)"]
    F --> G["Processed CSVs & Reports<br/>(data/processed/, reports/)"]
    F --> H["Power BI Star Schema<br/>(data/powerbi/)"]
    G --> I["Streamlit Dashboard<br/>(dashboard/app.py)"]
    C --> J["Oracle Database<br/>(sql/01..06_*.sql)"]
```

### Star Schema (ER Diagram)

```mermaid
erDiagram
    DimCustomer ||--o{ FactTransactions : "CustomerID (1:N)"
    DimDate ||--o{ FactTransactions : "DateKey (1:N)"
    DimSegment ||--o{ DimCustomer : "SegmentKey (1:N)"

    FactTransactions {
        int TransactionID PK
        int DateKey FK
        string CustomerID FK
        int SegmentKey FK
        string InvoiceNo
        string StockCode
        int Quantity
        decimal UnitPrice
        decimal LineTotal
        string TransactionType
    }

    DimCustomer {
        string CustomerID PK
        string Country
        int SegmentKey FK
        string Segment
        int Recency
        int Frequency
        decimal Monetary
        string RFM_Score
    }

    DimDate {
        int DateKey PK
        date FullDate
        int Year
        string Quarter
        string YearMonth
    }

    DimSegment {
        int SegmentKey PK
        string SegmentName
        int DisplayOrder
        string RecommendedAction
    }
```

---

## 5. KPI Definitions

| KPI | Formula / Definition |
| --- | --- |
| **Reference Date** | $\max(\text{Valid Sale InvoiceDate normalized to day}) + 1\text{ day}$ |
| **Recency (Days)** | $\text{Reference Date} - \text{Last Purchase Date}$ (falls back to Last Activity Date for refund-only accounts) |
| **Frequency** | Count of distinct valid purchase `InvoiceNo` (`TransactionType = 'Sale'`); refunds do not increment Frequency |
| **Monetary** | Net revenue $= \sum(\text{Quantity} \times \text{UnitPrice})$ across both `Sale` (+) and `Refund` (-) rows |
| **Total Customers** | Count of unique identified customers in cleaned dataset |
| **Total Orders** | Count of distinct valid purchase invoices |
| **Average Order Value (AOV)** | $\text{Total Net Revenue} / \text{Total Orders}$ |
| **Repeat Customer Rate** | Percentage of customers with $\text{Frequency} \ge 2$ |
| **Segment Contribution %** | $(\text{Segment Net Revenue} / \text{Total Net Revenue}) \times 100$ |

---

## 6. Dataset Source

- **Primary Dataset:** [UCI Machine Learning Repository — Online Retail Dataset (ID 352)](https://archive.ics.uci.edu/dataset/352/online+retail) (541,909 raw transactions across Dec 2010 – Dec 2011).
- **Fallback:** If offline, `src/data_cleaning.py` automatically generates a synthetic retail dataset (>= 500 customers, >= 2,000 transactions) containing all edge cases.

---

## 7. Installation & Execution

### Prerequisites

- Python 3.10+ (tested on Python 3.14.5)
- Git

### Setup

```bash
git clone <your-repo-url>
cd rfm-customer-segmentation
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

### Run the End-to-End Pipeline

```bash
python -m src.main
```

This generates:
- `data/raw/online_retail.csv`
- `data/processed/cleaned_transactions.csv`, `customer_rfm.csv`, `customer_segments.csv`
- `data/powerbi/FactTransactions.csv`, `DimCustomer.csv`, `DimDate.csv`, `DimSegment.csv`
- `reports/data_quality_report.md`, `insights_summary.md`, `validation_report.md`, `hand_verification_20_customers.csv`
- `dashboard/assets/segment_overview.png`, `rfm_distributions.png`

### Launch the Streamlit Interactive Dashboard

```bash
streamlit run dashboard/app.py
```

Open `http://localhost:8501` in your browser.

---

## 8. Oracle SQL Setup

Execute the scripts in `sql/` in order using Oracle SQL Developer or SQL*Plus:

1. `sql/01_create_tables.sql` — Creates `CUSTOMERS`, `TRANSACTIONS`, `CUSTOMER_RFM`, `CUSTOMER_SEGMENTS`, constraints, virtual `line_total`, and indexes.
2. `sql/02_load_data.sql` — Creates `STG_CLEANED_TRANSACTIONS` (with SQL*Loader control template) and loads `CUSTOMERS` + `TRANSACTIONS`.
3. `sql/03_rfm_calculation.sql` — Computes `Recency`, `Frequency`, and net `Monetary` using CTEs, `TRUNC`, `MAX`, `COUNT(DISTINCT)`, and `SUM`.
4. `sql/04_rfm_scoring.sql` — Creates `VW_RFM_SCORES` with `NTILE(5) OVER (...)` and deterministic `customer_id` tie-breaking.
5. `sql/05_customer_segments.sql` — Populates `CUSTOMER_SEGMENTS` using `CASE` segmentation rules.
6. `sql/06_dashboard_views.sql` — Creates `VW_CUSTOMER_RFM_SUMMARY`, `VW_SEGMENT_CUSTOMER_COUNT`, `VW_SEGMENT_REVENUE`, and `VW_BUSINESS_KPIS`.

---

## 9. Power BI Setup

1. Run `python -m src.main` to generate `data/powerbi/*.csv`.
2. Open Power BI Desktop -> **Get Data** -> **Text/CSV** and import `FactTransactions.csv`, `DimCustomer.csv`, `DimDate.csv`, and `DimSegment.csv`.
3. Configure relationships per [`powerbi/data_model.md`](powerbi/data_model.md).
4. Add all measures from [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax).
5. Build the 3-page layout specified in [`powerbi/dashboard_requirements.md`](powerbi/dashboard_requirements.md).

---

## 10. Dashboard Visualizations

![Segment Overview](dashboard/assets/segment_overview.png)

![RFM Distributions](dashboard/assets/rfm_distributions.png)

---

## 11. Testing Instructions

Run the automated test suite with:

```bash
pytest -v
```

Tests cover duplicate removal, missing `CustomerID`, cancelled/refund tagging, single-order and multi-order customers, partial/full/excess refunds, zero and negative monetary values, identical RFM score tie-breaking, empty segment handling, and Python-vs-SQL `NTILE(5)` + `CASE` parity.

---

## 12. GitHub Repository Instructions

```bash
git init
git add .
git commit -m "feat: complete RFM customer segmentation analytics project"
git branch -M main
git remote add origin https://github.com/<your-username>/rfm-customer-segmentation.git
git push -u origin main
```

> [!NOTE]
> Large raw/processed CSVs can be kept locally or tracked via Git LFS if desired; by default `.gitignore` excludes virtual environments, caches, and temporary downloads while preserving project structure.
