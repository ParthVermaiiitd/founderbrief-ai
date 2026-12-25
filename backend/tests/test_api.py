from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import BriefResponse, app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "gemini_configured" in body


def test_home_page_serves_html():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "FounderBrief AI" in resp.text


def test_analyze_rejects_short_idea():
    resp = client.post("/api/analyze", json={"idea": "short", "stage": "idea"})
    assert resp.status_code == 422


def test_analyze_returns_structured_brief():
    mock_brief = BriefResponse(
        problem_statement="Founders waste weeks building unvalidated features.",
        target_user="Pre-seed solo founders in SaaS.",
        mvp_features=["Idea input form", "AI brief generator", "Shareable summary"],
        gtm_first_step="DM 10 indie founders on X for feedback.",
        top_risk="Generic advice that lacks domain specificity.",
    )

    with patch(
        "app.main.generate_brief_with_gemini",
        new=AsyncMock(return_value=mock_brief),
    ):
        resp = client.post(
            "/api/analyze",
            json={
                "idea": "An AI tool that turns raw founder notes into a week-1 MVP plan.",
                "stage": "idea",
            },
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["problem_statement"] == mock_brief.problem_statement
    assert len(data["mvp_features"]) == 3
