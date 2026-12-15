-- 03_views.sql
CREATE OR REPLACE VIEW v_monthly_spend AS
SELECT TRUNC(txn_date, 'MM')                                        AS spend_month,
       SUM(CASE WHEN txn_type = 'EXPENSE' THEN amount ELSE 0 END)   AS gross_spend,
       SUM(CASE WHEN txn_type = 'REFUND'  THEN amount ELSE 0 END)   AS refunds,
       SUM(signed_amount)                                           AS net_spend,
       COUNT(*)                                                     AS txn_count
FROM expense
GROUP BY TRUNC(txn_date, 'MM');

CREATE OR REPLACE VIEW v_category_month_spend AS
SELECT TRUNC(e.txn_date, 'MM') AS spend_month,
       c.category_id,
       c.category_name,
       SUM(e.signed_amount)    AS net_spend
FROM expense e JOIN category c ON c.category_id = e.category_id
GROUP BY TRUNC(e.txn_date, 'MM'), c.category_id, c.category_name;

CREATE OR REPLACE VIEW v_budget_status AS
SELECT s.spend_month, s.category_name, s.net_spend, b.monthly_limit,
       ROUND(s.net_spend / b.monthly_limit * 100, 1)             AS pct_used,
       CASE WHEN s.net_spend > b.monthly_limit THEN 'OVER BUDGET'
            WHEN s.net_spend > 0.9 * b.monthly_limit THEN 'WARNING'
            ELSE 'OK' END                                         AS status
FROM v_category_month_spend s
JOIN budget b ON b.category_id = s.category_id;
