# Federal Budget Execution Tracker: Department of Justice

A repeatable review of how the Department of Justice (DOJ) turns budget authority into obligations and payments. It uses public USAspending.gov data for FY2017 to FY2026 and covers 47 federal accounts. The output is a Power BI dashboard and a set of clean tables that can be rerun each month.

![Unobligated share](assets/1_unobligated_share.png)

## Situation

DOJ had **$85.7B** in budgetary resources in FY2026 but obligated **$57.8B**. That left **$27.8B (32.5%)** unobligated.

The public data answers the basic questions, but only after a lot of manual work:
- The agency totals and the account detail come from different API endpoints.
- Monthly figures are cumulative, so you have to back them out by hand.
- Account names run 60-90 characters.

There was no quick way to see:
- whether money was being obligated on pace;
- how much piled up at year end;
- which accounts were building unpaid balances.

## Task

Build one pipeline that:
1. Pulls the agency and account data.
2. Checks that the account detail ties to the agency total.
3. Converts cumulative figures to monthly ones.
4. Flags accounts that need a closer look.

All of it feeds a dashboard a budget analyst could reuse each month.

## Action

- **Pulled** DOJ data from the USAspending API: agency totals by year and period for FY2017-2026, plus obligations and outlays for all 45-47 federal accounts in FY2025-2026. The raw responses are saved in `data/raw/`.
- **Reconciled** the account rows to the agency totals. Both years tie to the cent: $50.454B in FY2025 and $57.811B in FY2026. The dashboard shows this check as a $0 card.
- **Rebuilt monthly obligations** from the cumulative period figures. Period 2 covers October and November together, so it is labeled "Oct-Nov."
- **Gave every account a short, unique name** (for example, "BOP Buildings and Facilities").
- **Flagged each account with a simple rule:**
  - **Unpaid balance building:** obligations are more than 1.25x outlays.
  - **Paying down older awards:** outlays are more than 1.10x obligations.
  - Accounts under $25M are left out of the flags.
- **Built a 3-page Power BI report:** Budget Execution, Year-End Spending and Account Balances. It has 17 DAX measures.

## Results

**1. More money is going unobligated.**
- 32-37% of available money was unobligated in FY2025-26, compared with 15-22% in FY2020-24.
- Unobligated dollars nearly doubled: $15.1B in FY2024, $29.0B in FY2025, $27.8B in FY2026.

**2. Spending surges at year end.**

![Year-end surge](assets/2_year_end_surge.png)

- September was the largest single month in every year from FY2022 to FY2026.
- In FY2026, September alone obligated **$8.4B**, about 1.9x the $4.4B in a typical month (December to August).
- 30-34% of each year's obligations land in the fourth quarter (July-September).

**3. A short list of accounts to review.**

![Account flags](assets/3_account_flags.png)

- Six accounts are building unpaid balances. Their obligations exceeded outlays by about **$1.2B** in FY2026.
- The two largest:
  - **One Big Beautiful Bill Act Sec. 100054:** a new account with $1.39B obligated and $0.93B paid out.
  - **BOP Buildings and Facilities:** $680M obligated, up from $138M in FY2025, with $264M paid out.
- Grant and construction accounts show the opposite pattern. Payments run ahead of new obligations as older awards get paid down. For example:
  - OJP Violence Against Women Programs
  - OJP COPS
  - FBI Construction
- The biggest jumps in obligations from FY2025 to FY2026:

| Account | Change in obligations |
|---|---|
| Radiation Exposure Compensation payment | +$1.8B |
| One Big Beautiful Bill Act Sec. 100054 (new) | +$1.4B |
| Assets Forfeiture Fund | +$1.1B |
| Victims of State Sponsored Terrorism Fund | +$1.0B |

## How to read the numbers

- **Not all unobligated money is unused money.** Some DOJ accounts, such as fee accounts, trust funds and multi-year construction money, legally carry their balances into the next year. A high unobligated share is a signal to look closer, not proof of waste.
- **"Outlays minus obligations" is a proxy, not an exact unpaid balance.** A year's outlays include payments on obligations made in earlier years. The account-level balance endpoints were not available, so the flag shows the direction each account is moving.
- **Earlier years are quarterly.** FY2017-2021 only report quarterly, so the monthly views start in FY2022.

## Run it

```bash
pip install -r requirements.txt
python src/build_tables.py   # raw JSON -> data/*.csv, prints the reconciliation check
python src/charts.py         # README charts -> assets/
```

To refresh the raw data, request these two endpoints:
- `https://api.usaspending.gov/api/v2/agency/015/budgetary_resources/`
- `https://api.usaspending.gov/api/v2/agency/015/federal_account/?fiscal_year=2026`

Save the responses in `data/raw/`. Changing `015` to another agency code (for example `097` for DoD or `075` for HHS) points the pipeline at that agency.

**Power BI:** open `powerbi/DOJ Budget Execution.pbip`. If the files are somewhere other than the path in the project, update the `DataFolder` parameter under Transform data > Manage parameters to point at the `data` folder, then refresh.

## Files

| Path | What it is |
|---|---|
| `data/raw/` | API responses as pulled on 2026-12-19 |
| `data/annual_execution.csv` | Resources, obligations, outlays and unobligated share by year |
| `data/monthly_obligations.csv` | Monthly and cumulative obligations, FY2022-2026 |
| `data/account_execution.csv` | 47 accounts by year, with short names and flags |
| `data/account_change.csv` | FY2025 vs FY2026 obligations by account |
| `src/build_tables.py` | Cleaning, reconciliation and flag rules |
| `src/charts.py` | README charts |
| `powerbi/` | Power BI project (PBIP: semantic model and report) |

Source: USAspending.gov, U.S. Department of the Treasury. The data is public domain.
