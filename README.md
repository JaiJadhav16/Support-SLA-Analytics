# Support SLA Analytics

Is the support team answering tickets on time, and where is it falling behind?

I analyzed 3,500 customer support tickets from December 2025 to check whether the team met its first-response targets (SLA) for each priority level. I also looked at the open ticket backlog and customer satisfaction (CSAT). I used Python for the analysis, SQL to cross-check the numbers, and built an offline HTML dashboard to present the results.

**First-response targets:** High priority = 4 hours · Medium = 12 hours · Low = 24 hours

![SLA met by priority](outputs/overview.png)

## Key results

| Metric | Value |
|---|---|
| Total tickets | 3,500 |
| First-response SLA met | 70.9% |
| Median first response | 6.2 hours |
| Open tickets at snapshot | 401 |
| Average CSAT | 2.98 / 5 |
| CSAT survey response rate | 56% of closed tickets |

### SLA by priority

| Priority | Target | Tickets | SLA met | Median response | Open tickets |
|---|---|---|---|---|---|
| High | 4h | 703 | **34.4%** | 6.5h | 87 |
| Medium | 12h | 1,773 | 72.8% | 6.2h | 190 |
| Low | 24h | 1,024 | 92.8% | 6.0h | 124 |

## What I found

1. **Overall, 70.9% of tickets got a first response within target.**
2. **High-priority tickets do worst.** Only 34.4% meet their 4-hour target, compared with 72.8% of Medium and 92.8% of Low tickets.
3. **Priority isn't changing how fast tickets are answered.** The median response is 6.5 hours for High and 6.0 hours for Low. Urgent tickets wait in the same queue as everything else, so the tightest target is missed most often.
4. **The backlog is building up.** 401 tickets (11.5%) were still open at the snapshot, and 151 of them were more than 3 days old.
5. **Customer satisfaction is middling** at 2.98 out of 5, and only 56% of closed tickets got a survey response. CSAT was about the same whether or not the SLA was met, so response speed alone doesn't explain it.

![Median response time vs target](outputs/response_vs_target.png)

## Recommendation

Fix triage first. Route High-priority tickets to a separate, faster queue (or a dedicated agent per shift) so they're answered within 4 hours. Then work through the backlog oldest first, and add a short follow-up question to the CSAT survey to find out what's driving low scores.

![Open ticket backlog by age](outputs/detail.png)

## How I did it

1. **Checked the data quality:** unique ticket IDs, valid priorities, no negative times, CSAT between 1 and 5, and no ticket resolved before it was first answered.
2. **Handled missing values by their meaning.** An empty response time means the ticket hasn't been answered yet. An empty resolution time means it's still open. An empty CSAT means the customer skipped the survey.
3. **Calculated SLA compliance fairly.** Unanswered tickets that are already past their target count as misses, so overdue tickets aren't hidden. Unanswered tickets still within target are left out, because they could still make it.
4. **Compared response times by priority** to check whether urgent tickets are actually handled faster.
5. **Grouped open tickets by age** to measure the backlog.
6. **Cross-checked with SQL:** ran the same calculations in SQLite (`analysis.sql`) and confirmed the SQL and Python numbers match.
7. **Built the charts and an offline HTML dashboard** with KPI cards, insights and summary tables.

### Definitions

- **SLA (service level agreement):** the maximum time allowed for the first response, based on priority
- **SLA met %** = tickets answered within target ÷ eligible tickets
- **Eligible ticket:** answered, or unanswered and already past its target
- **CSAT:** customer satisfaction score from 1 (very unhappy) to 5 (very happy)

## Dataset

- **File:** [`data/raw.csv`](data/raw.csv), 3,500 tickets created in December 2025, measured at a snapshot on 1 January 2026
- **Columns:** ticket_id, date, priority, first_response_hours, resolution_hours, csat
- **Source:** synthetic data created with [`generate_data.py`](generate_data.py), so the numbers are for practice and don't describe a real company
- Full column details are in [`data/README.md`](data/README.md)

## Project files

| File | What it contains |
|---|---|
| `analysis.ipynb` | Full analysis with code, tables and charts |
| `analysis.py` | The same analysis as a Python script |
| `analysis.sql` | SQL queries for SLA by priority, response time vs target and backlog age |
| `generate_data.py` | Script that creates the dataset |
| `outputs/dashboard.html` | Offline dashboard (download and open in a browser) |
| `outputs/summary.csv` | SLA summary by priority |
| `outputs/detail.csv` | Open ticket backlog by age |
| `outputs/open_ticket_aging.csv` | List of every open ticket, oldest first |
| `outputs/sql_results.csv` | SQL query results |
| `outputs/data_quality.csv` | Data quality check results |
| `outputs/metrics.json` | Overall KPIs |

## How to run

```bash
git clone https://github.com/JaiJadhav16/Support-SLA-Analytics.git
cd Support-SLA-Analytics
pip install -r requirements.txt
python analysis.py
```

This recreates every file in `outputs/`. To open the notebook instead, run `jupyter notebook analysis.ipynb`.

The dashboard is in `outputs/dashboard.html`. GitHub doesn't run HTML files, so download it and open it in your browser.

## Limitations

- SLA is measured in **calendar hours, not business hours**, so tickets created at night or on weekends are counted the same way.
- **Resolution time is only known for closed tickets.** The slowest tickets are still open, so average resolution time looks better than it really is.
- **CSAT is optional.** The customers who answered may not represent everyone.
- The data is synthetic, so the results show the method rather than real-world benchmarks.

## Next steps

- Build a Power BI dashboard using `outputs/analysis_ready.csv`
- Measure SLA in business hours
- Add agent or team data to see where the delays happen

## Tools

Python (Pandas, NumPy, Matplotlib), SQL (SQLite), Jupyter Notebook, HTML

---

Created by Jai Jadhav · [GitHub](https://github.com/JaiJadhav16)
