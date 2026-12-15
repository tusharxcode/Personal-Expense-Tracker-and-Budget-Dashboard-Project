OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/clean_expenses.csv'
TRUNCATE INTO TABLE stg_expense
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(txn_id, txn_date DATE "YYYY-MM-DD", description, category, payment_method, txn_type,
 amount, signed_amount, month, month_start DATE "YYYY-MM-DD", is_month_end, category_source)
