"""
clean_expenses.py
Cleans raw_expenses.csv, categorises expenses, reconciles monthly totals with the
source ledger and writes the reports used by Oracle and Power BI.

Run:  python clean_expenses.py
Needs: pandas  (pip install pandas)
"""
import csv
import re
from decimal import Decimal
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

# Keyword rules for expenses with a blank or unknown category (first match wins)
RULES = [
    ("Food", ["swiggy", "zomato", "canteen", "chai", "grocer", "d-mart", "dmart", "bakery", "dinner",
              "lunch", "fruit", "vegetable", "restaurant", "cafe"]),
    ("Transport", ["uber", "ola ", "metro", "auto fare", "bus pass", "taxi", "fuel", "petrol"]),
    ("Shopping", ["amazon", "myntra", "flipkart", "shoes", "clothes", "headphone"]),
    ("Bills", ["electricity", "recharge", "wifi", "broadband", "water bill"]),
    ("Entertainment", ["netflix", "spotify", "movie", "gaming", "concert", "bowling"]),
    ("Health", ["pharmacy", "doctor", "dental", "clinic", "medicine"]),
    ("Education", ["udemy", "stationery", "xerox", "exam fee", "textbook", "course"]),
    ("Rent", ["rent"]),
]
VALID_CATEGORIES = {c for c, _ in RULES}


def categorise(desc: str) -> str:
    d = desc.lower() + " "
    for cat, words in RULES:
        if any(w in d for w in words):
            return cat
    return "Uncategorised"


def parse_amount(text: str):
    # find the first number, ignoring prefixes such as "Rs." or the rupee sign
    m = re.search(r"-?\d[\d,]*\.?\d*", str(text))
    if not m:
        return None
    return float(m.group(0).replace(",", ""))


def parse_date(text: str):
    t = str(text).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return pd.to_datetime(t, format="%Y-%m-%d", errors="coerce")
    if re.fullmatch(r"\d{2}-\d{2}-\d{4}", t):
        return pd.to_datetime(t, format="%d-%m-%Y", errors="coerce")
    return pd.NaT


