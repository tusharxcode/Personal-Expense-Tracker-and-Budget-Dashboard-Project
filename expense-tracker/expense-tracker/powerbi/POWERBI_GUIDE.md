# Power BI Guide (build the .pbix yourself in about 45 minutes)

I can't create a `.pbix` file, so this is a step-by-step build. Use **Power BI Desktop** (Windows).

## 1. Load the data
Simplest: **Home > Get data > Text/CSV**
- `data/clean_expenses.csv` (name the table `Expenses`)
- `data/budgets.csv` (name it `Budgets`)

Using Oracle instead (better for the demo, since it shows all three tools): Get data > Oracle database, server `localhost/XEPDB1`, then pick `V_CATEGORY_MONTH_SPEND`, `EXPENSE`, `CATEGORY`, `BUDGET`. This needs the Oracle client (ODAC) installed.

In Power Query set types: `txn_date` and `month_start` = Date, `amount` and `signed_amount` = Fixed decimal number, `is_month_end` = Whole number.

## 2. Date table and relationships
Modeling > New table:
```DAX
DateTable =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2026, 1, 1 ), DATE ( 2026, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM yyyy" ),
    "Month Start", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
    "Day", DAY ( [Date] )
)
```
Select `Month` > Column tools > **Sort by column** = `Month No`.
Relationships (Model view): `DateTable[Date]` 1 to many `Expenses[txn_date]`; `Budgets[category]` 1 to many `Expenses[category]` (Budgets has only the 8 budgeted categories; Uncategorised simply has no budget).

## 3. Measures (New measure)
```DAX
Net Spend = SUM ( Expenses[signed_amount] )
Gross Spend = CALCULATE ( SUM ( Expenses[amount] ), Expenses[txn_type] = "EXPENSE" )
Refunds = CALCULATE ( SUM ( Expenses[amount] ), Expenses[txn_type] = "REFUND" )
Txn Count = COUNTROWS ( Expenses )
Avg Daily Spend = DIVIDE ( [Net Spend], DISTINCTCOUNT ( Expenses[txn_date] ) )
Uncategorised Spend = CALCULATE ( [Net Spend], Expenses[category] = "Uncategorised" )
Monthly Budget =
SUMX ( VALUES ( DateTable[Month Start] ),
       CALCULATE ( SUM ( Budgets[monthly_limit] ) ) )
Budget Variance = [Monthly Budget] - [Net Spend]
Budget Used % = DIVIDE ( [Net Spend], [Monthly Budget] )
Over Budget Flag = IF ( [Net Spend] > [Monthly Budget] && [Monthly Budget] > 0, "OVER BUDGET", "OK" )
MoM Change = [Net Spend] - CALCULATE ( [Net Spend], DATEADD ( DateTable[Date], -1, MONTH ) )
```
`Monthly Budget` multiplies the limit by the number of months in the current filter, so it stays correct on the cards and the matrix.

## 4. Report page "Expense Dashboard"
| Visual | Setup |
|---|---|
| Cards (4) | Net Spend, Refunds, Avg Daily Spend, Budget Used % |
| **Pie/donut** | Legend `Expenses[category]`, Values `Net Spend` (required: category pie) |
| **Line chart** | X `DateTable[Month]`, Y `Net Spend` (required: trend line). Add `Monthly Budget` as a second line if wanted |
| Clustered bar | Axis `category`, Values `Net Spend` and `Monthly Budget` |
| **Matrix (drill-down)** | Rows: `DateTable[Month]` > `Expenses[category]` > `Expenses[description]`; Values: `Net Spend`, `Monthly Budget`, `Over Budget Flag`. Turn on drill mode (down-arrow icons) |
| Table | Columns: txn_date, description, category, signed_amount. Filter `txn_type` = REFUND for a refund list |
| **Slicers** | `DateTable[Month]` (dropdown), `Expenses[category]` (list), `Expenses[payment_method]` (buttons) |

Conditional formatting (matrix, `Over Budget Flag`): Format > Cell elements > Font colour > Format by rules: "OVER BUDGET" = red.

## 5. Acceptance checks to screenshot
1. Select **Jan 2026** on the Month slicer: Net Spend card must read **27,190**. Compare with `data/monthly_totals.csv` (sum all months = 257,773).
2. Matrix with Month > Category shows red "OVER BUDGET" for Oct 2026 Shopping (6,694 against 4,000).
3. The Uncategorised slice appears in the pie (4 transactions).
4. Drill from Feb 2026 to Shopping: the refund (-1,899) appears.
