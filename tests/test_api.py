from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
from app.main import API_KEY, app
from app.schemas import BriefAnalysis

HEADERS = {"X-API-Key": API_KEY or "test-key"}


def _setup_tmp_db(tmp_path):
    db.DB_PATH = str(tmp_path / "test_briefs.db")
    db.init_db()


def test_health():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}


def test_auth_rejects_invalid_key():
    with TestClient(app) as client:
        res = client.get("/stats", headers={"X-API-Key": "wrong-key"})
        assert res.status_code == 403


def test_analyze_validation_error_short_text():
    with TestClient(app) as client:
        res = client.post(
            "/analyze",
            headers=HEADERS,
            json={"source_name": "UM Warszawa", "raw_text": "Za krótki tekst"},
        )
        assert res.status_code == 422


def test_analyze_and_stats_end_to_end(tmp_path):
    _setup_tmp_db(tmp_path)
    fake_analysis = BriefAnalysis(
        headline="Remont Marszałkowskiej rusza w maju",
        radio_lead="Od 15 maja rozpocznie się remont 1,2 km ulicy Marszałkowskiej.",
        category="transport",
        priority=4,
        key_facts=["Remont obejmie 1,2 km ul. Marszałkowskiej"],
        extracted_numbers=["1,2 km", "15 maja"],
        missing_info_or_pr_flags=["Brak podanego kosztu inwestycji"],
    )

    with patch("app.main.analyze_press_release", return_value=(fake_analysis, 420)):
        with TestClient(app) as client:
            res = client.post(
                "/analyze",
                headers=HEADERS,
                json={
                    "source_name": "UM Warszawa",
                    "raw_text": "Miasto ogłasza remont ul. Marszałkowskiej na odcinku 1,2 km od 15 maja 2026 roku.",
                },
            )
            assert res.status_code == 200
            body = res.json()
            assert body["id"] == 1
            assert body["analysis"]["category"] == "transport"
            assert body["latency_ms"] == 420

            stats = client.get("/stats", headers=HEADERS).json()
            assert stats["total"] == 1
            assert stats["by_category"][0]["category"] == "transport"
