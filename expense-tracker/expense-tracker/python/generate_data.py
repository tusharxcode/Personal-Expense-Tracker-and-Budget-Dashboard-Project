"""
generate_data.py
Creates SYNTHETIC personal-expense data (Jan-Nov 2026, amounts in INR) with the
test cases required by the project sheet:
  * uncategorised expenses   * refund entries   * month-end boundary dates
plus extra realistic problems (duplicates, text amounts, mixed date formats,
inconsistent category spelling).

Outputs (in ../data):
  raw_expenses.csv                 dirty input for clean_expenses.py
  budgets.csv                      monthly limit per category
  source_truth_monthly_totals.csv  the "source" ledger totals used to reconcile

Run:  python generate_data.py
"""
import csv
import calendar
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

random.seed(2026)
DATA = Path(__file__).resolve().parent.parent / "data"
DATA.mkdir(exist_ok=True)

START, END = date(2026, 1, 1), date(2026, 11, 30)
METHODS = ["UPI", "UPI", "UPI", "Debit Card", "Credit Card", "Cash"]

BUDGETS = {"Rent": 8000, "Food": 6000, "Transport": 2500, "Shopping": 4000,
           "Bills": 3000, "Entertainment": 1500, "Health": 1500, "Education": 3000}

ledger = []  # clean source-of-truth rows: (date, desc, category, amount, method, type)


def add(d, desc, cat, amt, method=None, typ="EXPENSE"):
    if START <= d <= END:
        ledger.append((d, desc, cat, round(float(amt), 2), method or random.choice(METHODS), typ))


def rnd_day(y, m, lo=1, hi=None):
    hi = hi or calendar.monthrange(y, m)[1]
    return date(y, m, random.randint(lo, hi))


FOOD = ["Swiggy order", "Zomato order", "Canteen lunch", "Chai and snacks", "D-Mart groceries",
        "Bakery", "Dinner with friends", "Fruit and vegetables"]
TRANSPORT = ["Uber ride", "Ola ride", "Metro card recharge", "Auto fare", "Bus pass top-up"]
SHOP = ["Amazon order", "Myntra clothes", "Flipkart order", "Shoes purchase", "Headphones accessory"]
ENT = ["Movie tickets", "Gaming top-up", "Concert pass", "Bowling with friends"]
HEALTH = ["Pharmacy purchase", "Doctor consultation", "Dental check-up"]
EDU = ["Udemy course", "Stationery and xerox", "Online exam fee", "Textbook purchase"]

for m in range(1, 12):
    y = 2026
    last = calendar.monthrange(y, m)[1]
    add(date(y, m, 1), "Room rent", "Rent", 8000, "Bank Transfer")
    add(rnd_day(y, m, 5, 10), "Electricity bill", "Bills", random.randint(700, 1400))
    add(rnd_day(y, m, 11, 14), "Jio mobile recharge", "Bills", 349)
    add(rnd_day(y, m, 15, 18), "WiFi broadband", "Bills", 600)
    add(date(y, m, 15), "Netflix subscription", "Entertainment", 199, "Credit Card")
    add(date(y, m, 20), "Spotify Premium", "Entertainment", 119, "Credit Card")
    # heavier food months create budget breaches
    n_food = random.randint(24, 32) if m in (3, 6, 9, 10) else random.randint(18, 24)
    for _ in range(n_food):
        add(rnd_day(y, m), random.choice(FOOD), "Food", random.randint(60, 420))
    for _ in range(random.randint(8, 14)):
        add(rnd_day(y, m), random.choice(TRANSPORT), "Transport", random.randint(40, 320))
    for _ in range(random.randint(1, 3) + (2 if m in (10, 11) else 0)):
        add(rnd_day(y, m), random.choice(SHOP), "Shopping", random.randint(400, 2400))
    for _ in range(random.randint(0, 2)):
        add(rnd_day(y, m), random.choice(ENT), "Entertainment", random.randint(250, 700))
    for _ in range(random.randint(0, 2)):
        add(rnd_day(y, m), random.choice(HEALTH), "Health", random.randint(150, 900))
    for _ in range(random.randint(1, 2)):
        add(rnd_day(y, m), random.choice(EDU), "Education", random.randint(100, 1500))
    # month-end boundary transactions (last day of every month)
    add(date(y, m, last), "Late night Swiggy order", "Food", random.randint(150, 450))
    add(date(y, m, last), "Month-end metro recharge", "Transport", 200)

