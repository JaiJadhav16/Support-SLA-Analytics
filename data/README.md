# Dataset dictionary

**Source:** Synthetic dataset created by `generate_data.py` (random seed 202609). It contains no real company or personal data.

**Rows:** 3,500, one row per support ticket created in December 2025. All times are measured at a snapshot on **1 January 2026**.

**First-response targets (SLA):** High = 4 hours, Medium = 12 hours, Low = 24 hours.

| Column | Type | Description | Example |
|---|---|---|---|
| `ticket_id` | integer | Unique ticket number | `1` |
| `date` | date and time | When the ticket was created | `2025-12-31 06:00:00` |
| `priority` | text | High, Medium or Low | `Low` |
| `first_response_hours` | decimal | Hours until the first reply. Empty = not answered yet | `13.35` |
| `resolution_hours` | decimal | Hours until the ticket was resolved. Empty = still open | `41.40` |
| `csat` | integer | Customer satisfaction, 1 to 5. Empty = no survey response | `3` |

## Missing values

Missing values are expected, and each one has a meaning:

| Column | Missing | Meaning |
|---|---|---|
| `first_response_hours` | 47 | Ticket not answered yet |
| `resolution_hours` | 401 | Ticket still open |
| `csat` | 1,777 | Customer didn't answer the survey, or the ticket is still open |

## Data quality

- Ticket IDs are unique and there are no duplicate rows
- No negative times, and no ticket is resolved before its first response
- CSAT is always between 1 and 5, and only closed tickets have a CSAT score

These checks run automatically at the start of `analysis.py`, and the results are saved in `outputs/data_quality.csv`.

## Note

The figures in this data were simulated for practice and shouldn't be treated as facts about any real business.
