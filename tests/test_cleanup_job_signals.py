"""The cleanup job's errors reach Error tracking, under the job's own name.

The job runs every hour in APScheduler's thread, outside any request: no user
is signed in there. And APScheduler catches a job's exception and only logs
it, so PostHog's autocapture never sees it. Without a context of its own, the
job's errors would never reach Error tracking at all.
"""

import os

import pytest
from posthog import contexts

# Importing the app needs a session secret, and the Entra settings unless
# sign-in is the development one. Dummy values: no test signs anyone in.
os.environ.setdefault("SESSION_SECRET", "dummy-secret-for-tests")
os.environ.setdefault("AUTH_MODE", "dev")

from mathutrice import app as service  # noqa: E402
from mathutrice import observability  # noqa: E402


class FakePostHog:
    """Keeps each exception it is given, with the identity it was sent under."""

    enable_exception_autocapture = True

    def __init__(self):
        self.exceptions = []

    def capture_exception(self, exception, **kwargs):
        self.exceptions.append((exception, contexts.get_context_distinct_id()))


def test_the_job_reports_its_error_under_its_own_name(monkeypatch):
    posthog = FakePostHog()
    monkeypatch.setattr(observability, "client", posthog)
    failure = RuntimeError("the database is locked")

    def fails():
        raise failure

    monkeypatch.setattr(service, "delete_old_conversations", fails)

    # The error still reaches APScheduler, which logs it as before.
    with pytest.raises(RuntimeError):
        service.cleanup_old_conversations()

    assert posthog.exceptions == [(failure, "mathutrice-cleanup")]


def test_with_signals_off_the_job_runs_as_before(monkeypatch):
    monkeypatch.setattr(observability, "client", None)
    ran = []
    monkeypatch.setattr(service, "delete_old_conversations", lambda: ran.append(True))

    service.cleanup_old_conversations()

    assert ran == [True]
