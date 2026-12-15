-- 05_queries.sql  |  analysis + verification queries
-- Q1 Monthly totals (compare with data/source_truth_monthly_totals.csv: this is the reconciliation step)
SELECT TO_CHAR(spend_month,'YYYY-MM') AS month, net_spend FROM v_monthly_spend ORDER BY spend_month;

-- Q2 Reconciliation: grand total must equal 257,773.00 (sum of source_truth_monthly_totals.csv)
SELECT SUM(net_spend) AS grand_total FROM v_monthly_spend;

-- Q3 Spend by category (pie chart data)
SELECT c.category_name, SUM(e.signed_amount) AS net_spend,
       ROUND(100 * RATIO_TO_REPORT(SUM(e.signed_amount)) OVER (), 1) AS pct
FROM expense e JOIN category c ON c.category_id = e.category_id
GROUP BY c.category_name ORDER BY net_spend DESC;

-- Q4 Refund entries (test case)
SELECT txn_id, txn_date, description, amount FROM expense WHERE txn_type = 'REFUND' ORDER BY txn_date;

-- Q5 Month-end boundary transactions (test case): each must sit in its own month
SELECT txn_date, TO_CHAR(txn_date,'YYYY-MM') AS month, description, signed_amount
FROM expense WHERE txn_date = LAST_DAY(txn_date) ORDER BY txn_date;

-- Q6 Uncategorised expenses (test case)
SELECT e.txn_id, e.txn_date, e.description, e.amount
FROM expense e JOIN category c ON c.category_id = e.category_id
WHERE c.category_name = 'Uncategorised';

-- Q7 Month-over-month change
SELECT TO_CHAR(spend_month,'YYYY-MM') AS month, net_spend,
       net_spend - LAG(net_spend) OVER (ORDER BY spend_month) AS change_vs_prev
FROM v_monthly_spend ORDER BY spend_month;

-- Q8 Budget status for the worst months
SELECT TO_CHAR(spend_month,'YYYY-MM') AS month, category_name, net_spend, monthly_limit, pct_used, status
FROM v_budget_status WHERE status <> 'OK' ORDER BY pct_used DESC FETCH FIRST 10 ROWS ONLY;
