"""README charts, built from the tables in data/."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D, A = ROOT / "data", ROOT / "assets"
A.mkdir(exist_ok=True)
NAVY, GREY, RED, GOLD = "#112E51", "#AEB8C4", "#B5121B", "#C99700"
plt.rcParams.update({"font.size": 16, "axes.titlesize": 19, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(A / name, dpi=150)
    plt.close(fig)


# 1. Budget authority used vs left over
a = pd.read_csv(D / "annual_execution.csv")
fig, ax = plt.subplots(figsize=(13, 6.5))
x = a.fiscal_year.astype(str)
ax.bar(x, a.obligated / 1e9, color=NAVY, label="Obligated")
ax.bar(x, a.unobligated / 1e9, bottom=a.obligated / 1e9, color=GREY, label="Not obligated")
for xi, (u, s, top) in enumerate(zip(a.unobligated, a.unobligated_share, a.budgetary_resources)):
    ax.text(xi, top / 1e9 + 1, f"{s:.0%}", ha="center", fontsize=14, color=RED if s > 0.3 else "#333")
ax.set_ylabel("$ billions")
ax.set_title("DOJ left 32-37% of its money unobligated in FY2025-26, up from 15-22% in FY2020-24")
ax.legend(loc="upper left", frameon=False)
ax.set_ylim(0, 95)
save(fig, "1_unobligated_share.png")

# 2. Year-end surge
m = pd.read_csv(D / "monthly_obligations.csv")
fy = m[m.fiscal_year == 2026].copy()
fy.loc[fy.period == 2, "month"] = "Oct-Nov"
fig, ax = plt.subplots(figsize=(13, 6.5))
colors = [RED if p == 12 else NAVY for p in fy.period]
ax.bar(fy.month, fy.monthly_obligated / 1e9, color=colors)
typical = fy[fy.period.between(3, 11)].monthly_obligated.mean() / 1e9
ax.axhline(typical, color=GOLD, lw=2.5, ls="--")
ax.text(6.5, 8.9, f"Typical month (Dec-Aug): ${typical:.1f}B", color=GOLD, fontsize=14, fontweight="bold")
for i, v in enumerate(fy.monthly_obligated / 1e9):
    ax.text(i, v + 0.15, f"{v:.1f}", ha="center", fontsize=13)
ax.set_ylabel("$ billions obligated")
ax.set_title("FY2026: September alone obligated $8.4B, about 1.9x a typical month")
save(fig, "2_year_end_surge.png")

# 3. Accounts where outlays and obligations diverge
acc = pd.read_csv(D / "account_execution.csv")
f = acc[(acc.fiscal_year == 2026) & acc.balance_flag.isin(["Paying down older awards", "Unpaid balance building"])]
f = f.sort_values("outlay_minus_obligation")
fig, ax = plt.subplots(figsize=(13, 7.5))
ax.barh(f.account, f.outlay_minus_obligation / 1e6,
        color=[RED if v < 0 else NAVY for v in f.outlay_minus_obligation])
ax.axvline(0, color="#333", lw=1)
ax.set_xlabel("Outlays minus obligations, FY2026 ($ millions)")
fig.suptitle("FY2026: unpaid balances building (red) vs. being paid down (navy)", fontsize=19, fontweight="bold")
ax.tick_params(axis="y", labelsize=14)
save(fig, "3_account_flags.png")
print("charts saved")
