# %% [markdown]
# # Support SLA Analytics
#
# **Business question:** Is the support team meeting its first-response targets, and where is it falling behind?
#
# This analysis looks at 3,500 support tickets created in December 2025, measured at a snapshot on 1 January 2026.
# First-response targets (SLA): **High = 4 hours, Medium = 12 hours, Low = 24 hours**.
#
# Run this file from the project folder: `python analysis.py`
# The notebook `analysis.ipynb` contains the same code with saved outputs.

# %%
from pathlib import Path
import base64
import html
import json
import sqlite3

import matplotlib
matplotlib.use("Agg")  # save charts to files without needing a screen
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
DATA = BASE / "data" / "raw.csv"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
assert DATA.exists(), "Run this from the project folder (data/raw.csv not found)"

pd.set_option("display.width", 120)
pd.set_option("display.max_columns", 20)
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})

SNAPSHOT = pd.Timestamp("2026-01-01")
SLA_TARGETS = {"High": 4, "Medium": 12, "Low": 24}
PRIORITIES = ["High", "Medium", "Low"]
COLORS = {"High": "#c2554b", "Medium": "#e0a23b", "Low": "#3a9d7a"}

df = pd.read_csv(DATA, parse_dates=["date"])
print("Rows and columns:", df.shape)
print(df.head().to_string(index=False))

# %% [markdown]
# ## 1. Data quality checks
# Missing values are expected here, and each one has a business meaning:
# - `first_response_hours` is empty when the ticket has **not been answered yet**
# - `resolution_hours` is empty when the ticket is **still open**
# - `csat` is empty when the customer **didn't fill in the survey** (it's optional)

# %%
quality = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "missing": df.isna().sum(),
    "unique_values": df.nunique(),
})
print(quality.to_string())
quality.to_csv(OUT / "data_quality.csv")
print("\nExact duplicate rows:", df.duplicated().sum())

assert df.ticket_id.is_unique, "Ticket IDs must be unique"
assert set(df.priority) == set(PRIORITIES), "Unexpected priority values"
assert (df.date < SNAPSHOT).all(), "Tickets must be created before the snapshot"
assert (df.first_response_hours.dropna() >= 0).all(), "Negative response time"
assert (df.resolution_hours.dropna() >= df.first_response_hours[df.resolution_hours.notna()]).all(), \
    "A ticket can't be resolved before it is first answered"
assert df.csat.dropna().between(1, 5).all(), "CSAT must be 1-5"
assert df.loc[df.csat.notna(), "resolution_hours"].notna().all(), "Only closed tickets can have CSAT"
print("All data quality checks passed.")

# %% [markdown]
# ## 2. First-response SLA by priority
# A ticket counts in the SLA calculation (**eligible**) if it has been answered, or if it is still
# unanswered **and already past its target**. Unanswered tickets that are still within target are left out,
# because they could still meet it. Overdue unanswered tickets count as misses, so they aren't hidden.

# %%
df["sla_hours"] = df.priority.map(SLA_TARGETS)
df["age_hours"] = (SNAPSHOT - df.date).dt.total_seconds() / 3600
df["sla_eligible"] = (df.first_response_hours.notna() | (df.age_hours > df.sla_hours)).astype(int)
df["sla_met"] = (df.first_response_hours <= df.sla_hours).astype(int)
df["open_ticket"] = df.resolution_hours.isna().astype(int)

summary = df.groupby("priority").agg(
    tickets=("ticket_id", "size"),
    eligible=("sla_eligible", "sum"),
    met=("sla_met", "sum"),
    open_tickets=("open_ticket", "sum"),
    median_response_hours=("first_response_hours", "median"),
    avg_csat=("csat", "mean"),
).loc[PRIORITIES]
summary["target_hours"] = pd.Series(SLA_TARGETS)
summary["sla_pct"] = 100 * summary.met / summary.eligible
summary = summary.round(2)
print(summary.to_string())

