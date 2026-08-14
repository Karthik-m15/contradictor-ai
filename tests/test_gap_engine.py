"""
Unit tests for the Gap Analysis Engine.
Tests scoring logic across all 5 domains.
"""
import pytest
from ml.gap_engine import compute_reality_score


class TestEducationScoring:
    def test_delusional_upsc_scores_low(self):
        result = compute_reality_score(
            "I want to crack UPSC in 1 month studying 2 hours a day", "education"
        )
        assert result["reality_score"] < 40, f"Got {result['reality_score']}"
        assert result["severity"] in {"Critical", "Caution"}

    def test_realistic_upsc_scores_higher(self):
        result = compute_reality_score(
            "I want to crack UPSC in 3 years studying 10 hours a day", "education"
        )
        assert result["reality_score"] > 50

    def test_output_has_required_keys(self):
        result = compute_reality_score(
            "I want to crack JEE in 2 years studying 8 hours a day", "education"
        )
        assert "reality_score" in result
        assert "severity" in result
        assert "gaps" in result
        assert "shap_values" in result

    def test_score_in_valid_range(self):
        result = compute_reality_score(
            "I want to prepare for CAT for 2 years", "education"
        )
        assert 0 <= result["reality_score"] <= 100


class TestStartupScoring:
    def test_unicorn_claim_scores_very_low(self):
        result = compute_reality_score(
            "I will start a startup and become a unicorn in 2 years", "startup"
        )
        assert result["reality_score"] < 50

    def test_reasonable_startup_goal(self):
        result = compute_reality_score(
            "I will validate my startup idea in 3 months and get first revenue in 9 months", "startup"
        )
        # Should score better than unicorn claim
        unicorn = compute_reality_score("I will be a unicorn in 1 year", "startup")
        assert result["reality_score"] > unicorn["reality_score"]


class TestCareerScoring:
    def test_unrealistic_salary_scores_low(self):
        result = compute_reality_score(
            "I expect 50 LPA straight out of a tier-3 college", "career"
        )
        assert result["reality_score"] < 50

    def test_realistic_salary_scores_higher(self):
        unrealistic = compute_reality_score(
            "I expect 50 LPA from tier-3 college", "career"
        )
        realistic = compute_reality_score(
            "I want to earn 4 LPA in my first job from a tier-3 college", "career"
        )
        assert realistic["reality_score"] > unrealistic["reality_score"]


class TestFinanceScoring:
    def test_fno_trading_scores_low(self):
        result = compute_reality_score(
            "I will earn 1 crore from F&O trading in my first year", "finance"
        )
        assert result["reality_score"] < 50

    def test_crypto_claim_scores_low(self):
        result = compute_reality_score(
            "I will 10x my money through crypto in 6 months", "finance"
        )
        assert result["reality_score"] < 60


class TestFitnessScoring:
    def test_30_day_sixpack_scores_low(self):
        result = compute_reality_score(
            "I will get six pack abs in 30 days without changing my diet", "fitness"
        )
        assert result["reality_score"] < 40
        assert result["severity"] in {"Critical", "Caution"}

    def test_realistic_fitness_goal_scores_higher(self):
        delusional = compute_reality_score(
            "I will lose 20 kg in 1 month", "fitness"
        )
        realistic = compute_reality_score(
            "I will lose 8 kg over 4 months by training 5 days a week", "fitness"
        )
        assert realistic["reality_score"] > delusional["reality_score"]


class TestSeverityLabels:
    @pytest.mark.parametrize("goal,domain", [
        ("I will crack UPSC in 1 month with 1 hour of study", "education"),
        ("I will be a unicorn in 6 months", "startup"),
        ("I want 100 LPA from tier-3 college", "career"),
    ])
    def test_extreme_goals_are_critical_or_caution(self, goal, domain):
        result = compute_reality_score(goal, domain)
        assert result["severity"] in {"Critical", "Caution"}, (
            f"Expected Critical/Caution for '{goal}', got {result['severity']} (score={result['reality_score']})"
        )

    def test_shap_values_sorted_by_impact(self):
        result = compute_reality_score(
            "I will crack UPSC in 6 months studying 3 hours a day", "education"
        )
        impacts = [abs(s["impact"]) for s in result["shap_values"]]
        assert impacts == sorted(impacts, reverse=True), "SHAP values should be sorted by absolute impact"
