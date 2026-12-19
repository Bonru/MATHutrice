# Error Ledger — Bruno Falqueto (MATHutrice)

Every error of my Fork production, kept in the fork itself: the Error Ledger issues on EPF-MDE/MATHutrice were closed as not planned on 12 November 2026, and the fork is now the evidence project. One entry per look at production; each entry is a commit.

Fork production: `https://bonru-mathutrice-production.azurewebsites.net`, as its production signals report it.

- **PostHog project:** "Default project", EU region (project 360276).
- **Saved query:** `Production errors by issue, with users reached`, on the dashboard `Fork production`.
- **Fork:** https://github.com/Bonru/MATHutrice. Production only receives an image staging already ran, through the Promotion (`.github/workflows/promote.yml`).
- An error's rate is its errors divided by the requests to its route, over one period (Entry 4). Entry 1, written before, divides by time instead.

## Entry 1 — 23 November 2026, 11:15 UTC

The saved query's rows, every column (`types` and `message` added, `message` cut at 80 characters):

| issue | types | message | exceptions | users | first_seen | last_seen |
|---|---|---|---|---|---|---|
| 01a207e0-2c0a-7640-8f8e-b75b92a57858 | AuthenticationError | Error code: 401 - {'detail': 'Invalid API Key'} | 3 | 1 | 2026-11-23T10:07:40Z | 2026-11-23T10:39:31Z |
| 01a207c7-51a5-72c2-af97-15bd7ac25290 | APIConnectionError, UnsupportedProtocol | Connection error. / Request URL is missing an 'http://' or 'https://' protocol | 1 | 1 | 2026-11-23T09:40:29Z | 2026-11-23T09:40:29Z |
| 01a20814-1f2c-7a51-951c-93df50098b73 | RateLimitError | Error code: 429 - Rate limit exceeded | 1 | 1 | 2026-11-23T11:04:24Z | 2026-11-23T11:04:24Z |
| 01a20815-94dc-7291-88aa-befcd353969d | RateLimitError | Error code: 429 - Rate limit exceeded | 1 | 1 | 2026-11-23T11:05:57Z | 2026-11-23T11:05:57Z |

The one user is my own account, `bruno.falquetobusato@epfedu.fr`, signed in to Fork production with the production key. No simulated user had reached it yet.

### Ranking, by users reached and rate

| Rank | Error | Users | Exceptions | Rate | Blast radius |
|---|---|---|---|---|---|
| 1 | `AuthenticationError` 401 | 1 | 3 | 3 in 31 min 51 s ≈ **5.7 per hour** | every LLM call: questions, grading, chat, evaluation. No student can train while it lasts |
| 2 | `APIConnectionError` / `UnsupportedProtocol` | 1 | 1 | one occurrence, no rate | every LLM call, as for rank 1 |
| 3 | `RateLimitError` 429 (two issues, one cause) | 1 | 2 | 2 in 1 min 33 s, during one burst of tests | the LLM calls made above the account's limit, while it is exceeded |

### What caused each, and what was done