closed = df.resolution_hours.notna()
metrics = {
    "Total tickets": int(len(df)),
    "First-response SLA met (%)": round(float(100 * df.sla_met.sum() / df.sla_eligible.sum()), 2),
    "Median first response (hours)": round(float(df.first_response_hours.median()), 2),
    "Open tickets": int(df.open_ticket.sum()),
    "Average CSAT (1-5)": round(float(df.csat.mean()), 2),
    "CSAT survey response rate (%)": round(float(100 * df.csat.notna().sum() / closed.sum()), 2),
}
print()
for name, value in metrics.items():
    print(f"{name}: {value:,}")

summary.to_csv(OUT / "summary.csv")
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
df.to_csv(OUT / "analysis_ready.csv", index=False)

# %% [markdown]
# ## 3. Is priority actually changing how fast tickets are answered?

# %%
response = df.dropna(subset=["first_response_hours"]).groupby("priority").first_response_hours
speed = pd.DataFrame({
    "target_hours": pd.Series(SLA_TARGETS),
    "median_hours": response.median(),
    "p90_hours": response.quantile(0.9),
    "within_4h_pct": 100 * df.dropna(subset=["first_response_hours"]).assign(f=lambda d: d.first_response_hours <= 4).groupby("priority").f.mean(),
}).loc[PRIORITIES].round(1)
print(speed.to_string())
print("\nIf priority worked, High tickets would be answered much faster than Low ones. The medians are almost the same.")

# %% [markdown]
# ## 4. Open ticket backlog by age

# %%
open_df = df[df.open_ticket == 1].copy()
open_df["age_band"] = pd.cut(open_df.age_hours, bins=[0, 24, 72, 168, np.inf],
                             labels=["0-24h", "1-3 days", "3-7 days", "Over 7 days"], include_lowest=True)
backlog = open_df.groupby("age_band", observed=False).agg(open_tickets=("ticket_id", "size"), avg_age_hours=("age_hours", "mean")).round(1)
assert backlog.open_tickets.sum() == df.open_ticket.sum()
print(backlog.to_string())
backlog.to_csv(OUT / "detail.csv")
open_df.drop(columns="age_band").sort_values("age_hours", ascending=False).to_csv(OUT / "open_ticket_aging.csv", index=False)
old_backlog = int(backlog.loc[["3-7 days", "Over 7 days"], "open_tickets"].sum())
print(f"\nOpen tickets older than 3 days: {old_backlog} of {len(open_df)}")

# %% [markdown]
# ## 5. Does meeting the SLA change customer satisfaction?

# %%
rated = df.dropna(subset=["csat", "first_response_hours"])
csat_by_sla = rated.groupby(rated.sla_met.map({1: "SLA met", 0: "SLA missed"})).csat.agg(["mean", "count"]).round(2)
print(csat_by_sla.to_string())
print("\nCSAT distribution:\n", df.csat.value_counts().sort_index().to_string(), sep="")

# %% [markdown]
# ## 6. SQL cross-check
# Load the prepared data into SQLite, run `analysis.sql`, and confirm SQL and Python give the same numbers.

# %%
queries = [q.strip() for q in (BASE / "analysis.sql").read_text().split(";") if "SELECT" in q.upper()]
with sqlite3.connect(":memory:") as conn:
    df.assign(date=df.date.dt.strftime("%Y-%m-%d %H:%M:%S")).to_sql("facts", conn, index=False)
    sql_sla, sql_speed, sql_backlog = [pd.read_sql_query(q, conn) for q in queries]

print("Query 1: SLA by priority\n", sql_sla.to_string(index=False), sep="")
print("\nQuery 2: Response time vs target\n", sql_speed.to_string(index=False), sep="")
print("\nQuery 3: Backlog by age\n", sql_backlog.to_string(index=False), sep="")
sql_sla.to_csv(OUT / "sql_results.csv", index=False)

chk = sql_sla.set_index("priority").join(summary, lsuffix="_sql", rsuffix="_python")
for col in ["tickets", "eligible", "met", "open_tickets", "sla_pct"]:
    assert np.allclose(chk[col + "_sql"], chk[col + "_python"], atol=0.01), f"Mismatch in {col}"
assert np.allclose(sql_speed.set_index("priority").answered_within_4h_pct.loc[PRIORITIES], speed.within_4h_pct, atol=0.05)
assert list(sql_backlog.open_tickets) == list(backlog.open_tickets)
print("\nSQL and Python results match for SLA, response times and backlog.")

