from fastapi.testclient import TestClient

from app.db.init_db import init_db


def test_list_questions_returns_data(configure_settings):
    from app.main import app

    init_db()
    client = TestClient(app)
    response = client.get("/api/v1/questions/?limit=3")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload, list)
    assert len(payload) <= 3
    assert {"id", "slug", "question", "summary"}.issubset(payload[0].keys())


def test_question_detail_and_annotation_update(configure_settings):
    from app.main import app
    from app.db.session import SessionLocal
    from app.models import catalog

    init_db()
    client = TestClient(app)
    response = client.get("/api/v1/questions/1")
    assert response.status_code == 200
    detail = response.json()
    assert detail["id"] == 1
    assert "sections" in detail

    patch = {
        "review_status": "in_review",
        "tags": ["priority"],
        "notes": "Needs SME validation",
    }
    response = client.patch("/api/v1/questions/1/annotation", json=patch)
    assert response.status_code == 200
    annotation = response.json()
    assert annotation["review_status"] == "in_review"
    assert annotation["tags"] == ["priority"]

    with SessionLocal() as session:
        question = session.get(catalog.Question, 1)
        assert question is not None
        assert question.annotation is not None
        assert question.annotation.review_status == "in_review"
        assert question.annotation.tags == ["priority"]
