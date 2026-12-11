# Design: how long a student waits for an evaluation test

C1 evidence for this fork. It carries over Design Document v1,
[EPF-MDE/MATHutrice#66](https://github.com/EPF-MDE/MATHutrice/issues/66), which
the Instructor closed as not planned on 12 November 2026, so that the numbers
live next to the code that holds them. Each number below has a source: a dated
measure, or an assumption with its letter.

**The product owner's answers.** My questions are on
[EPF-MDE/MATHutrice#40](https://github.com/EPF-MDE/MATHutrice/issues/40#issuecomment-6563628095)
(posted 1 November 2026). None has been answered, so every number that is not
measured is an assumption.

## Requirements

The clock starts when the student clicks to start an evaluation:
`POST /session/evaluation`, `evaluation_endpoint` in `mathutrice/app.py`. The
test is built inside that request, and nothing comes back until its last call
completes.

| Requirement | Number | Where it comes from | Today | Seam |
|---|---|---|---|---|
| A student waits at most ___ for an evaluation test, from the click | **5 min** | Assumption D | Each test stops at 5 min once the route starts building it, and answers 504 with a message for the student. The wait in the queue before that is not counted (see [Rows together](#the-rows-together)). | `DeadlineClient`, `mathutrice/llm_deadline/_client.py` |
| Calls made through one Mistral key are at most ___ a minute | **30 requests/min** | Measured: the `x-ratelimit-limit-req-minute` response header for `ministral-14b-latest`, read on 25 September 2026 | Nothing paces the calls. Every environment and every laptop shares the key. A refused call (`429`) fails the whole test. | none named yet |
| A test holds at least ___ of the questions the student chose | **all of them** | Assumption E | Not met: a question still invalid after 3 attempts is dropped silently. A 20-question test delivered 8 (measured 25 September 2026). | none named yet |

## Assumptions

- **A. LLM calls per evaluation: 40.** Why: the longest test the page offers
  is 20 questions, and each question takes about 2 calls once the retries on
  invalid output are counted (`MAX_RETRIES = 3`,
  `mathutrice/fonctions_python/base_generator.py`).
- **B. Duration of one call, typically: 2.3 s.** Measured, not assumed: one
  20-question evaluation on `trigonometrie`, run locally on `course-2026` at
  `6e72e5f` with `ministral-14b-latest` on 25 September 2026, took 80.8 s
  (timed with `curl`) and made 35 calls. 80.8 s ÷ 35 ≈ 2.3 s.
- **C. Students who start a test within the same few minutes: 30.** Why: both
  cohorts, FT1 and BEE1, about 30 students, use MATHutrice in the same
  30-minute session slot.
- **D. How long a student in the slot waits before giving up: 5 min.** Why:
  the slot lasts 30 minutes, and a test that takes a sixth of it leaves too
  little time to sit it.
- **E. A test holds every question the student chose.** Why: the page asks the
  student for 10, 15 or 20 questions and says nothing when fewer arrive (#40,
  question 4).

## What the code decides

- **One process.** The image starts one `uvicorn` process (`Dockerfile`). The
  route is `async def`, but the LLM client is blocking, so while one test is
  built, every other request waits behind it.
- **Calls one after another.** Within one test, the generators ask for their
  questions one at a time.
- **Before the deadline:** `mathutrice/llm_client.py` sets no timeout, so the
  `openai` library's own applies: 600 s per attempt, and 2 retries.
- **With the deadline:** the route builds one `DeadlineClient` per test. Each
  call gets only the time left before the 5 minutes, and no retry
  (`max_retries=0`). Once the time is up, no other call starts and the route
  answers 504.

## The arithmetic

One student, typically: 40 calls (A) × 2.3 s (B) = 92 s, about **1 min 30**.
That fits D, 5 min.

One student, worst case, before the deadline: one call hangs, 3 attempts ×
600 s = 1,800 s, **30 min**, then a 500 and no test. With the deadline: at most
**300 s**, then a 504 and a message.

## The rows together

The rows each hold on their own. Here is what happens when the 30 students of
the slot (C) click in the same few minutes:

- Calls in the slot: 30 students (C) × 40 calls (A) = **1,200 calls**, one
  after another in the one process.
- The last student served: 1,200 calls × 2.3 s (B) = 2,760 s, about
  **46 min**. That does not fit D (5 min). It does not fit the 30-minute slot
  either.
- Through one key: 1,200 calls ÷ 30 requests a minute = **40 min**, at least,
  whatever B is. At 2.3 s a call, one process already makes 60 ÷ 2.3 ≈ 26
  calls a minute, close to the limit: a faster process, or a second one, would
  get `429`s, and a `429` fails a whole test.

**It does not fit, and the deadline alone does not make it fit.** The deadline
keeps a promise the design can keep: *once the app starts on a test, the test
takes at most 5 min*. It does not count the wait in the queue before that, so
for the last students of the slot D is still not met. What it does change: one
hung call no longer freezes the room for 30 minutes, and the student is told
why the test did not come.

## Where the design stops holding

- **Where it stops holding.** The 5 minutes start when the route starts on
  the test, not at the click. With one process, the tests of the slot wait one
  behind another, and that wait is never counted: from 30 students in the same
  few minutes (C), the last one waits about 46 min (see above), far past D.
- **What the student sees then.** While the queue lasts: a spinner, with
  nothing to say how long. When a test itself runs out of time: a 504, with
  "Le test n'a pas pu être préparé en 5 minutes. Réessaie dans un moment."
  (`evaluation_endpoint`, `mathutrice/app.py`), instead of a 500 after about
  30 minutes.
- **Left out on purpose: the library's retries.** `DeadlineClient` calls with
  `max_retries=0`. Each retry of the `openai` library would start its own
  timeout over, so a test could go past 5 min. A call that fails is retried
  only by the app's own loop on invalid output, which goes through the same
  deadline.

## The test that holds the number

`tests/test_evaluation_deadline.py` asks for a 20-question evaluation through
the same `generate_mixed_test` the route uses, with a `DeadlineClient` built on
a fake LLM and a fake clock. Nothing calls Mistral, and nothing waits 5 real
minutes.

- `test_the_deadline_is_the_number_in_the_design_document`: the constant is
  `5 * 60`.
- `test_twenty_questions_on_a_slow_llm_stop_at_the_deadline`: at 40 s a call,
  the test stops at 5 min, no call starts after it, and each call got only the
  time left, with no retry.
- `test_twenty_questions_on_a_typical_llm_all_arrive`: at 2.3 s a call (B),
  every question arrives within 5 min.

The test was pushed first and went red, because nothing held the deadline yet
([run 44754199562](https://github.com/Bonru/MATHutrice/actions/runs/44754199562)).
The module then made it green
([run 44754307970](https://github.com/Bonru/MATHutrice/actions/runs/44754307970)),
in [pull request #2](https://github.com/Bonru/MATHutrice/pull/2).

## Why this seam

Every call of an evaluation goes through the LLM client, so it is the one
place that can hold one deadline for the whole test, and not a timeout per
call. Calls that each fit a per-call timeout could still add up past 5 min.
`DeadlineClient` looks like the part of `openai.OpenAI` the code uses
(`.chat.completions.create`), so the route passes it where it passed the
client.

- **Locality:** the 5 minutes is one constant, `EVALUATION_DEADLINE_S`, in one
  module. Without it, every caller would have to compute the time left itself.
- **Leverage:** the real client in production and the fake in the test sit
  behind the same interface. The test checks the real deadline, with no
  Mistral and no real wait.

## What is left open

These are not built. Each would need its own number first.

- **The queue before the test.** With one process and a blocking client, D is
  not met for the slot. More processes, or a non-blocking client, would serve
  several tests at once, but would meet the 30 requests a minute.
- **The rate limit.** No seam paces the calls through the key yet. A paid plan
  (#40, question 5) or a pacing seam would change the 40-minute floor.
- **Missing questions (E).** A test can still arrive with fewer questions than
  chosen, and the student is not told.
