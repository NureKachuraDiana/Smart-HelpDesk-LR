"""Додатковий сценарій до FR-03 / AC-03-02, після зафіксованого T1.

У тесті перевіряється не тільки код 422, але й стан усіх полів після PATCH.
"""

from fastapi.testclient import TestClient

from app.main import create_app


def test_diana_valid_title_invalid_priority_keeps_original_issue(tmp_path):
    app = create_app(str(tmp_path / "diana_test.db"))

    with TestClient(app) as client:
        created = client.post(
            "/issues",
            json={
                "title": "Problem with login",
                "description": "Login page returns an error",
                "priority": "medium",
                "assignee_id": 1,
            },
        )
        assert created.status_code == 201
        issue_id = created.json()["id"]
        before = client.get(f"/issues/{issue_id}")
        assert before.status_code == 200

        # Коректна зміна title не повинна застосуватися, якщо priority невалідний.
        updated = client.patch(
            f"/issues/{issue_id}",
            json={"title": "Login error investigated", "priority": "urgent"},
        )
        assert updated.status_code == 422
        assert updated.json()["error"]["code"] == "VALIDATION_ERROR"

        after = client.get(f"/issues/{issue_id}")
        assert after.status_code == 200
        assert after.json() == before.json()
