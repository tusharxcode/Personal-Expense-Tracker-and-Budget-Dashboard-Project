-- 01_ddl.sql  |  Oracle 12c+ (XE 18c/21c)  |  Run as your own schema user in SQL Developer
-- Drop in reverse dependency order (ignore "does not exist" errors on first run)
DROP VIEW  v_budget_status;
DROP VIEW  v_category_month_spend;
DROP VIEW  v_monthly_spend;
DROP TABLE budget_alert  PURGE;
DROP TABLE expense       PURGE;
DROP TABLE budget        PURGE;
DROP TABLE payment_method PURGE;
DROP TABLE category      PURGE;
DROP TABLE stg_expense   PURGE;
DROP TABLE stg_budget    PURGE;

CREATE TABLE category (
  category_id    NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  category_name  VARCHAR2(30) NOT NULL UNIQUE
);

CREATE TABLE payment_method (
  method_id    NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  method_name  VARCHAR2(30) NOT NULL UNIQUE
);

CREATE TABLE budget (
  category_id    NUMBER PRIMARY KEY REFERENCES category(category_id),
  monthly_limit  NUMBER(12,2) NOT NULL CHECK (monthly_limit > 0)
);

CREATE TABLE expense (
  txn_id         VARCHAR2(10) PRIMARY KEY,
  txn_date       DATE         NOT NULL,
  description    VARCHAR2(100) NOT NULL,
  category_id    NUMBER       NOT NULL REFERENCES category(category_id),
  method_id      NUMBER       NOT NULL REFERENCES payment_method(method_id),
  txn_type       VARCHAR2(10) NOT NULL CHECK (txn_type IN ('EXPENSE','REFUND')),
  amount         NUMBER(12,2) NOT NULL CHECK (amount > 0),
  signed_amount  NUMBER(12,2) NOT NULL,   -- refunds are negative
  is_month_end   NUMBER(1)    DEFAULT 0 NOT NULL,
  category_source VARCHAR2(20),
  CONSTRAINT ck_signed CHECK (
    (txn_type = 'EXPENSE' AND signed_amount =  amount) OR
    (txn_type = 'REFUND'  AND signed_amount = -amount))
);
CREATE INDEX ix_expense_date ON expense(txn_date);
CREATE INDEX ix_expense_cat  ON expense(category_id);

CREATE TABLE budget_alert (
  alert_id      NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  alert_month   DATE         NOT NULL,
  category_id   NUMBER       NOT NULL REFERENCES category(category_id),
  net_spend     NUMBER(12,2) NOT NULL,
  monthly_limit NUMBER(12,2) NOT NULL,
  over_by       NUMBER(12,2) NOT NULL,
  created_at    TIMESTAMP DEFAULT SYSTIMESTAMP
);

-- Staging table: mirrors data/clean_expenses.csv exactly (loaded by SQL*Loader or the Import Wizard)
CREATE TABLE stg_expense (
  txn_id VARCHAR2(10), txn_date DATE, description VARCHAR2(100), category VARCHAR2(30),
  payment_method VARCHAR2(30), txn_type VARCHAR2(10), amount NUMBER(12,2), signed_amount NUMBER(12,2),
  month VARCHAR2(7), month_start DATE, is_month_end NUMBER(1), category_source VARCHAR2(20)
);

-- Budget staging (mirrors data/budgets.csv)
CREATE TABLE stg_budget (category VARCHAR2(30), monthly_limit NUMBER(12,2));
