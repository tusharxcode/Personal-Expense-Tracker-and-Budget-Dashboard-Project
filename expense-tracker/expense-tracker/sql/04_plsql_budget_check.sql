-- 04_plsql_budget_check.sql
-- Flags every category-month whose net spend is over its monthly limit.
-- Run the whole file in SQL Developer with "Run Script" (F5). Then: SET SERVEROUTPUT ON before the test call.
CREATE OR REPLACE PROCEDURE sp_check_budget (p_month IN DATE DEFAULT NULL) IS
  v_count NUMBER := 0;
BEGIN
  -- re-runnable: clear old alerts for the month being checked (or all months)
  DELETE FROM budget_alert
   WHERE p_month IS NULL OR alert_month = TRUNC(p_month, 'MM');

  FOR r IN (SELECT s.spend_month, s.category_id, s.category_name, s.net_spend, b.monthly_limit
              FROM v_category_month_spend s
              JOIN budget b ON b.category_id = s.category_id
             WHERE s.net_spend > b.monthly_limit
               AND (p_month IS NULL OR s.spend_month = TRUNC(p_month, 'MM'))
             ORDER BY s.spend_month, s.category_name)
  LOOP
    INSERT INTO budget_alert (alert_month, category_id, net_spend, monthly_limit, over_by)
    VALUES (r.spend_month, r.category_id, r.net_spend, r.monthly_limit, r.net_spend - r.monthly_limit);
    v_count := v_count + 1;
    DBMS_OUTPUT.PUT_LINE('BREACH ' || TO_CHAR(r.spend_month, 'YYYY-MM') || ' ' || r.category_name ||
                         ': spent ' || r.net_spend || ' / limit ' || r.monthly_limit);
  END LOOP;
  COMMIT;
  DBMS_OUTPUT.PUT_LINE('Breaches flagged: ' || v_count);
END sp_check_budget;
/

-- Test (expect 11 breaches for the sample data; they match data/budget_breaches_python.csv)
SET SERVEROUTPUT ON
EXEC sp_check_budget;
SELECT TO_CHAR(alert_month,'YYYY-MM') AS month, c.category_name, net_spend, monthly_limit, over_by
FROM budget_alert a JOIN category c ON c.category_id = a.category_id
ORDER BY alert_month, category_name;
