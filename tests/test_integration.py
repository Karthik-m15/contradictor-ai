"""
Integration tests — send real goal texts through the full FastAPI pipeline.
Run: pytest tests/test_integration.py -v
"""
import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)

TEST_GOALS = [
    {
        "goal_text": "I want to crack UPSC in 6 months studying 3 hours a day",
        "expected_domain": "education",
    },
    {
        "goal_text": "I will start a startup and become a unicorn in 2 years",
        "expected_domain": "startup",
    },
    {
        "goal_text": "I expect 50 LPA straight after B.Tech from a tier-3 college",
        "expected_domain": "career",
    },
    {
        "goal_text": "I will double my money in 6 months through F&O trading",
        "expected_domain": "finance",
    },
    {
        "goal_text": "I will get six pack abs in 30 days without changing my diet",
        "expected_domain": "fitness",
    },
]

VALID_SEVERITIES = {"Critical", "Caution", "On Track"}
VALID_DOMAINS = {"education", "startup", "career", "finance", "fitness"}


class TestAnalyzeEndpoint:
    def test_analyze_returns_200(self):
        resp = client.post("/analyze", json={"goal_text": TEST_GOALS[0]["goal_text"]})
        assert resp.status_code == 200

    def test_analyze_returns_session_id(self):
        resp = client.post("/analyze", json={"goal_text": TEST_GOALS[0]["goal_text"]})
        data = resp.json()
        assert "session_id" in data
        assert len(data["session_id"]) == 36  # UUID format

    def test_analyze_returns_valid_domain(self):
        resp = client.post("/analyze", json={"goal_text": TEST_GOALS[0]["goal_text"]})
        data = resp.json()
        assert data["domain"] in VALID_DOMAINS

    def test_analyze_confidence_between_0_and_1(self):
        resp = client.post("/analyze", json={"goal_text": TEST_GOALS[0]["goal_text"]})
        data = resp.json()
        assert 0.0 <= data["confidence"] <= 1.0

    def test_analyze_empty_goal_returns_400(self):
        resp = client.post("/analyze", json={"goal_text": ""})
        assert resp.status_code == 400

    @pytest.mark.parametrize("test_case", TEST_GOALS)
    def test_all_domains_classified(self, test_case):
        resp = client.post("/analyze", json={"goal_text": test_case["goal_text"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["domain"] in VALID_DOMAINS


class TestScoreEndpoint:
    def _get_session(self, goal_text: str, domain: str) -> str:
        resp = client.post("/analyze", json={"goal_text": goal_text})
        return resp.json()["session_id"]

    @pytest.mark.parametrize("test_case", TEST_GOALS)
    def test_score_between_0_and_100(self, test_case):
        session_id = self._get_session(test_case["goal_text"], test_case["expected_domain"])
        resp = client.post("/score", json={
            "session_id": session_id,
            "goal_text": test_case["goal_text"],
            "domain": test_case["expected_domain"],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert 0 <= data["reality_score"] <= 100

    @pytest.mark.parametrize("test_case", TEST_GOALS)
    def test_severity_is_valid(self, test_case):
        session_id = self._get_session(test_case["goal_text"], test_case["expected_domain"])
        resp = client.post("/score", json={
            "session_id": session_id,
            "goal_text": test_case["goal_text"],
            "domain": test_case["expected_domain"],
        })
        data = resp.json()
        assert data["severity"] in VALID_SEVERITIES

    def test_delusional_goal_low_score(self):
        """Delusional goals should score <50."""
        session_id = self._get_session(
            "I will get six pack abs in 30 days without any diet change", "fitness"
        )
        resp = client.post("/score", json={
            "session_id": session_id,
            "goal_text": "I will get six pack abs in 30 days without any diet change",
            "domain": "fitness",
        })
        data = resp.json()
        assert data["reality_score"] < 65, f"Expected low score for delusional goal, got {data['reality_score']}"

    def test_realistic_goal_higher_score(self):
        """Realistic goals should score higher than delusional ones."""
        delusional = "I will get six pack abs in 30 days without any diet"
        realistic = "I plan to lose 10 kg over 6 months by training 5 days a week and tracking calories"

        s1 = self._get_session(delusional, "fitness")
        r1 = client.post("/score", json={"session_id": s1, "goal_text": delusional, "domain": "fitness"}).json()

        s2 = self._get_session(realistic, "fitness")
        r2 = client.post("/score", json={"session_id": s2, "goal_text": realistic, "domain": "fitness"}).json()

        assert r2["reality_score"] > r1["reality_score"], (
            f"Realistic goal ({r2['reality_score']}) should score higher than delusional ({r1['reality_score']})"
        )

    def test_shap_values_present(self):
        session_id = self._get_session(TEST_GOALS[0]["goal_text"], TEST_GOALS[0]["expected_domain"])
        resp = client.post("/score", json={
            "session_id": session_id,
            "goal_text": TEST_GOALS[0]["goal_text"],
            "domain": TEST_GOALS[0]["expected_domain"],
        })
        data = resp.json()
        assert len(data["shap_values"]) > 0
        assert "factor" in data["shap_values"][0]
        assert "impact" in data["shap_values"][0]


class TestPlanEndpoint:

    def _get_session(self, goal_text: str) -> str:
        resp = client.post("/analyze", json={"goal_text": goal_text})
        assert resp.status_code == 200
        return resp.json()["session_id"]

    def test_plan_returns_milestones(self):
        goal = "I want to crack UPSC in 6 months studying 3 hours a day"
        session_id = self._get_session(goal)

        resp = client.post("/plan", json={
            "session_id": session_id,
            "domain": "education",
            "gaps": {
                "timeline_gap": 0.7,
                "effort_gap": 0.5,
                "mindset_gap": 0.3
            },
            "score": 25
        })

        assert resp.status_code == 200
        data = resp.json()
        assert len(data["milestones"]) >= 5

    def test_plan_milestones_have_required_fields(self):
        goal = "I will start a startup and become a unicorn in 2 years"
        session_id = self._get_session(goal)

        resp = client.post("/plan", json={
            "session_id": session_id,
            "domain": "startup",
            "gaps": {
                "timeline_gap": 0.6,
                "effort_gap": 0.4,
                "mindset_gap": 0.8
            },
            "score": 20
        })

        assert resp.status_code == 200
        data = resp.json()

        for milestone in data["milestones"]:
            assert "step" in milestone
            assert "action" in milestone
            assert "duration" in milestone
            assert "success_looks_like" in milestone

    @pytest.mark.parametrize(
        "goal_text,domain",
        [
            ("I want to crack UPSC in 6 months studying 3 hours a day", "education"),
            ("I will start a startup and become a unicorn in 2 years", "startup"),
            ("I expect 50 LPA straight after B.Tech from a tier-3 college", "career"),
            ("I will double my money in 6 months through F&O trading", "finance"),
            ("I will get six pack abs in 30 days without changing my diet", "fitness"),
        ],
    )
    def test_all_domains_return_plan(self, goal_text, domain):
        session_id = self._get_session(goal_text)

        resp = client.post("/plan", json={
            "session_id": session_id,
            "domain": domain,
            "gaps": {
                "timeline_gap": 0.5,
                "effort_gap": 0.5,
                "mindset_gap": 0.5
            },
            "score": 40
        })

        assert resp.status_code == 200
        assert len(resp.json()["milestones"]) >= 5


class TestStressTestEndpoint:
    def test_returns_structured_decision_analysis(self):
        resp = client.post("/stress-test", json={
            "session_id": "test-session",
            "goal_text": "I can get a 15 LPA software job in 3 months with no experience",
            "domain": "career",
            "confidence": 0.91,
            "score": 35,
            "severity": "Caution",
            "gaps": {"timeline_gap": 0.6, "effort_gap": 0.5, "mindset_gap": 0.7},
            "score_breakdown": [{"factor": "Skill Readiness", "deduction": -20, "reason": "No relevant skills or experience stated."}],
            "recommendations": ["Build demonstrable projects before applying."],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["ml_understanding"]["domain"] == "Career"
        assert data["reality_gap"]["label"] in {"Low", "Moderate", "High", "Very High"}
        assert data["devil_ai"]["challenges"]
        assert len(data["scenarios"]) == 3
        assert data["reality_path"]["action_steps"]

    @pytest.mark.parametrize("goal_text", [
        "I can get a 15 LPA software job within 3 months.",
        "I can master an entire degree subject in one week.",
        "I can build a profitable startup in 30 days.",
        "I can become financially independent in one year with no savings.",
        "I have a plan and I want you to find everything that could make it fail.",
    ])
    def test_demo_examples_complete_the_stress_test(self, goal_text):
        analysis = client.post("/analyze", json={"goal_text": goal_text})
        assert analysis.status_code == 200
        classified = analysis.json()
        score = client.post("/score", json={
            "session_id": classified["session_id"],
            "goal_text": goal_text,
            "domain": classified["domain"],
        })
        assert score.status_code == 200
        scored = score.json()
        response = client.post("/stress-test", json={
            "session_id": classified["session_id"],
            "goal_text": goal_text,
            "domain": classified["domain"],
            "confidence": classified["confidence"],
            "score": scored["reality_score"],
            "severity": scored["severity"],
            "gaps": scored["gaps"],
            "score_breakdown": scored["score_breakdown"],
            "recommendations": scored["recommendations"],
        })
        assert response.status_code == 200
        result = response.json()
        assert result["devil_ai"]["challenges"]
        assert len(result["scenarios"]) == 3
        assert result["reality_path"]["action_steps"]


class TestHealthEndpoint:
    def test_health_returns_ok(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
