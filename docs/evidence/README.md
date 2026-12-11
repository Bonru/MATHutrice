# Evidence that lives behind a login

The Reading Day cannot sign in to my PostHog project or to Fork production, so
what they show is kept here, as screenshots and exports. Each file is named by
the day it was taken, and says what it proves.

| File | Taken | What it shows | Competency |
|---|---|---|---|
| [`2026-11-23-own-exception-on-staging.png`](2026-11-23-own-exception-on-staging.png) | 23 November 2026 | PostHog SQL: my own `RuntimeError`, raised by the temporary `/lab3/boom` route on Fork staging, arrived with my email and `environment = staging` (Lab 3, step 5) | C3 |

## Still to add

Screenshots from PostHog, EU region, project 360276. Only I can take them.

| File to add | Where in PostHog | What it proves | Competency |
|---|---|---|---|
| `YYYY-MM-DD-dashboard-fork-production.png` | Dashboards → `Fork production` | The saved query `Production errors by issue, with users reached`, its rows | C3 |
| `YYYY-MM-DD-error-tracking-production.png` | Error tracking, filtered on `environment = production` | Each issue, with its occurrences and users | C3 |
| `YYYY-MM-DD-own-log-line-production.png` | Logs, filtered on `production` | A line my own action wrote on Fork production, at the time I did it (Lab 3, step 6) | C3 |
