# Problem Statement and KPI Definitions

## Problem statement
Students and young professionals record spending in bank/UPI messages and notes, so totals are hard to trust: entries are duplicated, categories are missing or spelled differently, refunds are not netted off, and month-end purchases can land in the wrong month. Without clean data, nobody can see where money goes or notice when a category goes over budget.

This project builds a small pipeline that (1) cleans and categorises expenses in **Python**, (2) stores them in **Oracle** with a **PL/SQL** procedure that flags budget breaches, and (3) shows monthly spend, category split and budget status in **Power BI**.

## KPI definitions
| KPI | Definition |
|---|---|
| Gross spend | Sum of `amount` where `txn_type = EXPENSE` |
| Refunds | Sum of `amount` where `txn_type = REFUND` |
| **Net spend** | Gross spend - Refunds (= sum of `signed_amount`) |
| Monthly net spend | Net spend grouped by the calendar month of `txn_date`; refunds count in the month received |
| Category share % | Category net spend / total net spend |
| Avg daily spend | Net spend / number of distinct days with a transaction |
| Monthly budget | `monthly_limit` of the category (x number of months when several months are selected) |
| Budget used % | Net spend / Monthly budget |
| **Budget breach** | A category-month where net spend > monthly limit (flagged by `sp_check_budget`) |
| Uncategorised spend | Net spend with category `Uncategorised` (data-quality KPI; target is 0) |

## Acceptance criteria and where each is proven
| Criterion (from the project sheet) | Evidence |
|---|---|
| Monthly totals match source | `docs/data_quality_report.md` reconciliation table (11/11 months MATCH); SQL Q1/Q2; Power BI check 1 |
| Budget breach flagged by PL/SQL | `sql/04_plsql_budget_check.sql` writes 11 rows to `BUDGET_ALERT`; matches `data/budget_breaches_python.csv` |
| Category pie and trend line in dashboard | `powerbi/POWERBI_GUIDE.md` section 4 |
| Test: uncategorised expense | 4 rows in `data/uncategorised.csv`; SQL Q6 |
| Test: refund entries | 6 refunds, one crossing a month boundary (31 Jan purchase, 2 Feb refund); SQL Q4 |
| Test: month-end dates | Last-day transactions kept in their own month; SQL Q5 |
