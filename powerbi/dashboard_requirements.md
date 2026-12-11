# Power BI Executive Dashboard Requirements & Build Guide

> [!NOTE]
> Power BI Desktop is a Windows GUI application (`.pbix` binary format). This directory provides import-ready Star Schema CSVs in `data/powerbi/`, complete DAX measures in `powerbi/dax_measures.dax`, and exact page-by-page layout specifications. An interactive Python/Streamlit equivalent is also provided in `dashboard/app.py`.

## 1. KPI Definitions

| KPI | DAX Measure | Formula / Business Rule |
| --- | --- | --- |
| **Total Customers** | `[Total Customers]` | Distinct count of identified `CustomerID`s (`DimCustomer`). |
| **Total Orders** | `[Total Orders]` | Distinct valid purchase `InvoiceNo` count (`TransactionType = "Sale"`). |
| **Total Revenue** | `[Total Revenue]` | Net revenue = `SUM(LineTotal)` across Sales (+) and Refunds (-). |
| **Average Order Value** | `[Average Order Value]` | `Total Revenue / Total Orders`. |
| **Average Recency** | `[Average Recency]` | Mean `Recency` (days between Reference Date and Last Purchase Date). |
| **Repeat Purchase Rate** | `[Repeat Purchase Rate]` | Percentage of customers with `Frequency >= 2`. |
| **Segment Contribution %** | `[Segment Contribution %]` | `Segment Revenue / All-Segment Revenue`. |

## 2. Global Slicers (Synced Across Pages 1 & 2)

- **Segment** (`DimSegment[SegmentName]` - Multi-select dropdown / tile slicer)
- **Country** (`DimCustomer[Country]` - Searchable dropdown)
- **Date Range** (`DimDate[FullDate]` - Between date slider)
- **Monetary Range** (`DimCustomer[Monetary]` - Numeric range slicer)
- **Frequency Range** (`DimCustomer[Frequency]` - Numeric range slicer)

## 3. Page Specifications (3-Page Executive Report)

### Page 1: Executive Overview
- **Header**: Title `"CUSTOMER SEGMENTATION | RFM ANALYTICS"`, last data refresh timestamp, global slicers bar.
- **Top KPI Card Row (6 Cards)**: `Total Customers`, `Total Orders`, `Total Revenue`, `Average Order Value`, `Average Recency`, `Repeat Purchase Rate`.
- **Main Visuals**:
  1. **Clustered Bar Chart**: `Customer Count by Segment` (`DimSegment[SegmentName]` vs `[Customer Count by Segment]`).
  2. **Clustered Bar Chart**: `Revenue by Segment` (`DimSegment[SegmentName]` vs `[Revenue by Segment]`).
  3. **Donut / Treemap Visual**: `Segment Contribution %` (`DimSegment[SegmentName]`, values `[Segment Contribution %]`).
  4. **Line / Area Chart**: Monthly Net Revenue Trend (`DimDate[YearMonth]` vs `[Total Revenue]`).

### Page 2: Customer Segmentation
- **Visuals**:
  1. **Scatter Chart**: `Recency` (X-axis) vs `Monetary` (Y-axis), Legend = `DimSegment[SegmentName]`, Size = `Frequency`, Details = `DimCustomer[CustomerID]`.
  2. **Clustered Column Chart**: `Total RFM Score` Distribution (`DimCustomer[Total_RFM_Score]` vs `[Total Customers]`).
  3. **Histogram / Column Chart**: `Frequency` Distribution (`DimCustomer[Frequency]` vs `[Total Customers]`).
  4. **Top 10 Customers Horizontal Bar Chart**: Top N filter (`Top 10` by `[Total Revenue]`) showing `DimCustomer[CustomerID]` and `Monetary`.
  5. **Segment Action Matrix**: `DimSegment[SegmentName]`, `[Customer Count by Segment]`, `[Revenue by Segment]`, `[Segment Contribution %]`, `DimSegment[RecommendedAction]`.

### Page 3: Customer Details and Drill-through
- **Drill-Through Field**: `DimCustomer[CustomerID]` (enabled so right-clicking any customer in Page 2 opens Page 3 filtered to that customer).
- **Customer Profile Card Strip**: `CustomerID`, `Country`, `Segment`, `R_Score`, `F_Score`, `M_Score`, `RFM_Score`, `Recency`, `Frequency`, `Monetary`.
- **Customer Summary Table**: `CustomerID`, `Recency`, `Frequency`, `Monetary`, `R_Score`, `F_Score`, `M_Score`, `Total_RFM_Score`, `Segment`.
- **Transaction History Table**: `FactTransactions[InvoiceNo]`, `FactTransactions[InvoiceDate]`, `FactTransactions[StockCode]`, `FactTransactions[Description]`, `FactTransactions[TransactionType]`, `FactTransactions[Quantity]`, `FactTransactions[UnitPrice]`, `FactTransactions[LineTotal]`.

## 4. Power BI Desktop Import Steps

1. Run `python -m src.main` to generate `data/powerbi/*.csv`.
2. Open Power BI Desktop -> **Get Data** -> **Text/CSV** and import `FactTransactions.csv`, `DimCustomer.csv`, `DimDate.csv`, and `DimSegment.csv`.
3. In **Model View**, verify the relationships listed in `powerbi/data_model.md`.
4. Create a dedicated `_Measures` table (Enter Data -> blank table) and paste measures from `powerbi/dax_measures.dax`.
5. Build Pages 1–3 following the layout above.
