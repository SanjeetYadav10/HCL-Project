"""Unit tests for RFM calculation and quantile scoring edge cases."""

from __future__ import annotations

import pandas as pd

from src.data_cleaning import clean_transactions
from src.rfm_calculation import calculate_rfm
from src.rfm_scoring import score_rfm


def _build_edge_case_transactions() -> pd.DataFrame:
    raw = pd.DataFrame(
        [
            # Single-order customer (C1): 1 order on 2011-12-01 for 50.00
            {
                "InvoiceNo": "1001",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": 5,
                "InvoiceDate": "2011-12-01 10:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C1",
                "Country": "United Kingdom",
            },
            # Multiple-order customer (C2): 2 orders (2011-12-01 + 2011-12-08) = 150.00
            {
                "InvoiceNo": "1002",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": 10,
                "InvoiceDate": "2011-12-01 11:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C2",
                "Country": "United Kingdom",
            },
            {
                "InvoiceNo": "1003",
                "StockCode": "A2",
                "Description": "ITEM B",
                "Quantity": 5,
                "InvoiceDate": "2011-12-08 15:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C2",
                "Country": "United Kingdom",
            },
            # Partial refund customer (C3): 100.00 sale + (-30.00) refund = 70.00, Frequency=1
            {
                "InvoiceNo": "1004",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": 10,
                "InvoiceDate": "2011-12-05 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C3",
                "Country": "France",
            },
            {
                "InvoiceNo": "C1005",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": -3,
                "InvoiceDate": "2011-12-06 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C3",
                "Country": "France",
            },
            # Full refund -> zero monetary value (C4): 40.00 sale + (-40.00) refund = 0.00
            {
                "InvoiceNo": "1006",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": 4,
                "InvoiceDate": "2011-12-04 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C4",
                "Country": "Germany",
            },
            {
                "InvoiceNo": "C1007",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": -4,
                "InvoiceDate": "2011-12-05 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C4",
                "Country": "Germany",
            },
            # Excess refund -> negative monetary value (C5): 20.00 sale + (-50.00) refund = -30.00
            {
                "InvoiceNo": "1008",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": 2,
                "InvoiceDate": "2011-12-02 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C5",
                "Country": "Spain",
            },
            {
                "InvoiceNo": "C1009",
                "StockCode": "A1",
                "Description": "ITEM A",
                "Quantity": -5,
                "InvoiceDate": "2011-12-03 09:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "C5",
                "Country": "Spain",
            },
            # Refund-only customer (C6): zero valid purchases, -25.00 net monetary
            {
                "InvoiceNo": "C1010",
                "StockCode": "A3",
                "Description": "ITEM C",
                "Quantity": -5,
                "InvoiceDate": "2011-12-07 14:00:00",
                "UnitPrice": 5.0,
                "CustomerID": "C6",
                "Country": "EIRE",
            },
        ]
    )
    cleaned, _ = clean_transactions(raw)
    return cleaned


def test_single_multiple_refund_zero_negative_rfm() -> None:
    cleaned = _build_edge_case_transactions()
    rfm = calculate_rfm(cleaned).set_index("CustomerID")

    # Max valid sale date is 2011-12-08 -> ReferenceDate is 2011-12-09
    assert rfm.loc["C1", "ReferenceDate"] == "2011-12-09"

    # Single-order customer
    assert rfm.loc["C1", "Frequency"] == 1
    assert rfm.loc["C1", "Monetary"] == 50.0
    assert rfm.loc["C1", "Recency"] == 8

    # Multiple-order customer
    assert rfm.loc["C2", "Frequency"] == 2
    assert rfm.loc["C2", "Monetary"] == 150.0
    assert rfm.loc["C2", "Recency"] == 1

    # Partial refund reduces Monetary without inflating Frequency
    assert rfm.loc["C3", "Frequency"] == 1
    assert rfm.loc["C3", "GrossSales"] == 100.0
    assert rfm.loc["C3", "RefundAmount"] == 30.0
    assert rfm.loc["C3", "Monetary"] == 70.0

    # Zero monetary value
    assert rfm.loc["C4", "Frequency"] == 1
    assert rfm.loc["C4", "Monetary"] == 0.0

    # Negative monetary value
    assert rfm.loc["C5", "Frequency"] == 1
    assert rfm.loc["C5", "Monetary"] == -30.0

    # Refund-only customer (no valid purchase)
    assert rfm.loc["C6", "Frequency"] == 0
    assert rfm.loc["C6", "Monetary"] == -25.0
    assert rfm.loc["C6", "Recency"] == 2


def test_identical_rfm_values_score_deterministically() -> None:
    identical_rfm = pd.DataFrame(
        [
            {"CustomerID": f"CUST_{i:02d}", "Recency": 10, "Frequency": 2, "Monetary": 100.0}
            for i in range(10)
        ]
    )
    scored_1 = score_rfm(identical_rfm)
    scored_2 = score_rfm(identical_rfm.sample(frac=1.0, random_state=7)).sort_values(
        "CustomerID"
    ).reset_index(drop=True)

    assert scored_1["R_Score"].between(1, 5).all()
    assert scored_1["F_Score"].between(1, 5).all()
    assert scored_1["M_Score"].between(1, 5).all()
    assert scored_1["RFM_Score"].equals(scored_2["RFM_Score"])
