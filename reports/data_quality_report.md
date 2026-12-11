# Data Quality Report

## 1. Executive Summary

- **Raw Transaction Rows**: 541,909
- **Cleaned Transaction Rows**: 401,564 (74.10% retained)
- **Total Excluded Rows**: 140,345
- **Distinct Identified Customers**: 4,371
- **Transaction Date Range**: `2010-12-01 08:26:00` to `2011-12-09 12:50:00`

## 2. Raw Missing Value Inspection

| Column | Missing / Blank Count |
| --- | ---: |
| `InvoiceNo` | 0 |
| `StockCode` | 0 |
| `Description` | 1,454 |
| `Quantity` | 0 |
| `InvoiceDate` | 0 |
| `UnitPrice` | 0 |
| `CustomerID` | 135,080 |
| `Country` | 0 |

## 3. Cleaning & Exclusion Breakdown

| Cleaning Step | Rows Removed / Affected | Rationale |
| --- | ---: | --- |
| Exact Duplicate Removal | 5,268 | Prevent double-counting identical line items. |
| Invalid `InvoiceDate` | 0 | Cannot compute Recency without a valid timestamp. |
| Invalid Numeric `Quantity` / `UnitPrice` | 0 | Non-numeric values cannot contribute to Monetary totals. |
| Missing `CustomerID` | 135,037 | Guest / unidentified transactions cannot be assigned to customer RFM profiles. |
| Zero `Quantity` | 0 | Zero-quantity rows represent non-monetary ledger artifacts. |
| Non-Positive `UnitPrice` (`<= 0`) | 40 | Free promotional items or manual write-offs (`UnitPrice <= 0`) are excluded from revenue calculations. |

## 4. Refunds, Cancellations, and Revenue Reconciliation

- **Valid Sale Line Items (`TransactionType = 'Sale'`)**: 392,692 across 18,532 distinct invoices
- **Refund / Cancellation Line Items (`TransactionType = 'Refund'`)**: 8,872 across 3,654 distinct credit invoices
- **Gross Valid Sales Revenue**: 8,887,208.89
- **Refund / Cancellation Revenue Impact**: -608,689.47
- **Net Revenue (Sales + Refunds)**: 8,278,519.42

> [!NOTE]
> **Refund Policy**: Invoices starting with `'C'` or having negative `Quantity` are explicitly tagged as `Refund` (`IsCancelled = True`) with negative `LineTotal`. They do **not** increment `Frequency` (distinct valid purchase invoices), and they deduct from `Monetary` so partial refunds, full refunds, and refund-only customers are accurately reflected without inflating purchase counts.
