# Validation & Reconciliation Report

## 1. Mandatory Acceptance Criteria Checks

| Acceptance Check | Status |
| --- | --- |
| Every eligible customer has exactly one segment | PASS |
| At least 4 distinct segments populated | PASS |
| Zero NULL or missing segment labels | PASS |
| Segment customer counts reconcile to total customers | PASS |
| Segment revenue reconciles to customer monetary total | PASS |
| 20-customer manual verification 100% matched | PASS |

### Reconciliation Totals
- **Total Eligible Customers**: 4,371 (Sum of Segment Counts: 4,371)
- **Total Customer Net Monetary**: 8,278,519.42 (Sum of Segment Revenue: 8,278,519.42)
- **Distinct Segments Populated**: 5 / 5

## 2. 20-Customer Hand-Verification Sample

Source reference file: [`hand_verification_20_customers.csv`](hand_verification_20_customers.csv)

| CustomerID | Source Transactions | Last Purchase Date | Recency | Frequency | Monetary | RFM Score | Segment | Match |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| 12347 | 182 sale lines (7 inv), 0 refund lines | 2011-12-07 | 3 | 7 | 4310.00 | 555 | Champions | PASS |
| 12362 | 266 sale lines (10 inv), 8 refund lines | 2011-12-06 | 4 | 10 | 5154.58 | 555 | Champions | PASS |
| 12364 | 85 sale lines (4 inv), 0 refund lines | 2011-12-02 | 8 | 4 | 1313.10 | 544 | Champions | PASS |
| 12352 | 85 sale lines (8 inv), 10 refund lines | 2011-11-03 | 37 | 8 | 1545.41 | 354 | Loyal Customers | PASS |
| 12356 | 59 sale lines (3 inv), 0 refund lines | 2011-11-17 | 23 | 3 | 2811.43 | 435 | Loyal Customers | PASS |
| 12359 | 245 sale lines (4 inv), 6 refund lines | 2011-10-13 | 58 | 4 | 6182.98 | 345 | Loyal Customers | PASS |
| 12349 | 73 sale lines (1 inv), 0 refund lines | 2011-11-21 | 19 | 1 | 1757.55 | 414 | Potential Loyalists | PASS |
| 12357 | 131 sale lines (1 inv), 0 refund lines | 2011-11-06 | 34 | 1 | 6207.67 | 315 | Potential Loyalists | PASS |
| 12358 | 19 sale lines (2 inv), 0 refund lines | 2011-12-08 | 2 | 2 | 1168.06 | 524 | Potential Loyalists | PASS |
| 12348 | 31 sale lines (4 inv), 0 refund lines | 2011-09-25 | 76 | 4 | 1797.24 | 244 | At Risk | PASS |
| 12363 | 23 sale lines (2 inv), 0 refund lines | 2011-08-22 | 110 | 2 | 552.00 | 223 | At Risk | PASS |
| 12378 | 219 sale lines (1 inv), 0 refund lines | 2011-08-02 | 130 | 1 | 4008.62 | 215 | At Risk | PASS |
| 12346 | 1 sale lines (1 inv), 1 refund lines | 2011-01-18 | 326 | 1 | 0.00 | 111 | Lost Customers | PASS |
| 12350 | 17 sale lines (1 inv), 0 refund lines | 2011-02-02 | 311 | 1 | 334.40 | 112 | Lost Customers | PASS |
| 12353 | 4 sale lines (1 inv), 0 refund lines | 2011-05-19 | 205 | 1 | 89.00 | 111 | Lost Customers | PASS |
| 12503 | 0 sale lines (0 inv), 1 refund lines | 2011-01-06 | 338 | 0 | -1126.00 | 111 | Lost Customers | PASS |
| 12505 | 0 sale lines (0 inv), 1 refund lines | 2011-02-11 | 302 | 0 | -4.50 | 111 | Lost Customers | PASS |
| 12354 | 58 sale lines (1 inv), 0 refund lines | 2011-04-21 | 233 | 1 | 1079.40 | 114 | Lost Customers | PASS |
| 12355 | 13 sale lines (1 inv), 0 refund lines | 2011-05-09 | 215 | 1 | 459.40 | 112 | Lost Customers | PASS |
| 12360 | 129 sale lines (3 inv), 0 refund lines | 2011-10-18 | 53 | 3 | 2662.06 | 335 | Loyal Customers | PASS |
