"""A student can ask a second question in the same chat conversation.

Error Ledger, Entry 4: on Fork production, the first message of a conversation
was answered, and every next one answered 500. The page sends back the
conversation's id as text, and the database wants a UUID:
"'str' object has no attribute 'hex'".
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

# Importing the app needs a session secret, and the Entra settings unless
# sign-in is the development one. Dummy values: no real user signs in.
os.environ.setdefault("SESSION_SECRET", "dummy-secret-for-tests")
os.environ.setdefault("AUTH_MODE", "dev")

from mathutrice import app as service  # noqa: E402
from mathutrice.database import get_session  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    # One in-memory database for the whole test, whatever the thread.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    def session():
        with Session(engine) as s:
            yield s

    service.app.dependency_overrides[get_session] = session
    # A fake LLM: it answers at once, and no call leaves the test.
    monkeypatch.setattr(
        service, "chat_stream_with_history", lambda history: iter(["Réponse."])
    )
    with TestClient(service.app) as c:
        c.post("/dev/login", data={"email": "eleve@epf.fr", "role": "student"})
        yield c
    service.app.dependency_overrides.clear()


def conversation_id(stream: str) -> str:
    return stream.split("[CONV_ID:")[1].split("]")[0]


def test_the_second_question_of_a_conversation_is_answered(client):
    first = client.post("/chat/stream", json={"message": "Qu'est-ce qu'une dérivée ?"})
    assert first.status_code == 200

    second = client.post(
        "/chat/stream",
        json={
            "message": "Et une primitive ?",
            "conversation_id": conversation_id(first.text),
        },
    )

    assert second.status_code == 200
    assert "Réponse." in second.text