# Refund entries (including one that crosses a month boundary: bought Jan 31, refunded Feb 2)
add(date(2026, 1, 31), "Myntra clothes", "Shopping", 1899)
add(date(2026, 2, 2), "Refund - Myntra clothes", "Shopping", 1899, "Credit Card", "REFUND")
shop_rows = [r for r in ledger if r[2] == "Shopping" and r[5] == "EXPENSE" and r[0] < date(2026, 11, 20)]
for r in random.sample(shop_rows, 5):
    add(r[0] + timedelta(days=random.randint(2, 9)), "Refund - " + r[1], "Shopping", r[3], r[4], "REFUND")

ledger.sort(key=lambda r: (r[0], r[1]))

# ---- ground-truth monthly totals (net = expenses - refunds) -------------------
truth = {}
for d, _, _, amt, _, typ in ledger:
    key = d.strftime("%Y-%m")
    truth[key] = truth.get(key, Decimal("0")) + (Decimal(str(amt)) if typ == "EXPENSE" else -Decimal(str(amt)))
with open(DATA / "source_truth_monthly_totals.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["month", "net_spend"])
    for k in sorted(truth):
        w.writerow([k, f"{truth[k]:.2f}"])

# ---- write raw file and make it dirty ------------------------------------
raw = []
for i, (d, desc, cat, amt, method, typ) in enumerate(ledger, start=1):
    raw.append({"txn_id": f"T{i:05d}", "txn_date": d.isoformat(), "description": desc,
                "category": cat, "amount": f"{amt:.2f}", "payment_method": method, "txn_type": typ})

keyworded = [r for r in raw if r["txn_type"] == "EXPENSE" and r["category"] in ("Food", "Transport", "Shopping")]
for r in random.sample(keyworded, 12):           # blank category -> Python keyword rules fix these
    r["category"] = ""
for r in random.sample([r for r in raw if r["category"] == "Food"], 3):
    r["category"] = random.choice(["food ", "FOOD", " Food"])
for r in random.sample([r for r in raw if r["category"] == "Transport"], 2):
    r["category"] = "transport"
for r in random.sample([r for r in raw if r["txn_type"] == "EXPENSE" and r["category"] == "Food"], 6):
    r["txn_date"] = date.fromisoformat(r["txn_date"]).strftime("%d-%m-%Y")  # mixed date format
for r in random.sample([r for r in raw if r["txn_type"] == "EXPENSE" and float(r["amount"]) >= 1000], 3):
    r["amount"] = "Rs. {:,.2f}".format(float(r["amount"]))                  # text amounts
for r in random.sample([r for r in raw if r["txn_type"] == "EXPENSE" and r["category"] == "Food"], 4):
    r["amount"] = "\u20b9" + r["amount"]

# Uncategorised expenses that the keyword rules cannot classify (they stay "Uncategorised").
# They are also added to the source ledger so monthly totals still reconcile.
mystery = [(date(2026, 3, 14), "UPI-98213 payment", 350), (date(2026, 5, 9), "Misc payment", 500),
           (date(2026, 8, 21), "Transfer to friend", 1200), (date(2026, 10, 5), "Unknown merchant", 275)]
n = len(raw)
for j, (d, desc, amt) in enumerate(mystery, start=1):
    raw.append({"txn_id": f"T{n + j:05d}", "txn_date": d.isoformat(), "description": desc,
                "category": "", "amount": f"{amt:.2f}", "payment_method": "UPI", "txn_type": "EXPENSE"})
    key = d.strftime("%Y-%m")
    truth[key] += Decimal(amt)
with open(DATA / "source_truth_monthly_totals.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["month", "net_spend"])
    for k in sorted(truth):
        w.writerow([k, f"{truth[k]:.2f}"])

for r in random.sample(raw, 5):                  # exact duplicate rows (same txn_id)
    raw.insert(random.randint(0, len(raw)), dict(r))

with open(DATA / "raw_expenses.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
    w.writeheader()
    w.writerows(raw)

with open(DATA / "budgets.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["category", "monthly_limit"])
    for k, v in BUDGETS.items():
        w.writerow([k, v])

print(f"raw rows written: {len(raw)}  (ledger rows: {len(ledger) + len(mystery)})")
