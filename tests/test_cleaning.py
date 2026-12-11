"""Unit tests for data cleaning, deduplication, cancellation tagging, and missing values."""

from __future__ import annotations

import pandas as pd

from src.data_cleaning import clean_transactions


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            # Valid sale
            {
                "InvoiceNo": "536365",
                "StockCode": "85123A",
                "Description": "HEART HOLDER",
                "Quantity": 2,
                "InvoiceDate": "2011-12-01 10:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "10001.0",
                "Country": "United Kingdom",
            },
            # Exact duplicate of row 0
            {
                "InvoiceNo": "536365",
                "StockCode": "85123A",
                "Description": "HEART HOLDER",
                "Quantity": 2,
                "InvoiceDate": "2011-12-01 10:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "10001.0",
                "Country": "United Kingdom",
            },
            # Missing CustomerID -> excluded
            {
                "InvoiceNo": "536366",
                "StockCode": "71053",
                "Description": "LANTERN",
                "Quantity": 1,
                "InvoiceDate": "2011-12-02 11:00:00",
                "UnitPrice": 5.0,
                "CustomerID": None,
                "Country": "United Kingdom",
            },
            # Cancelled invoice (C-prefix) -> tagged as Refund with negative Quantity
            {
                "InvoiceNo": "C536367",
                "StockCode": "85123A",
                "Description": "HEART HOLDER",
                "Quantity": -1,
                "InvoiceDate": "2011-12-03 12:00:00",
                "UnitPrice": 10.0,
                "CustomerID": "10001",
                "Country": "United Kingdom",
            },
            # Non-positive UnitPrice -> excluded
            {
                "InvoiceNo": "536368",
                "StockCode": "FREE",
                "Description": "PROMO",
                "Quantity": 1,
                "InvoiceDate": "2011-12-03 13:00:00",
                "UnitPrice": 0.0,
                "CustomerID": "10002",
                "Country": "France",
            },
            # Negative quantity without C prefix -> tagged as Refund
            {
                "InvoiceNo": "536369",
                "StockCode": "71053",
                "Description": "LANTERN",
                "Quantity": -2,
                "InvoiceDate": "2011-12-04 09:00:00",
                "UnitPrice": 5.0,
                "CustomerID": "10002",
                "Country": "France",
            },
        ]
    )


def test_duplicate_transactions_removed() -> None:
    cleaned, metrics = clean_transactions(_sample_raw_df())
    assert metrics["duplicates_removed"] == 1
    sale_rows = cleaned[cleaned["InvoiceNo"] == "536365"]
    assert len(sale_rows) == 1
    assert sale_rows.iloc[0]["LineTotal"] == 20.0


def test_missing_customer_id_excluded() -> None:
    cleaned, metrics = clean_transactions(_sample_raw_df())
    assert metrics["missing_customer_id_removed"] == 1
    assert cleaned["CustomerID"].isna().sum() == 0
    assert "536366" not in set(cleaned["InvoiceNo"])


def test_cancellations_and_negative_quantities_classified_as_refund() -> None:
    cleaned, metrics = clean_transactions(_sample_raw_df())
    assert metrics["non_positive_price_removed"] == 1
    assert metrics["valid_sale_rows"] == 1
    assert metrics["refund_cancellation_rows"] == 2

    c_row = cleaned[cleaned["InvoiceNo"] == "C536367"].iloc[0]
    assert c_row["TransactionType"] == "Refund"
    assert bool(c_row["IsCancelled"]) is True
    assert c_row["Quantity"] == -1
    assert c_row["LineTotal"] == -10.0

    neg_row = cleaned[cleaned["InvoiceNo"] == "536369"].iloc[0]
    assert neg_row["TransactionType"] == "Refund"
    assert neg_row["LineTotal"] == -10.0
    assert c_row["CustomerID"] == "10001"
