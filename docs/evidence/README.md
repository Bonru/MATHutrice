# Evidence that lives behind a login

The Reading Day cannot sign in to my PostHog project or to Fork production, so
what they show is kept here, as screenshots and exports. Each file is named by
the day it was taken, and says what it proves.

| File | Taken | What it shows | Competency |
|---|---|---|---|
| [`2026-11-23-own-exception-on-staging.png`](2026-11-23-own-exception-on-staging.png) | 23 November 2026 | PostHog SQL: my own `RuntimeError`, raised by the temporary `/lab3/boom` route on Fork staging, arrived with my email and `environment = staging` (Lab 3, step 5) | C3 |
| [`2026-12-18-ruleset-default-branch.png`](2026-12-18-ruleset-default-branch.png) | 18 December 2026 | The ruleset [27734048](https://github.com/Bonru/MATHutrice/rules/27734048), active on the default branch, requires `architecture` and `test` | C2.c |

The rows of the saved query `Production errors by issue, with users reached`
are copied, every column, into each entry of the
[Error Ledger](../error-ledger.md): that is its export.
