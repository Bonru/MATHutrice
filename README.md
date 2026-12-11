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
23 November: green Promotions, each followed by a `401 Invalid API Key` and an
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
| To a pull request's branch ([push](https://github.com/Bonru/MATHutrice/actions/runs/48761609493), [pull_request](https://github.com/Bonru/MATHutrice/actions/runs/48761612648)) | 2 (`push` and `pull_request`) | `architecture` and `test` in each run, 1 min each; `image` and the deploy are skipped | **4 min** |

**How I would count fewer:** a push to a pull request's branch runs the same
two checks twice. Running `push` only for the default branch would leave the
`pull_request` run, which the ruleset reads, and halve it to 2 min. The cost:
a branch with no pull request would no longer be checked.

## Where the evidence is

| Competency | Read |
|---|---|
| C1, design under a number | [`docs/design.md`](docs/design.md): the 5-minute requirement, its sources, the arithmetic, and the test that holds it |
| C2, the pipeline | [How this fork is deployed](#how-this-fork-is-deployed), and `.github/workflows/` |
| C3, errors in production | [`docs/error-ledger.md`](docs/error-ledger.md), and the PostHog screenshots in [`docs/evidence/`](docs/evidence/) |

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
