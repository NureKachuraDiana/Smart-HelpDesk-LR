"""LR3 T1: tests proposed by AI and reviewed against LR1 acceptance criteria.

All tests use the existing tmp_path-isolated client fixture.
"""


def test_ai_mixed_patch_rejected_and_no_fields_changed(client):
    """FR-03 AC-03-02, FR-07 AC-07-02: a 422 alone does not prove atomicity."""
    created = client.post(
        "/issues",
        json={"title": "Atomic case", "priority": "medium", "assignee_id": 1},
    )
    assert created.status_code == 201
    issue_id = created.json()["id"]
    before = client.get(f"/issues/{issue_id}").json()
    result = client.patch(
        f"/issues/{issue_id}",
        json={"priority": "high", "assignee_id": 999},
    )
    assert result.status_code == 422
    after = client.get(f"/issues/{issue_id}")
    assert after.status_code == 200
    assert after.json()["priority"] == before["priority"] == "medium"
    assert after.json()["assignee_id"] == before["assignee_id"] == 1


def test_ai_apostrophe_saved_exactly(client):
    """FR-01 AC-01-01: allowed title survives POST/GET without escaping artifacts."""
    created = client.post("/issues", json={"title": "O'Brien"})
    assert created.status_code == 201
    issue_id = created.json()["id"]
    read = client.get(f"/issues/{issue_id}")
    assert read.status_code == 200
    assert read.json()["title"] == "O'Brien"


def test_ai_unknown_field_rejects_combined_patch(client):
    """FR-03 AC-03-02: invalid + valid fields may not partially update."""
    created = client.post(
        "/issues", json={"title": "Unknown field case", "priority": "medium"}
    )
    assert created.status_code == 201
    issue_id = created.json()["id"]
    response = client.patch(
        f"/issues/{issue_id}", json={"priority": "high", "admin": True}
    )
    assert response.status_code == 422
    assert client.get(f"/issues/{issue_id}").json()["priority"] == "medium"


def test_ai_invalid_json_list_rejected(client):
    """FR-07 AC-07-03: request body must be a JSON object."""
    response = client.post("/issues", json=["title", "Invalid type"])
    assert response.status_code == 422


def test_ai_invalid_status_does_not_mutate_issue(client):
    """FR-04 AC-04-02: unsupported state does not mutate stored data."""
    created = client.post("/issues", json={"title": "Wrong status case"})
    assert created.status_code == 201
    issue_id = created.json()["id"]
    response = client.patch(
        f"/issues/{issue_id}/status", json={"status": "OPENED"}
    )
    assert response.status_code == 422
    assert client.get(f"/issues/{issue_id}").json()["status"] == "OPEN"


def test_ai_closed_issue_rejects_priority_edit(client):
    """FR-03 AC-03-03: main fields cannot be edited after CLOSED."""
    created = client.post("/issues", json={"title": "Closed priority case"})
    assert created.status_code == 201
    issue_id = created.json()["id"]
    assert client.patch(
        f"/issues/{issue_id}/status", json={"status": "CLOSED"}
    ).status_code == 200
    response = client.patch(f"/issues/{issue_id}", json={"priority": "high"})
    assert response.status_code == 409
    assert client.get(f"/issues/{issue_id}").json()["priority"] == "medium"
