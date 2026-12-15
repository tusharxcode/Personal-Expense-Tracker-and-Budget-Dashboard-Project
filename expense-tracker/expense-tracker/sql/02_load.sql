-- 02_load.sql  |  Step 1: get the CSVs into the staging tables, Step 2: run the INSERTs below.
--
-- STEP 1 (choose ONE way)
--  A) SQL Developer (easiest): right-click table STG_EXPENSE > Import Data > pick data/clean_expenses.csv
--     (Header = yes, date format YYYY-MM-DD). Repeat for STG_BUDGET with data/budgets.csv.
--  B) SQL*Loader from a command prompt:
--       sqlldr userid=YOUR_USER/YOUR_PASSWORD@localhost/XEPDB1 control=sql/load_expense.ctl
--       sqlldr userid=YOUR_USER/YOUR_PASSWORD@localhost/XEPDB1 control=sql/load_budget.ctl
--
-- STEP 2: run from here
INSERT INTO category (category_name)
  SELECT DISTINCT category FROM stg_expense
  UNION
  SELECT DISTINCT category FROM stg_budget;

INSERT INTO payment_method (method_name)
  SELECT DISTINCT payment_method FROM stg_expense;

INSERT INTO budget (category_id, monthly_limit)
  SELECT c.category_id, b.monthly_limit
  FROM stg_budget b JOIN category c ON c.category_name = b.category;

INSERT INTO expense (txn_id, txn_date, description, category_id, method_id, txn_type,
                     amount, signed_amount, is_month_end, category_source)
  SELECT s.txn_id, s.txn_date, s.description, c.category_id, p.method_id, s.txn_type,
         s.amount, s.signed_amount, s.is_month_end, s.category_source
  FROM stg_expense s
  JOIN category c       ON c.category_name = s.category
  JOIN payment_method p ON p.method_name   = s.payment_method;
COMMIT;

-- Load check: expect 535 expense rows, 9 categories (8 budgeted + Uncategorised)
SELECT COUNT(*) AS expense_rows FROM expense;
SELECT COUNT(*) AS category_rows FROM category;
