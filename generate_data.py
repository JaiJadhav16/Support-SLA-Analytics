"""Create the synthetic support ticket dataset in data/raw.csv.

Each row is one ticket created in December 2025. Times are measured at a snapshot on
1 January 2026, so tickets that weren't answered or resolved by then have empty values.
The random seed keeps the data the same every time the script runs.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 202609
N_TICKETS = 3500
SNAPSHOT = pd.Timestamp("2026-01-01")

rng = np.random.default_rng(SEED)
hours = pd.date_range("2025-12-01", "2025-12-31 23:00", freq="h")
created = pd.to_datetime(rng.choice(hours, N_TICKETS))
priority = rng.choice(["High", "Medium", "Low"], N_TICKETS, p=[0.2, 0.5, 0.3])
response = rng.exponential(9, N_TICKETS).round(2)               # hours to first reply
duration = response + rng.exponential(70, N_TICKETS)           # hours to resolution

age = (SNAPSHOT - created).total_seconds() / 3600               # ticket age at snapshot
resolved = duration <= age
response = np.where(response <= age, response, np.nan)          # not answered yet -> empty
answered_survey = resolved & (rng.random(N_TICKETS) < 0.55)     # about 55% of closed tickets
scores = rng.integers(1, 6, N_TICKETS)

df = pd.DataFrame({
    "ticket_id": np.arange(N_TICKETS) + 1,
    "date": created,
    "priority": priority,
    "first_response_hours": response,
    "resolution_hours": np.where(resolved, duration, np.nan),
    "csat": np.where(answered_survey, scores, np.nan),
})

if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "data" / "raw.csv"
    df.to_csv(out, index=False)
    print("Generated", len(df), "rows in", out)