# %% [markdown]
# ## 7. Charts

# %%
# Chart 1: SLA met % by priority
fig, ax = plt.subplots(figsize=(9, 4.6))
bars = ax.bar([f"{p}\n(target {SLA_TARGETS[p]}h)" for p in PRIORITIES], summary.sla_pct, color=[COLORS[p] for p in PRIORITIES])
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in summary.sla_pct], padding=3)
ax.axhline(metrics["First-response SLA met (%)"], color="#555", linestyle="--", linewidth=1,
           label=f"Overall: {metrics['First-response SLA met (%)']:.1f}%")
ax.set_ylim(0, 105)
ax.set_ylabel("Tickets answered within target (%)")
ax.set_title("First-response SLA met, by priority", loc="left", fontweight="bold")
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(OUT / "overview.png", bbox_inches="tight")
plt.close(fig)

# Chart 2: median response time vs target
fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(len(PRIORITIES))
ax.barh(y, speed.median_hours, color=[COLORS[p] for p in PRIORITIES], height=0.45)
for yi, (m, t) in enumerate(zip(speed.median_hours, speed.target_hours)):
    ax.plot([t, t], [yi - 0.38, yi + 0.38], color="black", linewidth=2.5)
    ax.text(t, yi - 0.44, f"target {t}h", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.text(m + 0.3, yi, f"{m:.1f}h", va="center", fontsize=9)
ax.set_yticks(y, PRIORITIES)
ax.set_ylim(len(PRIORITIES) - 0.4, -0.75)
ax.set_xlim(0, 27)
ax.set_xlabel("Hours to first response (bar = median, black line = SLA target)")
ax.set_title("Every priority gets answered in about 6 hours", loc="left", fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "response_vs_target.png", bbox_inches="tight")
plt.close(fig)

# Chart 3: backlog aging
fig, ax = plt.subplots(figsize=(9, 4.6))
bcolors = ["#9fb7c4", "#5f8ea3", "#1f6f8b", "#172c3b"]
bars = ax.bar(backlog.index.astype(str), backlog.open_tickets, color=bcolors)
ax.bar_label(bars, padding=3)
ax.set_ylabel("Open tickets")
ax.set_xlabel("Ticket age at snapshot (1 Jan 2026)")
ax.set_title(f"Open ticket backlog by age ({len(open_df)} open tickets)", loc="left", fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "detail.png", bbox_inches="tight")
plt.close(fig)
print("Saved charts: overview.png, response_vs_target.png, detail.png")

# %% [markdown]
# ## 8. Key insights and recommendation

# %%
h, l = summary.loc["High"], summary.loc["Low"]
insights = [
    f"Overall, {metrics['First-response SLA met (%)']:.1f}% of tickets got a first response within target.",
    f"High-priority tickets do worst: only {h.sla_pct:.1f}% meet their 4-hour target, compared with "
    f"{summary.loc['Medium', 'sla_pct']:.1f}% of Medium (12h target) and {l.sla_pct:.1f}% of Low (24h target).",
    f"Priority isn't changing how fast tickets are answered. The median first response is {speed.loc['High', 'median_hours']:.1f}h "
    f"for High and {speed.loc['Low', 'median_hours']:.1f}h for Low, so urgent tickets wait in the same queue as everything else.",
    f"{metrics['Open tickets']} tickets ({100 * metrics['Open tickets'] / metrics['Total tickets']:.1f}%) were still open at the snapshot, "
    f"and {old_backlog} of them were more than 3 days old.",
    f"Customer satisfaction is middling, at {metrics['Average CSAT (1-5)']:.2f} out of 5, and only "
    f"{metrics['CSAT survey response rate (%)']:.0f}% of closed tickets got a survey response. "
    "CSAT was about the same whether or not the SLA was met, so response speed alone doesn't explain it.",
]
recommendation = (
    "Fix triage first: route High-priority tickets to a separate, faster queue (or a dedicated agent per shift) so they are "
    "answered within 4 hours. Then work through the backlog oldest first, and add a short follow-up question to the CSAT survey to find out what is driving low scores."
)
for i, t in enumerate(insights, 1):
    print(f"{i}. {t}")
print("\nRecommendation:", recommendation)
(OUT / "recommendation.txt").write_text("\n".join(insights) + "\n\nRecommendation: " + recommendation + "\n")

# %% [markdown]
# ## 9. Offline HTML dashboard
# A single file that opens in any browser, with no internet connection needed.

# %%
def img(name):
    return base64.b64encode((OUT / name).read_bytes()).decode()

cards_data = [
    ("Total tickets", f"{metrics['Total tickets']:,}"),
    ("SLA met", f"{metrics['First-response SLA met (%)']:.1f}%"),
    ("Median first response", f"{metrics['Median first response (hours)']:.1f}h"),
    ("Open tickets", f"{metrics['Open tickets']:,}"),
    ("Average CSAT", f"{metrics['Average CSAT (1-5)']:.2f} <small>/ 5</small>"),
]
cards = "".join(f"<article><span>{a}</span><strong>{b}</strong></article>" for a, b in cards_data)
pr_table = summary[["target_hours", "tickets", "eligible", "met", "sla_pct", "median_response_hours", "open_tickets", "avg_csat"]].rename(columns={
    "target_hours": "Target (h)", "tickets": "Tickets", "eligible": "SLA eligible", "met": "SLA met", "sla_pct": "SLA met (%)",
    "median_response_hours": "Median response (h)", "open_tickets": "Open", "avg_csat": "Avg CSAT"}).rename_axis("Priority").reset_index()
bl_table = backlog.rename(columns={"open_tickets": "Open tickets", "avg_age_hours": "Average age (h)"}).rename_axis("Age").reset_index()
fmt = lambda v: f"{v:,.2f}"
insight_items = "".join(f"<li>{html.escape(t)}</li>" for t in insights)

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Support SLA Analytics</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f3f5f7;color:#172c3b}}
main{{max-width:1100px;margin:auto;padding:32px 16px}}
header{{border-bottom:3px solid #1f6f8b;margin-bottom:24px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}}
article{{background:#fff;padding:16px;border:1px solid #d7e0e5;border-radius:8px}}
article span{{color:#51616c;font-size:14px}} strong{{display:block;font-size:26px;margin-top:6px}}
strong small{{font-size:14px;color:#51616c;font-weight:400}}
section{{background:#fff;border:1px solid #d7e0e5;border-radius:8px;padding:20px;margin-top:20px}}
img{{max-width:100%;height:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{padding:10px;text-align:right;border-bottom:1px solid #d7e0e5}}
th:first-child,td:first-child{{text-align:left}} .scroll{{overflow-x:auto}}
.note{{color:#51616c;font-size:14px}}
</style></head><body><main>
<header><h1>Support SLA Analytics</h1>
<p>Is the support team meeting its first-response targets? &middot; 3,500 tickets, December 2025 (synthetic data)</p>
<p class="note">Targets: High 4h &middot; Medium 12h &middot; Low 24h &middot; Snapshot taken 1 January 2026</p></header>
<div class="cards">{cards}</div>
<section><h2>Key insights</h2><ol>{insight_items}</ol>
<p><b>Recommendation:</b> {html.escape(recommendation)}</p></section>
<section><img alt="SLA met by priority" src="data:image/png;base64,{img('overview.png')}"></section>
<section><img alt="Median response time vs target" src="data:image/png;base64,{img('response_vs_target.png')}"></section>
<section><img alt="Open ticket backlog by age" src="data:image/png;base64,{img('detail.png')}"></section>
<section><h2>SLA by priority</h2><div class="scroll">{pr_table.to_html(index=False, border=0, float_format=fmt)}</div></section>
<section><h2>Open ticket backlog</h2><div class="scroll">{bl_table.to_html(index=False, border=0, float_format=fmt)}</div></section>
<p class="note">Limitations: SLA is measured in calendar hours, not business hours. Resolution time is only known for closed tickets,
so it looks better than it really is. CSAT is optional, so the customers who answered may not represent everyone.</p>
<p class="note">Created by Jai Jadhav &middot; github.com/JaiJadhav16</p>
</main></body></html>"""
(OUT / "dashboard.html").write_text(page)
print("Saved outputs/dashboard.html")
