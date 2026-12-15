# ER / Star-Schema Diagram

`EXPENSE` is the fact table; `CATEGORY`, `PAYMENT_METHOD` and the date (derived from `txn_date`) are dimensions. `BUDGET` holds one monthly limit per category.

```mermaid
erDiagram
    CATEGORY ||--o{ EXPENSE : "classifies"
    PAYMENT_METHOD ||--o{ EXPENSE : "paid by"
    CATEGORY ||--o| BUDGET : "has limit"
    CATEGORY ||--o{ BUDGET_ALERT : "breached in"

    CATEGORY {
        number category_id PK
        varchar2 category_name UK
    }
    PAYMENT_METHOD {
        number method_id PK
        varchar2 method_name UK
    }
    BUDGET {
        number category_id PK, FK
        number monthly_limit
    }
    EXPENSE {
        varchar2 txn_id PK
        date txn_date
        varchar2 description
        number category_id FK
        number method_id FK
        varchar2 txn_type "EXPENSE or REFUND"
        number amount
        number signed_amount "refund is negative"
        number is_month_end
        varchar2 category_source
    }
    BUDGET_ALERT {
        number alert_id PK
        date alert_month
        number category_id FK
        number net_spend
        number monthly_limit
        number over_by
        timestamp created_at
    }
```
Paste the code block into https://mermaid.live to export a PNG for your report. GitHub renders it automatically.
