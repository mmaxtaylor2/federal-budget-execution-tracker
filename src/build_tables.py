"""Turn the raw USAspending pulls for the Department of Justice into clean tables.

Inputs  (data/raw/, saved from api.usaspending.gov on 2026-12-19)
  doj_budgetary_resources.json  agency totals FY2017-2026 + cumulative obligations by period
  doj_federal_accounts.json     obligations and outlays for each federal account, FY2025-2026

Outputs (data/)
  annual_execution.csv      one row per fiscal year
  monthly_obligations.csv   cumulative and monthly obligations, FY2022-2026
  account_execution.csv     one row per account per year, with a balance flag
  account_change.csv        FY2025 vs FY2026 obligations per account
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data"

MONTHS = ["Oct", "Oct-Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep"]
FIRST_MONTHLY_YEAR = 2022  # earlier years only report quarterly
FLAG_MIN = 25e6            # ignore accounts below $25M of activity


def annual_and_monthly():
    raw = json.loads((RAW / "doj_budgetary_resources.json").read_text())
    years, months = [], []
    for y in raw["agency_data_by_year"]:
        fy, res = y["fiscal_year"], y["agency_budgetary_resources"]
        if not res:
            continue  # FY2027 has no data yet
        obl, out = y["agency_total_obligated"], y["agency_total_outlayed"]
        years.append({
            "fiscal_year": fy,
            "budgetary_resources": res,
            "obligated": obl,
            "outlayed": out,
            "unobligated": res - obl,
            "obligation_rate": obl / res,
            "unobligated_share": (res - obl) / res,
        })
        if fy < FIRST_MONTHLY_YEAR:
            continue
        prev = 0.0
        for p in sorted(y["agency_obligation_by_period"], key=lambda r: r["period"]):
            cum = p["obligated"]
            months.append({
                "fiscal_year": fy,
                "period": p["period"],
                "month": MONTHS[p["period"] - 1],
                "cumulative_obligated": cum,
                "monthly_obligated": cum - prev,   # period 2 covers Oct + Nov
                "share_of_year": cum / obl,
            })
            prev = cum
    return pd.DataFrame(years).sort_values("fiscal_year"), pd.DataFrame(months)


def split_name(name):
    parts = [s.strip() for s in name.split(",")]
    parts = [s for s in parts if s != "Justice"]
    short = parts[0]
    component = parts[-1] if len(parts) > 1 else "Department-wide"
    if component == "Office of Justice Program":
        component = "Office of Justice Programs"
    return short, component


ABBR = {
    "Federal Bureau of Investigation": "FBI", "Federal Prison System": "BOP", "Federal Prisons": "BOP",
    "Drug Enforcement Administration": "DEA", "United States Marshals Service": "USMS",
    "Bureau of Alcohol": "ATF", "Office of Justice Programs": "OJP", "United States Attorneys": "USAO",
    "General Legal Activities": "Legal Divisions", "General Administration": "DOJ Admin",
    "Interagency Law Enforcement": "OCDETF", "Antitrust Division": "Antitrust",
    "National Security Division": "NSD", "Community Relations Service": "CRS",
    "United States Parole Commission": "Parole Comm.", "Foreign Claims Settlement Commission": "FCSC",
}


def label(name):
    """Short, unique label such as 'FBI Salaries and Expenses' or 'OJP Community Oriented Policing'."""
    parts = [s.strip() for s in name.split(",") if s.strip() != "Justice"]
    if parts[0] == "Section 100054 Activities":
        return "One Big Beautiful Bill Act Sec. 100054"
    if parts[0] == "Salaries and Expenses" and parts[1] == "Bureau of Alcohol":
        return "ATF Salaries and Expenses"
    if parts[0] == "Construction" and parts[1] == "Bureau of Alcohol":
        return "ATF Construction"
    tag = next((ABBR[p] for p in parts[1:] if p in ABBR), "")
    if parts[0] == "State and Local Law Enforcement Assistance":
        return "OJP State and Local Assistance"
    return f"{tag} {parts[0]}".strip()


OVERRIDE = {
    "015-5608": "Victims of State Sponsored Terrorism Fund",
    "015-0139": "Victims Compensation Fund",
    "015-0339": "Immigration Review (EOIR)",
    "015-0328": "Inspector General",
    "015-0401": "OJP Research, Evaluation and Statistics",
    "015-8306": "OJP Crime Victims Fund Gifts",
    "015-0409": "OJP Violence Against Women Programs",
    "015-0410": "OJP BRIDGE Immigration Fund",
    "015-0134": "Justice Information Sharing Technology",
    "015-0333": "Payment to Radiation Exposure Comp. Fund",
    "015-8116": "Radiation Exposure Comp. Trust Fund",
    "015-0323": "OCDETF Interagency Drug Enforcement",
    "015-4575": "USMS Prisoner Air Transportation Fund",
    "015-0128": "Legal Divisions Salaries and Expenses",
}


def flag(obl, out):
    if max(abs(obl), abs(out)) < FLAG_MIN or obl <= 0:
        return "Small or offsetting"
    if out > obl * 1.10:
        return "Paying down older awards"
    if obl > out * 1.25:
        return "Unpaid balance building"
    return "On pace"


def accounts():
    raw = json.loads((RAW / "doj_federal_accounts.json").read_text())
    rows = []
    for fy in ("2025", "2026"):
        for code, name, obl, out in raw[fy]:
            short, comp = split_name(name)
            lab = OVERRIDE.get(code, label(name))
            if lab == "OJP State and Local Assistance":
                lab += f" ({code[-4:]})"  # two accounts share this title
            rows.append({
                "fiscal_year": int(fy), "account_code": code, "account": lab,
                "component": comp, "full_name": name,
                "obligated": obl, "outlayed": out,
                "outlay_minus_obligation": out - obl,
                "balance_flag": flag(obl, out),
            })
    acc = pd.DataFrame(rows)
    wide = acc.pivot_table(index=["account_code"], columns="fiscal_year",
                           values="obligated", aggfunc="sum").fillna(0)
    wide.columns = [f"obligated_{c}" for c in wide.columns]
    wide = wide.reset_index().merge(
        acc.drop_duplicates("account_code", keep="last")[["account_code", "account", "component"]],
        on="account_code")
    wide["change"] = wide["obligated_2026"] - wide["obligated_2025"]
    return acc, wide.sort_values("change", ascending=False)


if __name__ == "__main__":
    annual, monthly = annual_and_monthly()
    acc, change = accounts()
    for df in (annual, monthly, acc):
        df.insert(0, "fy", "FY" + df["fiscal_year"].astype(str))
    annual.to_csv(OUT / "annual_execution.csv", index=False)
    monthly.to_csv(OUT / "monthly_obligations.csv", index=False)
    acc.to_csv(OUT / "account_execution.csv", index=False)
    change.to_csv(OUT / "account_change.csv", index=False)

    # Check: account rows add up to the agency total
    for fy in (2025, 2026):
        a = acc.loc[acc.fiscal_year == fy, "obligated"].sum()
        b = annual.loc[annual.fiscal_year == fy, "obligated"].item()
        print(f"FY{fy}: accounts ${a/1e9:,.3f}B vs agency ${b/1e9:,.3f}B")