def main():
    q = {}  # data-quality counters
    df = pd.read_csv(DATA / "raw_expenses.csv", dtype=str, keep_default_na=False)
    q["raw_rows"] = len(df)

    for c in df.columns:
        df[c] = df[c].str.strip()

    dup = df.duplicated(subset=["txn_id"], keep="first")
    q["duplicate_rows_removed"] = int(dup.sum())
    df = df[~dup].copy()

    q["non_iso_dates_fixed"] = int((~df["txn_date"].str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
    df["txn_date"] = df["txn_date"].map(parse_date)
    q["invalid_dates_dropped"] = int(df["txn_date"].isna().sum())

    q["text_amounts_fixed"] = int((~df["amount"].str.match(r"^\d+(\.\d+)?$")).sum())
    df["amount"] = df["amount"].map(parse_amount)
    bad_amt = df["amount"].isna() | (df["amount"] <= 0)
    q["invalid_amounts_dropped"] = int(bad_amt.sum())
    df = df[~df["txn_date"].isna() & ~bad_amt].copy()

    df["txn_type"] = df["txn_type"].str.upper().replace("", "EXPENSE")
    q["refund_rows"] = int((df["txn_type"] == "REFUND").sum())

    orig = df["category"].str.strip().str.title()
    q["category_spelling_fixed"] = int(((df["category"] != "") & (df["category"] != orig) & orig.isin(VALID_CATEGORIES)).sum())
    q["blank_category_rows"] = int((df["category"] == "").sum())
    keyword_cat = df["description"].map(categorise)
    use_orig = orig.isin(VALID_CATEGORIES)
    df["category"] = orig.where(use_orig, keyword_cat)
    df["category_source"] = use_orig.map({True: "original", False: "keyword_rule"})
    df.loc[df["category"] == "Uncategorised", "category_source"] = "uncategorised"
    q["categorised_by_rule"] = int((df["category_source"] == "keyword_rule").sum())
    q["uncategorised_rows"] = int((df["category"] == "Uncategorised").sum())

    # refunds reduce spending
    df["signed_amount"] = df["amount"].where(df["txn_type"] == "EXPENSE", -df["amount"]).round(2)
    df["month"] = df["txn_date"].dt.strftime("%Y-%m")
    df["month_start"] = df["txn_date"].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
    df["is_month_end"] = (df["txn_date"] == df["txn_date"] + pd.offsets.MonthEnd(0)).astype(int)
    q["month_end_rows"] = int(df["is_month_end"].sum())
    q["clean_rows"] = len(df)

    df = df.sort_values(["txn_date", "txn_id"])
    out = df.copy()
    out["txn_date"] = out["txn_date"].dt.strftime("%Y-%m-%d")
    out[["txn_id", "txn_date", "description", "category", "payment_method", "txn_type",
         "amount", "signed_amount", "month", "month_start", "is_month_end", "category_source"]
        ].to_csv(DATA / "clean_expenses.csv", index=False)

    monthly = df.groupby("month")["signed_amount"].sum().round(2).reset_index(name="net_spend")
    monthly.to_csv(DATA / "monthly_totals.csv", index=False)
    cat_month = df.groupby(["month", "category"])["signed_amount"].sum().round(2).reset_index(name="net_spend")
    cat_month.to_csv(DATA / "category_month_totals.csv", index=False)
    df[df["category"] == "Uncategorised"][["txn_id", "txn_date", "description", "amount"]].assign(
        txn_date=lambda x: x["txn_date"].dt.strftime("%Y-%m-%d")).to_csv(DATA / "uncategorised.csv", index=False)

    # ---- budget check (Python cross-check of the Oracle PL/SQL result) ----
    bud = pd.read_csv(DATA / "budgets.csv")
    chk = cat_month.merge(bud, on="category", how="left")
    chk["over_by"] = (chk["net_spend"] - chk["monthly_limit"]).round(2)
    breaches = chk[chk["over_by"] > 0].sort_values(["month", "category"])
    breaches.to_csv(DATA / "budget_breaches_python.csv", index=False)

    # ---- reconciliation against the source ledger ----
    truth = {r["month"]: Decimal(r["net_spend"]) for r in csv.DictReader(open(DATA / "source_truth_monthly_totals.csv"))}
    indep = {}  # independent recomputation straight from clean_expenses.csv with Decimal
    for r in csv.DictReader(open(DATA / "clean_expenses.csv")):
        indep[r["month"]] = indep.get(r["month"], Decimal("0")) + Decimal(r["signed_amount"])
    rec_rows, all_ok = [], True
    for m in sorted(truth):
        py = Decimal(str(monthly.loc[monthly.month == m, "net_spend"].iloc[0])).quantize(Decimal("0.01"))
        ok = py == truth[m] == indep[m].quantize(Decimal("0.01"))
        all_ok &= ok
        rec_rows.append((m, truth[m], py, "MATCH" if ok else "MISMATCH"))

    write_reports(q, df, monthly, cat_month, breaches, rec_rows, all_ok)
    print("clean rows:", q["clean_rows"], "| reconciliation:", "ALL MONTHS MATCH" if all_ok else "MISMATCH FOUND")


def write_reports(q, df, monthly, cat_month, breaches, rec_rows, all_ok):
    rec_md = "\n".join(f"| {m} | {t:,.2f} | {p:,.2f} | {s} |" for m, t, p, s in rec_rows)
    dq = f"""# Data-Quality Report

Generated by `python/clean_expenses.py`. Data is synthetic (see README).

| Issue found in raw_expenses.csv | Rows | Treatment |
|---|---|---|
| Raw rows read | {q['raw_rows']} | - |
| Exact duplicate rows (same txn_id) | {q['duplicate_rows_removed']} | Removed, first copy kept |
| Dates not in YYYY-MM-DD (DD-MM-YYYY) | {q['non_iso_dates_fixed']} | Parsed with explicit format |
| Unparseable dates | {q['invalid_dates_dropped']} | Dropped |
| Amounts with text such as Rs. or the rupee sign | {q['text_amounts_fixed']} | Symbols and commas stripped |
| Zero, negative or missing amounts | {q['invalid_amounts_dropped']} | Dropped |
| Category spelling/case/space problems | {q['category_spelling_fixed']} | Normalised to title case |
| Blank category | {q['blank_category_rows']} | Keyword rules on description |
| Categorised by keyword rule | {q['categorised_by_rule']} | `category_source = keyword_rule` |
| Still uncategorised after rules | {q['uncategorised_rows']} | Category `Uncategorised`, listed in data/uncategorised.csv |
| Refund entries | {q['refund_rows']} | Stored with negative `signed_amount` |
| Transactions on the last day of a month | {q['month_end_rows']} | Kept in their own month, flagged `is_month_end` |
| **Clean rows** | **{q['clean_rows']}** | |

## Business rules
- Net spend = sum of expenses minus refunds (`signed_amount`).
- A refund is counted in the month it is received, not the month of the original purchase.
- A month-end purchase belongs to that month, even late at night.

## Monthly reconciliation (source ledger vs cleaned data)
| Month | Source total | Cleaned total | Result |
|---|---|---|---|
{rec_md}

Overall: **{'ALL MONTHS MATCH' if all_ok else 'MISMATCH - investigate'}**
"""
    (DATA.parent / "docs" / "data_quality_report.md").write_text(dq, encoding="utf-8")

    net = df["signed_amount"].sum()
    top_m = monthly.sort_values("net_spend", ascending=False).iloc[0]
    low_m = monthly.sort_values("net_spend").iloc[0]
    cat_tot = df.groupby("category")["signed_amount"].sum().sort_values(ascending=False)
    pay = df[df["txn_type"] == "EXPENSE"].groupby("payment_method")["amount"].sum().sort_values(ascending=False)
    wk = df[df["txn_type"] == "EXPENSE"].assign(w=lambda x: x["txn_date"].dt.dayofweek >= 5).groupby("w")["amount"].sum()
    worst = breaches.sort_values("over_by", ascending=False).head(3)
    worst_md = "\n".join(f"- {r.month} {r.category}: spent {r.net_spend:,.0f} against a limit of {r.monthly_limit:,.0f} (over by {r.over_by:,.0f})"
                         for r in worst.itertuples()) or "- none"
    ins = f"""# Insights Summary

Computed from the cleaned (synthetic) data by `python/clean_expenses.py`.

1. **Total net spend** for {monthly.shape[0]} months is Rs {net:,.0f}, an average of Rs {net / monthly.shape[0]:,.0f} per month.
2. **Highest-spend month:** {top_m['month']} (Rs {top_m['net_spend']:,.0f}). **Lowest:** {low_m['month']} (Rs {low_m['net_spend']:,.0f}).
3. **Biggest category:** {cat_tot.index[0]} at Rs {cat_tot.iloc[0]:,.0f} ({cat_tot.iloc[0] / net:.0%} of net spend); next is {cat_tot.index[1]} ({cat_tot.iloc[1] / net:.0%}).
4. **Budget breaches:** {len(breaches)} category-months went over their limit. Worst three:
{worst_md}
5. **Refunds** returned Rs {-df.loc[df.txn_type == 'REFUND', 'signed_amount'].sum():,.0f} across {q['refund_rows']} entries.
6. **Payment mix:** {pay.index[0]} is the most used method (Rs {pay.iloc[0]:,.0f} of expenses).
7. **Weekend share** of expenses: {wk.get(True, 0) / wk.sum():.0%}.
8. **Data quality:** {q['uncategorised_rows']} expenses stayed uncategorised; they are listed for manual review.

Recommendation: set Food and Shopping limits using the breach months above, and review uncategorised items monthly.
"""
    (DATA.parent / "docs" / "insights_summary.md").write_text(ins, encoding="utf-8")


if __name__ == "__main__":
    main()
