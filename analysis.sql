-- Support SLA Analytics: SQL analysis (SQLite)
-- The table `facts` is created by analysis.py / analysis.ipynb from data/raw.csv
-- after the data quality checks pass. It adds these columns:
--   sla_hours    : first-response target (High 4h, Medium 12h, Low 24h)
--   age_hours    : hours from ticket creation to the snapshot (2026-01-01)
--   sla_eligible : 1 if the ticket has been answered, or is unanswered and already past its target
--   sla_met      : 1 if the first response came within the target
--   open_ticket  : 1 if the ticket is not resolved yet

-- Query 1: First-response SLA by priority (used to cross-check the Python results)
SELECT
    priority,
    COUNT(*)                                               AS tickets,
    SUM(sla_eligible)                                      AS eligible,
    SUM(sla_met)                                           AS met,
    SUM(open_ticket)                                       AS open_tickets,
    ROUND(100.0 * SUM(sla_met) / SUM(sla_eligible), 2)     AS sla_pct
FROM facts
GROUP BY priority
ORDER BY sla_pct;

-- Query 2: Response time vs target by priority (answered tickets only)
SELECT
    priority,
    MAX(sla_hours)                                         AS target_hours,
    ROUND(AVG(first_response_hours), 2)                    AS avg_response_hours,
    ROUND(100.0 * SUM(first_response_hours <= 4) / COUNT(*), 1) AS answered_within_4h_pct
FROM facts
WHERE first_response_hours IS NOT NULL
GROUP BY priority
ORDER BY target_hours;

-- Query 3: Open ticket backlog by age
SELECT
    CASE
        WHEN age_hours <= 24  THEN '1. 0-24h'
        WHEN age_hours <= 72  THEN '2. 1-3 days'
        WHEN age_hours <= 168 THEN '3. 3-7 days'
        ELSE                       '4. Over 7 days'
    END                                                    AS age_band,
    COUNT(*)                                               AS open_tickets,
    ROUND(AVG(age_hours), 1)                               AS avg_age_hours
FROM facts
WHERE open_ticket = 1
GROUP BY age_band
ORDER BY age_band;
