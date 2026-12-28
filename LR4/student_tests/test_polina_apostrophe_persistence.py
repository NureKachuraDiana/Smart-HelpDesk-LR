"""Додатковий сценарій до FR-01 / NFR-03: точне збереження назви після рестарту.

Перевіряється апостроф у назві, список звернень і повторне відкриття SQLite.
"""

from fastapi.testclient import TestClient

from app.main import create_app


def test_polina_apostrophe_title_persists_after_restart(tmp_path):
    db_path = tmp_path / "polina_test.db"
    title = "O'Brien cannot log in"

    with TestClient(create_app(str(db_path))) as client:
        created = client.post("/issues", json={"title": title})
        assert created.status_code == 201
        issue_id = created.json()["id"]

        current = client.get(f"/issues/{issue_id}")
        assert current.status_code == 200
        assert current.json()["title"] == title

    # Перевіряємо, що в БД збережено саме початковий текст, без спотворення апострофа.
    with TestClient(create_app(str(db_path))) as restarted_client:
        after_restart = restarted_client.get(f"/issues/{issue_id}")
        assert after_restart.status_code == 200
        assert after_restart.json()["title"] == title

        issues = restarted_client.get("/issues")
        assert issues.status_code == 200
        assert any(issue["id"] == issue_id and issue["title"] == title
                   for issue in issues.json())
