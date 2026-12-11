"""Prepared participant-review test candidates, not claimed as personally authored.

The method requires Kachura and Sytnyk to EACH add/review a personally
proposed scenario; the two candidates below need their confirmation and edits.
"""

import pytest


@pytest.mark.parametrize(
    ("before", "after", "expected_http", "expected_stored"),
    [
        ("OPEN", "OPEN", 200, "OPEN"),
        ("OPEN", "IN_PROGRESS", 200, "IN_PROGRESS"),
        ("OPEN", "CLOSED", 200, "CLOSED"),
        ("IN_PROGRESS", "OPEN", 409, "IN_PROGRESS"),
        ("IN_PROGRESS", "IN_PROGRESS", 200, "IN_PROGRESS"),
        ("IN_PROGRESS", "CLOSED", 200, "CLOSED"),
        ("CLOSED", "OPEN", 409, "CLOSED"),
        ("CLOSED", "IN_PROGRESS", 409, "CLOSED"),
        ("CLOSED", "CLOSED", 200, "CLOSED"),
    ],
)
def test_candidate_status_matrix_all_nine(
    client, before, after, expected_http, expected_stored
):
    """FR-04 AC-04-01/02/03: all nine transitions with persistence check."""
    created = client.post("/issues", json={"title": "Status matrix issue"})
    assert created.status_code == 201
    issue_id = created.json()["id"]
    if before != "OPEN":
        transition = client.patch(
            f"/issues/{issue_id}/status", json={"status": before}
        )
        assert transition.status_code == 200
    result = client.patch(
        f"/issues/{issue_id}/status", json={"status": after}
    )
    assert result.status_code == expected_http
    readback = client.get(f"/issues/{issue_id}")
    assert readback.status_code == 200
    assert readback.json()["status"] == expected_stored


def test_candidate_comment_rejects_1001_without_losing_existing(client):
    """FR-06 AC-06-02: long input is rejected, earlier comment persists."""
    created = client.post("/issues", json={"title": "Comment boundary issue"})
    assert created.status_code == 201
    issue_id = created.json()["id"]
    first = client.post(
        f"/issues/{issue_id}/comments",
        json={"author_id": 1, "body": "Existing comment"},
    )
    assert first.status_code == 201
    invalid = client.post(
        f"/issues/{issue_id}/comments",
        json={"author_id": 1, "body": "a" * 1001},
    )
    assert invalid.status_code == 422
    readback = client.get(f"/issues/{issue_id}/comments")
    assert readback.status_code == 200
    assert [comment["body"] for comment in readback.json()] == ["Existing comment"]
