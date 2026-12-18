# MATHutrice

An LLM-based tutor that helps EPF first-year students practise mathematical
tools. A student signs in, picks a **notion** (trigonometry, logarithms,
polynomials…), and works through **competences** with generated exercises —
multiple choice, open answer, and step by step. Answers are corrected by the
**LLM endpoint**, scores are stored per competence, and the tutor recommends
the notions a student is weakest on. A free chat is available alongside the
exercises. Teachers and admins get their own pages, including PDF upload.

The vocabulary this project uses — *notion*, *competence*, **connexion de
développement**, **LLM endpoint** — is defined in [`GLOSSARY.md`](GLOSSARY.md).
Decisions that shaped the code are in [`docs/adr/`](docs/adr/).

## Run it locally

Requires **Python 3.14** (the exact version is in `.python-version`) and
[uv](https://docs.astral.sh/uv/), which installs that Python and the locked
dependency versions from `uv.lock`.

```sh
uv sync
. .venv/bin/activate
cp .env.example .env
```

Then set `LLM_API_KEY` in `.env` to the key for your LLM endpoint. Everything
else in `.env.example` has a working default for a local run. Start the
application from the repository root:

```sh
uvicorn mathutrice.app:app --port 8000
```

It listens on <http://localhost:8000/>.

On the first start the tables are created and the reference data is inserted:
the notions and competences of `referentiel.py`, and one demonstration account
per role:

| Email | Role |
| --- | --- |
| `eleve@epf.fr` | Student |
| `enseignant@epf.fr` | Teacher |
| `admin@epf.fr` | Admin |

Only rows that are missing get inserted, so nothing is written when the data is
already there and restarting is safe. Only `@epf.fr` and `@epfedu.fr` addresses
may sign in.

To check that a fresh clone actually works, follow
[`docs/smoke-test.md`](docs/smoke-test.md).

## How this fork is deployed

The service is one process, `uvicorn mathutrice.app:app`; the job that deletes
old conversations runs inside it. It runs from the image the `Dockerfile`
builds, on two Azure App Service apps: Fork staging and Fork production.

- **Staging, on green.** `.github/workflows/ci.yml` checks every push and pull
  request (`architecture`, `test`). For a push to the default branch whose
  checks passed, it builds one image tagged with the commit, pushes it to
  `ghcr.io/bonru/mathutrice`, and deploys it to staging. Nothing is deployed
  from a pull request, a red run, or a laptop.
- **Production, by Promotion.** `.github/workflows/promote.yml`, started by hand
  from the Actions tab, takes the newest run of the default branch whose staging
  deploy passed, skipping the others, and deploys that same image to
  production. It builds nothing.
- **Settings.** `.github/workflows/deploy.yml` writes each app's settings at
  every deploy. Secrets (`DEV_LOGIN_KEY`, `SESSION_SECRET`, `LLM_API_KEY`, and
  production's `LLM_BASE_URL`) come from the `staging` and `production` GitHub
  Environments; everything else is written in the workflow. The deploy waits
  until `/version` answers with the deployed commit, and fails otherwise.

### What the pipeline does not catch

**A wrong secret.** The deploy waits for `/version`, which answers without
calling the LLM. So a deploy is green even when `LLM_API_KEY` or
`LLM_BASE_URL` is wrong, and every LLM call then fails. It happened on
23 November: green Promotions, then a `401 Invalid API Key` and an
`UnsupportedProtocol` in Fork production
([Error Ledger, Entry 1](docs/error-ledger.md)). No job could have gone red:
`architecture` reads imports, and `test` runs with a fake LLM.

**The check that would catch it:** at the deploy's level, not a unit test.
After the app answers `/version`, make one real LLM call through the deployed
app, signed in with the environment's own key, and fail the deploy unless it
answers `200`.

### What one push costs

The fork is public, so GitHub runs its jobs for free. On a private repository,
GitHub would count each job rounded up to the whole minute. From the runs of
11 December 2026:

| Push | Runs | Jobs, real time → counted | Counted |
|---|---|---|---|
| To the default branch ([run 48767500044](https://github.com/Bonru/MATHutrice/actions/runs/48767500044)) | 1 (`push`) | `architecture` 11 s → 1 min, `test` 17 s → 1 min, `image` 42 s → 1 min, `deploy-staging` 2 min 1 s → 3 min | **6 min** |
| To a pull request's branch ([push](https://github.com/Bonru/MATHutrice/actions/runs/48761609493), [pull_request](https://github.com/Bonru/MATHutrice/actions/runs/48761612648)) | 2 (`push` and `pull_request`) | in each run, `architecture` 12 s and 9 s → 1 min, `test` 13 s and 14 s → 1 min, `image` 38 s → 1 min (it builds the image without pushing it); the deploy is skipped | **6 min** (3 + 3) |

**How I would count fewer:** a push to a pull request's branch runs the same
three jobs twice. Running `push` only for the default branch would leave the
`pull_request` run, which the ruleset reads, and halve it to 3 min. The cost:
a branch with no pull request would no longer be checked.

## Where the evidence is

One row per point of the Course's grid. Every link opens on the default
branch, `course-2026-fallback-clean-bench`.

**C1, design under a number:** [`docs/design.md`](docs/design.md).

| Point | Evidence |
|---|---|
| C1.a The number comes before the design | [Requirements](docs/design.md#requirements): "a student waits at most 5 min for an evaluation test", written before `DeadlineClient` |
| C1.b Where the number comes from | [Assumptions](docs/design.md#assumptions) A to E, and [What the code decides](docs/design.md#what-the-code-decides), with files and lines |
| C1.c The seam, by locality and leverage | [Why this seam](docs/design.md#why-this-seam): `DeadlineClient`, [`mathutrice/llm_deadline/_client.py`](mathutrice/llm_deadline/_client.py) |
| C1.d A test proves the number through the interface | [`tests/test_evaluation_deadline.py`](tests/test_evaluation_deadline.py): fake LLM and fake clock passed in; red, then green, in [#2](https://github.com/Bonru/MATHutrice/pull/2) |
| C1.e Where the design stops holding | [Where the design stops holding](docs/design.md#where-the-design-stops-holding): the queue, the 504 the student reads, the retries left out |

**C2, the pipeline:** [How this fork is deployed](#how-this-fork-is-deployed), and [`.github/workflows/`](.github/workflows/).

| Point | Evidence |
|---|---|
| C2.a The Architecture Check's two rules | [`tach.toml`](tach.toml); [#1](https://github.com/Bonru/MATHutrice/pull/1), a private import it turned red |
| C2.b A job counts once it went red | [#15](https://github.com/Bonru/MATHutrice/pull/15): the deadline raised to 10 minutes, `test` [red](https://github.com/Bonru/MATHutrice/actions/runs/50416461598/job/155555628382) on `assert 600 == (5 * 60)`, then the fix in the same pull request, `test` [green](https://github.com/Bonru/MATHutrice/actions/runs/50416627284) |
| C2.c The ruleset stops a red pull request | [The ruleset](https://github.com/Bonru/MATHutrice/rules/27734048) ([screenshot](docs/evidence/2026-12-18-ruleset-default-branch.png)) is active on the default branch and requires `architecture` and `test`; [#3](https://github.com/Bonru/MATHutrice/pull/3) stayed red and unmerged |
| C2.d Only what passed is deployed | [`ci.yml`](.github/workflows/ci.yml): `image` and `deploy-staging` need both checks; one image, tagged with its commit |
| C2.e The Promotion | [`promote.yml`](.github/workflows/promote.yml); [run 45160964305](https://github.com/Bonru/MATHutrice/actions/runs/45160964305) |
| C2.f What the pipeline does not catch | [What the pipeline does not catch](#what-the-pipeline-does-not-catch): a wrong secret |
| C2.g What one push costs | [What one push costs](#what-one-push-costs): 6 min for each kind of push, and how to halve the pull request's |

**C3, errors in production:** [`docs/error-ledger.md`](docs/error-ledger.md).

| Point | Evidence |
|---|---|
| C3.a Production says what the code cannot | Ledger, Entry 1: a `401` and an `UnsupportedProtocol`, from secrets no line of code shows |
| C3.b The user an error reached | [`mathutrice/observability.py`](mathutrice/observability.py) sends the errors; the signed-in email on each request: [`posthog_context`, `app.py` lines 194 to 203](https://github.com/Bonru/MATHutrice/blob/87d8bbda7ce94e7201ff5bf08b3f1016dbf0eb2a/mathutrice/app.py#L194-L203); the job's own name: [`CLEANUP_JOB`, `app.py` lines 65 to 74](https://github.com/Bonru/MATHutrice/blob/87d8bbda7ce94e7201ff5bf08b3f1016dbf0eb2a/mathutrice/app.py#L65-L74) |
| C3.c Rank by users reached, then by rate | [Ledger, Entry 4](docs/error-ledger.md#entry-4--19-december-2026-0029-to-0035-utc-ranked-by-users-then-by-rate): 10 requests to `POST /chat/stream`, 8 errors (80 %) and 2 errors (20 %), one user each, so the rate decided the order; rank 1 fixed in [#16](https://github.com/Bonru/MATHutrice/pull/16) |
| C3.d One left for later | Ledger, Entry 1: the `429`, its data, and what would bring it back |
| C3.e A fix proved by production's data | Ledger, Entry 1: each fix through a Promotion, then production's data after it |
| C3.f A signal that was missing | Ledger, [Entry 3](docs/error-ledger.md#entry-3--11-december-2026-a-signal-that-was-missing): the cleanup job's errors never reached Error tracking, and the change, in [#13](https://github.com/Bonru/MATHutrice/pull/13) |

PostHog sits behind a login: the saved query's rows are copied, every
column, into each entry of the Ledger, and [`docs/evidence/`](docs/evidence/)
keeps the screenshots.

## Configuration

Every variable the application reads is listed, with comments, in
`.env.example`. In short:

| Variable | Meaning |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy URL. SQLite by default; PostgreSQL where it is deployed. |
| `LLM_BASE_URL` | The OpenAI-compatible **LLM endpoint** every LLM call goes through. **Required.** |
| `LLM_MODEL` | The model served by that endpoint. **Required.** |
| `LLM_API_KEY` | The key for that endpoint. **Required.** |
| `SESSION_SECRET` | Signing key for the session cookie. **Required.** |
| `AUTH_MODE` | `entra` (the default, Microsoft Entra ID) or `dev`. |
| `DEV_LOGIN_KEY` | Optional shared key protecting the `/dev/login` page. Ignored when `AUTH_MODE=entra`. |
| `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID` | The Entra application. Needed when `AUTH_MODE=entra`. |
| `REDIRECT_URL` | Where Entra sends the user back after sign-in — this host's `/auth`. |
| `POST_LOGOUT_REDIRECT_URL` | Where Entra sends the user after sign-out — this host's `/test_login`. |

The LLM defaults in `.env.example` use the Mistral API: get a key at
<https://console.mistral.ai> (a free account works). Any other OpenAI-compatible
endpoint works by changing the three `LLM_*` variables.

No key belongs in the repository. `.env` is not committed; `.env.example` holds
names and placeholders only.

## Connexion de développement (`AUTH_MODE=dev`)

With `AUTH_MODE=dev`, the application serves `/dev/login`, where you pick an
email address and a role and are signed in as that user **with no proof of
identity**. It is what lets you run MATHutrice without Entra credentials. A red
banner shows on every application page while it is on.

**It must never reach production.** In the deployment checklist:

- `AUTH_MODE` unset or `entra`
- `SESSION_SECRET` set to a random value, not the placeholder
- `DATABASE_URL` pointing at the deployed database
- `LLM_API_KEY` supplied by the environment, never committed
- `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID`, `REDIRECT_URL` and
  `POST_LOGOUT_REDIRECT_URL` set for the real host

`DEV_LOGIN_KEY` narrows who can reach the `/dev/login` page: when it is set, the
page asks for it and refuses the sign-in without it.

**`SESSION_SECRET` is the real gate, not `DEV_LOGIN_KEY`.** The session cookie
is signed with `SESSION_SECRET`; anyone who knows its value can forge a cookie
for any user and any role, and never sees the sign-in page at all. Leaving the
placeholder from `.env.example` in place on a reachable host makes
`DEV_LOGIN_KEY` decorative.

Signing in from a script means keeping the session cookie between requests:

```sh
curl -s -c cookies.txt -X POST \
  -d 'email=eleve@epf.fr&role=student' \
  http://localhost:8000/dev/login

curl -s -b cookies.txt http://localhost:8000/
```

The first call answers `303` with a `Set-Cookie: session=…`. `role` is
`student`, `teacher` or `admin`; `name` is optional and defaults to the existing
user's name, or one derived from the address. Add `-d 'key=…'` when
`DEV_LOGIN_KEY` is set.

## Layout

```
mathutrice/            the application package
  app.py               FastAPI routes
  models.py            the SQLModel tables
  database.py          the engine and session
  referentiel.py       the notions and competences reference data
  seed.py              inserts the missing reference data at startup
  llm_client.py        the OpenAI-compatible client every LLM call goes through
  fonctions_python/    exercise generation and correction
  lacune_evaluation/   gap detection from a student's answers
  templates/, static/  the pages
  rag_documents/       PDFs uploaded by teachers (runtime data, kept out of the wheel)
docs/                  the smoke test and the ADRs
scripts/               the architecture checks
```

Package boundaries are machine-checked: a name starting with `_` cannot be
imported from outside its package, and packages may not form an import cycle.
Read [`mathutrice/README.md`](mathutrice/README.md) before adding a package or
importing across one, and run the checks with:

```sh
tach check
python scripts/check_cycles.py
```

## Licence

MIT — see [`LICENSE`](LICENSE).
