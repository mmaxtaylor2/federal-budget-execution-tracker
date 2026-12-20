# Federal Budget Execution Tracker: Department of Justice

**Skills:** Python (pandas) · REST API (USAspending.gov) · Power BI (DAX) · budget execution · data reconciliation

**Keywords:** Federal budget execution · Obligations and outlays · Data reconciliation · Appropriations · Variance reporting

I wanted to see how much of the Department of Justice's money actually gets obligated, when, and which accounts lag behind. So I pulled 10 years of public USAspending.gov data (FY2017-FY2026, 47 federal accounts), checked that the account detail ties to the agency total to the cent, and built a dashboard that can be rerun each month.

![Budget execution](powerbi/screenshots/1_budget_execution.png)

**What I found**
- DOJ had $85.7B available in FY2026 but obligated $57.8B, leaving $27.8B (32.5%) unobligated. That share was 15-22% in FY2020-24 and 32-37% in FY2025-26.
- September has been the biggest single month every year since FY2022 (the first year with monthly data). In FY2026 it obligated $8.4B, about 1.9x a typical month.
- Six accounts are building unpaid balances: about $1.2B obligated but not yet paid in FY2026. The largest are the new One Big Beautiful Bill Act Sec. 100054 account and BOP Buildings and Facilities.
- Grant and construction accounts show the opposite: payments run ahead of new obligations as older awards are paid down.

![Year-end surge](powerbi/screenshots/2_year_end_surge.png)

![Account balances](powerbi/screenshots/3_account_balances.png)

The dashboard pages are previews drawn from the same data and measures as the Power BI report in [`powerbi/`](powerbi/).

**Run it:** `pip install -r requirements.txt`, then `python src/build_tables.py` (prints the reconciliation check) and `python src/charts.py`. Raw API responses are in `data/raw/`; changing the agency code `015` (for example to `097` for DoD) points it at another agency. For Power BI, open the `.pbip` in `powerbi/` and refresh.

**Notes:** Some unobligated money legally carries over (fee accounts, trust funds, multi-year construction), so a high share is a signal to review, not proof of waste. "Outlays minus obligations" shows which way an account is moving, not an exact unpaid balance. Monthly views start in FY2022 because earlier years are quarterly.

## Pipeline

```mermaid
flowchart LR
    A["USAspending API<br/>agency totals"] --> C["build_tables.py"]
    B["USAspending API<br/>47 federal accounts"] --> C
    C --> D{"Accounts tie to<br/>agency total?"}
    D -->|"$0 difference"| E["Annual + monthly tables"]
    D --> F["Account flags<br/>building vs. paying down"]
    E --> G["Charts"]
    F --> G
    E --> H["Power BI<br/>3 pages, 17 measures"]
    F --> H
```

Source: USAspending.gov, U.S. Department of the Treasury. The data is public domain.
