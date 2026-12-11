-- ============================================================================
-- 02_load_data.sql
-- Purpose : Load cleaned transaction data from data/processed/cleaned_transactions.csv
--           into staging, populate CUSTOMERS, and load TRANSACTIONS.
-- ============================================================================

-- OPTION A: SQL*Loader Control File (save as load_cleaned_transactions.ctl)
-- ----------------------------------------------------------------------------
-- OPTIONS (SKIP=1, DIRECT=TRUE)
-- LOAD DATA
-- INFILE 'data/processed/cleaned_transactions.csv'
-- INTO TABLE stg_cleaned_transactions
-- FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
-- TRAILING NULLCOLS
-- (
--   invoice_no        CHAR(20),
--   stock_code        CHAR(30),
--   description       CHAR(255),
--   quantity          INTEGER EXTERNAL,
--   invoice_date      TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
--   unit_price        DECIMAL EXTERNAL,
--   customer_id       CHAR(30),
--   country           CHAR(100),
--   is_cancelled      CHAR(10),
--   transaction_type  CHAR(10),
--   line_total        DECIMAL EXTERNAL,
--   invoice_date_only DATE "YYYY-MM-DD"
-- )
-- Run from shell:
--   sqlldr userid=username/password@db control=load_cleaned_transactions.ctl log=load.log

-- OPTION B: Staging table + MERGE into CUSTOMERS and INSERT into TRANSACTIONS
--           (also compatible with Oracle SQL Developer CSV Import Wizard)
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE stg_cleaned_transactions CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

CREATE TABLE stg_cleaned_transactions (
    invoice_no        VARCHAR2(20),
    stock_code        VARCHAR2(30),
    description       VARCHAR2(255),
    quantity          NUMBER(12,0),
    invoice_date      TIMESTAMP,
    unit_price        NUMBER(12,4),
    customer_id       VARCHAR2(30),
    country           VARCHAR2(100),
    is_cancelled      VARCHAR2(10),
    transaction_type  VARCHAR2(10),
    line_total        NUMBER(14,2),
    invoice_date_only DATE
);

-- After importing cleaned_transactions.csv into STG_CLEANED_TRANSACTIONS
-- (via SQL*Loader or SQL Developer Import Data wizard), execute the load below:

-- 1. Populate distinct CUSTOMERS using each customer's latest observed country
MERGE INTO customers dst
USING (
    SELECT
        TRIM(customer_id) AS customer_id,
        MAX(NVL(TRIM(country), 'Unknown')) KEEP (
            DENSE_RANK LAST ORDER BY invoice_date, invoice_no, stock_code
        ) AS country
    FROM stg_cleaned_transactions
    WHERE customer_id IS NOT NULL
    GROUP BY TRIM(customer_id)
) src
ON (dst.customer_id = src.customer_id)
WHEN MATCHED THEN
    UPDATE SET dst.country = src.country
WHEN NOT MATCHED THEN
    INSERT (customer_id, country)
    VALUES (src.customer_id, src.country);

-- 2. Populate TRANSACTIONS with standardized Refund/Sale flags
INSERT INTO transactions (
    invoice_no,
    stock_code,
    description,
    quantity,
    invoice_date,
    unit_price,
    transaction_type,
    is_cancelled,
    customer_id,
    country
)
SELECT
    TRIM(invoice_no),
    TRIM(stock_code),
    NVL(TRIM(description), 'Unknown Product'),
    CASE
        WHEN UPPER(TRIM(invoice_no)) LIKE 'C%' OR quantity < 0
            THEN -ABS(quantity)
        ELSE ABS(quantity)
    END AS quantity,
    invoice_date,
    ROUND(unit_price, 4),
    CASE
        WHEN UPPER(TRIM(invoice_no)) LIKE 'C%' OR quantity < 0
            THEN 'Refund'
        ELSE 'Sale'
    END AS transaction_type,
    CASE
        WHEN UPPER(TRIM(invoice_no)) LIKE 'C%' OR quantity < 0
            THEN 'Y'
        ELSE 'N'
    END AS is_cancelled,
    TRIM(customer_id),
    NVL(TRIM(country), 'Unknown')
FROM stg_cleaned_transactions
WHERE customer_id IS NOT NULL
  AND quantity <> 0
  AND unit_price > 0;

COMMIT;
