
import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.providers import MockProvider, ProviderUnavailable
from app.triage_service import TriageService


def make_client(tmp_path, provider=None, mode="disabled"):
    service = TriageService(provider=provider, mode=mode)
    app = create_app(
        str(tmp_path / "triage.db"),
        triage_service=service,
    )
    return TestClient(app)


def create_issue(client):
    response = client.post(
        "/issues",
        json={
            "title": "Login problem",
            "description": "Cannot access account",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def valid_response():
    return json.dumps(
        {
            "category": "account",
            "priority": "medium",
            "summary": "Проблема з доступом до облікового запису.",
        },
        ensure_ascii=False,
    )


def test_triage_disabled(tmp_path):
    client = make_client(tmp_path)
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    data = response.json()

    assert data["source"] == "rule_based"
    assert data["fallback_used"] is True
    assert data["error_code"] == "disabled"
    assert data["needs_review"] is True
    assert data["suggestion"]["summary"]
    assert data["retrieved_card_ids"] == []
    assert data["latency_ms"] >= 0


def test_triage_mock_success(tmp_path):
    provider = MockProvider([valid_response()])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    data = response.json()

    assert data["source"] == "mock"
    assert data["fallback_used"] is False
    assert data["error_code"] is None
    assert data["needs_review"] is True
    assert data["suggestion"]["category"] == "account"
    assert data["suggestion"]["priority"] == "medium"
    assert provider.calls == 1
    assert "Login problem" in provider.prompts[0]
    assert "Cannot access account" in provider.prompts[0]


def test_missing_issue_does_not_call_provider(tmp_path):
    provider = MockProvider([valid_response()])
    client = make_client(tmp_path, provider, "mock")

    response = client.post("/issues/99999/triage")

    assert response.status_code == 404
    assert provider.calls == 0


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "```json\n" + valid_response() + "\n```",
        '{"category":"unknown","priority":"medium","summary":"Текст"}',
        '{"category":"account","priority":"urgent","summary":"Текст"}',
        '{"category":123,"priority":"medium","summary":"Текст"}',
        '{"category":"account","priority":"medium","summary":""}',
        '{"category":"account","priority":"medium","summary":"   "}',
        '{"category":"account","priority":"medium","summary":"' + "а" * 161 + '"}',
        '{"category":"account","priority":"medium","summary":"Текст","execute":"delete_database"}',
        '{"category":"account","priority":"medium","summary":"Текст","source":"other"}',
        '{"category":"account","priority":"medium","summary":"Текст","command":"delete"}',
    ],
)
def test_invalid_provider_response_uses_fallback(tmp_path, raw):
    provider = MockProvider([raw])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    data = response.json()

    assert data["source"] == "rule_based"
    assert data["fallback_used"] is True
    assert data["error_code"] == "invalid_output"
    assert data["suggestion"]["summary"]
    assert provider.calls == 1


def test_provider_response_too_large(tmp_path):
    provider = MockProvider([" " * 4097])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    assert response.json()["error_code"] == "invalid_output"
    assert response.json()["fallback_used"] is True


def test_provider_timeout(tmp_path):
    provider = MockProvider([TimeoutError("Timeout")])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    assert response.json()["error_code"] == "timeout"
    assert response.json()["fallback_used"] is True


def test_provider_unavailable(tmp_path):
    provider = MockProvider([
        ProviderUnavailable("Provider unavailable")
    ])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    assert response.json()["error_code"] == "unavailable"
    assert response.json()["fallback_used"] is True


def test_issue_and_comments_are_not_changed(tmp_path):
    provider = MockProvider([valid_response()])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    client.post(
        f"/issues/{issue_id}/comments",
        json={"author_id": 1, "body": "Test comment"},
    )

    issue_before = client.get(f"/issues/{issue_id}").json()
    comments_before = client.get(
        f"/issues/{issue_id}/comments"
    ).json()

    response = client.post(f"/issues/{issue_id}/triage")

    issue_after = client.get(f"/issues/{issue_id}").json()
    comments_after = client.get(
        f"/issues/{issue_id}/comments"
    ).json()

    assert response.status_code == 200
    assert issue_before == issue_after
    assert comments_before == comments_after


def test_semantically_wrong_valid_response_is_not_fallback(tmp_path):
    raw = json.dumps(
        {
            "category": "account",
            "priority": "high",
            "summary": "Потрібна перевірка доступу.",
        },
        ensure_ascii=False,
    )

    provider = MockProvider([raw])
    client = make_client(tmp_path, provider, "mock")
    issue_id = create_issue(client)

    response = client.post(f"/issues/{issue_id}/triage")

    assert response.status_code == 200
    assert response.json()["source"] == "mock"
    assert response.json()["fallback_used"] is False
    assert response.json()["needs_review"] is True