1. **`AuthenticationError` 401 — fixed.** The `LLM_API_KEY` secret of the `production` and `staging` GitHub Environments did not hold a valid Mistral key. Fix: a new Mistral key, stored in both environments, then deployed through the pipeline: staging by re-running its deploy, production by the Promotion [run 45160964305](https://github.com/Bonru/MATHutrice/actions/runs/45160964305) (10:58 UTC). **After the deploy:** no 401 since 10:39:31. At 11:06:11, a grading call from Fork production went through the gateway and answered `200 OK` (PostHog Logs, `production`).
2. **`APIConnectionError` / `UnsupportedProtocol` — fixed.** The `LLM_BASE_URL` secret of `production` did not hold the gateway URL: the client found no `https://` in it. Fix: the secret set to the URL the Instructor gave, then the Promotion [run 45149650848](https://github.com/Bonru/MATHutrice/actions/runs/45149650848) (09:43 UTC). **After the deploy:** no `APIConnectionError` since 09:40:29; the next calls reached the gateway (they failed on the key, rank 1).
3. **`RateLimitError` 429 — left for later, deliberately.** Data: 2 exceptions, 1 user, both inside 93 seconds, both caused by my own burst of test requests (a positioning test makes 11 LLM calls in a row), right after many retries while fixing ranks 1 and 2. The free Mistral plan allows 30 requests a minute (read from `x-ratelimit-limit-req-minute`, 25 September 2026). With no student traffic, it reached nobody but me, and a single grading call one minute later went through. **What would make me fix it:** a second user reached, or the rate rising during a session slot. My Design Document's numbers say it will: 30 students starting a 20-question test make 1,200 calls against 30 a minute. The fix then belongs in the LLM client seam (`mathutrice/llm_client.py`), which every call goes through.

### What I would look at first

Rank 1: the most exceptions, the highest rate, and a blast radius of every LLM feature. Its fix is deployed and confirmed by production data. Next, I watch rank 3, the one whose cause is still in place.

## Entry 2 — 8 December 2026, 14:30 UTC

**No new row.** The saved query `Production errors by issue, with users reached` (refreshed 8 December) shows the same four issues as Entry 1, all last seen on 23 November: no exception in Fork production for 15 days.

**Why no row, from the signals, not from a guess.** PostHog Logs over the last hour show no request from a user: no `POST /dev/login`, no `/session/...`, no `/chat`. Only two kinds of line arrive:

- `GET / HTTP/1.1 307` every few minutes from `169.254.x.x`: Azure's own keep-alive (Always On), redirected to the sign-in page;
- `Job "cleanup_old_conversations" … executed successfully`, once an hour: the app's scheduler.

So Fork production is up and healthy (`/version` 200 in 0.8 s, `/dev/login` 200), but nobody uses it yet: no simulated user, and so no error to rank. Nothing to fix; rank 3 (the 429) stays left for later, for the same reason as in Entry 1.

**Next look:** after the Rehearsal of 11 December, when simulated traffic is expected.

## Entry 3 — 11 December 2026: a signal that was missing

**The signal.** The cleanup job deletes old conversations once an hour, in APScheduler's thread, outside any request. Two things kept its errors out of Error tracking:

- APScheduler catches a job's exception and only logs it (`Job "cleanup_old_conversations" raised an exception`). PostHog's autocapture never sees it, so the error would reach Logs as one line, and no issue would ever appear in Error tracking, with no count and no rate.
- No user is signed in there. Even reported, the error would carry no identity of its own.

So if the job broke, old conversations would pile up, and the saved query `Production errors by issue, with users reached` would still read "no error": Fork production would look healthier than it is.

**The change.** The job now runs inside `observability.background_job("mathutrice-cleanup")`: a PostHog context of its own, which reports the exception under the job's name, then raises it again so the scheduler still logs it. In Error tracking, the job counts as one "user", `mathutrice-cleanup`, never as a person. With the PostHog settings unset, the job runs as before.

**Proof.** `tests/test_cleanup_job_signals.py` makes the job fail with a fake PostHog client and checks that the exception arrives once, under `mathutrice-cleanup`, and that it still reaches the scheduler. With signals off, the job runs as before. The job has not failed in production, so there is no production data to show yet: the next failure will appear as its own issue in Error tracking.

**Shipped through the pipeline.** Pull request [#13](https://github.com/Bonru/MATHutrice/pull/13): its checks green, then merged; staging by [run 48770736175](https://github.com/Bonru/MATHutrice/actions/runs/48770736175), production by the Promotion [run 48771846926](https://github.com/Bonru/MATHutrice/actions/runs/48771846926) (11 December, 11:18 UTC). Both apps answer `/version` with commit `a27f6a0`.

## Entry 4 — 19 December 2026, 00:29 to 00:35 UTC: ranked by users, then by rate

**Why a new look.** Entry 1 divided errors by time ("5.7 per hour"), not by requests. Its requests can no longer be counted: PostHog keeps Logs 14 days, and the oldest left are from 5 December. So I used Fork production's next traffic: signed in as `eleve@epf.fr`, I asked 10 questions in the chat, one route that calls the LLM, `POST /chat/stream`.

**The two numbers, over one period (00:29:00 to 00:35:00 UTC).** Requests are counted in PostHog Logs, from the access lines `"POST /chat/stream HTTP/1.1"`; errors in Error tracking, by issue.

| Requests to `POST /chat/stream` | answered `200` | answered `500` |
|---|---|---|
| 10 | 2 | 8 |

| issue | types | message | exceptions | users | first_seen | last_seen |
|---|---|---|---|---|---|---|
| 01a28bb7-2bea-7d92-bbb0-c6405939a938 | StatementError, AttributeError | (builtins.AttributeError) 'str' object has no attribute 'hex' [SQL: INSERT INTO message …] | 8 | 1 | 2026-12-19T00:32:45Z | 2026-12-19T00:34:10Z |
| 01a28bb4-935d-7261-9dfa-eab6ef8e0cf0 | InternalServerError | Error code: 503 - the course gateway's "503 Service Unavailable" page | 2 | 1 | 2026-12-19T00:29:54Z | 2026-12-19T00:32:37Z |

### Ranking, by users reached, then by rate

| Rank | Error | Users | Errors ÷ requests on `POST /chat/stream` | What the user sees |
|---|---|---|---|---|
| 1 | `StatementError` ('str' object has no attribute 'hex') | 1 | 8 ÷ 10 = **80 %** | every question after the first of a conversation answers 500: the chat only works once |
| 2 | `InternalServerError` 503 from the gateway | 1 | 2 ÷ 10 = **20 %** | the text of the gateway's error page, in place of the answer |

**What decided the order:** both reached the same one user, so the rate decided it, 80 % against 20 %. Counting occurrences would give the same order here, but only because the two share one route and one period; across routes with different traffic, only the rate compares them.

### What caused each, and what was done

1. **`StatementError` — fixed.** A bug in the fork, not in the LLM: the page sends back the conversation's id as text (`ChatRequest.conversation_id: Optional[str]`), and the `message` table wants a UUID. The first message of a conversation has no id and works; every next one fails before the LLM is called. Fix: `conversation_id: Optional[uuid.UUID]`, so the text is turned into a UUID before the route uses it. Pull request [#16](https://github.com/Bonru/MATHutrice/pull/16): the test `tests/test_chat_follow_up.py` went [red](https://github.com/Bonru/MATHutrice/actions/runs/50419512584) with the same message as production, then [green](https://github.com/Bonru/MATHutrice/actions/runs/50419600375) with the fix.
2. **`InternalServerError` 503 — not mine to fix, watched.** The course gateway answered 503 to every call in this period, after the client's 2 retries. The fix is the gateway's. What is mine: the chat shows the gateway's HTML page as the answer; a short "the assistant is unavailable, try again" would be kinder. **What would make me fix that first:** the 503 lasting into a session slot, where it would reach every student.
