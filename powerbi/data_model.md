# Power BI Star Schema Data Model

## 1. Model Architecture

The Power BI semantic model follows a clean **Star Schema** exported automatically to `data/powerbi/` by `python -m src.main`:

- **`FactTransactions`** (`data/powerbi/FactTransactions.csv`): Transaction line-item grain (`Sale` and `Refund` records).
- **`DimCustomer`** (`data/powerbi/DimCustomer.csv`): Customer-level attributes, RFM metrics (`Recency`, `Frequency`, `Monetary`), RFM scores, and assigned `Segment`.
- **`DimDate`** (`data/powerbi/DimDate.csv`): Calendar dimension covering the full transaction date range (`DateKey` in `YYYYMMDD`).
- **`DimSegment`** (`data/powerbi/DimSegment.csv`): Standardized 5-segment lookup with `DisplayOrder`, business descriptions, and recommended marketing actions.

## 2. Star Schema Diagram (Mermaid)

```mermaid
erDiagram
    DimCustomer ||--o{ FactTransactions : "CustomerID (1:N)"
    DimDate ||--o{ FactTransactions : "DateKey (1:N)"
    DimSegment ||--o{ DimCustomer : "SegmentKey (1:N)"
    DimSegment ||--o{ FactTransactions : "SegmentKey (1:N, inactive or snowflake)"

    FactTransactions {
        int TransactionID PK
        int DateKey FK
        string CustomerID FK
        int SegmentKey FK
        string InvoiceNo
        string StockCode
        string Description
        datetime InvoiceDate
        int Quantity
        decimal UnitPrice
        decimal LineTotal
        string TransactionType
        boolean IsCancelled
        string Country
    }

    DimCustomer {
        string CustomerID PK
        string Country
        int SegmentKey FK
        string Segment
        date FirstPurchaseDate
        date LastPurchaseDate
        date EffectiveLastDate
        int Recency
        int Frequency
        decimal Monetary
        decimal GrossSales
        decimal RefundAmount
        int R_Score
        int F_Score
        int M_Score
        string RFM_Score
        int Total_RFM_Score
    }

    DimDate {
        int DateKey PK
        date FullDate
        int Year
        string Quarter
        int MonthNumber
        string MonthName
        string YearMonth
        int DayOfMonth
        int DayOfWeek
        string DayName
        boolean IsWeekend
    }

    DimSegment {
        int SegmentKey PK
        string SegmentName
        int DisplayOrder
        string Description
        string RecommendedAction
    }
```

## 3. Relationships Configuration

| From Table (Many) | Column | To Table (One) | Column | Cardinality | Cross-Filter Direction | Active |
| --- | --- | --- | --- | --- | --- | --- |
| `FactTransactions` | `CustomerID` | `DimCustomer` | `CustomerID` | Many-to-One (`*:1`) | Single | **Yes** |
| `FactTransactions` | `DateKey` | `DimDate` | `DateKey` | Many-to-One (`*:1`) | Single | **Yes** |
| `DimCustomer` | `SegmentKey` | `DimSegment` | `SegmentKey` | Many-to-One (`*:1`) | Single | **Yes** |
| `FactTransactions` | `SegmentKey` | `DimSegment` | `SegmentKey` | Many-to-One (`*:1`) | Single | **No** (avoids ambiguous path; `DimSegment` filters `DimCustomer` -> `FactTransactions`) |

> [!TIP]
> Sort `DimSegment[SegmentName]` by `DimSegment[DisplayOrder]` and mark `DimDate` as a **Date Table** using `DimDate[FullDate]` in Power BI Desktop for clean chronological charts and segment ordering.
