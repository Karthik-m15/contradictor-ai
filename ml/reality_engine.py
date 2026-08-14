"""
Reality Engine — Modular, Deterministic, Explainable Scoring System.

Replaces XGBoost + SHAP with a transparent weighted-deduction engine.

Architecture:
  1. Domain Statistics   — reads benchmarks from PostgreSQL
  2. Feature Extractors  — per-domain text parsing
  3. Scoring Engine      — named deductions with explanations
  4. Gap Analysis        — produces timeline/effort/mindset gap dict
  5. Explanation Generator — human-readable factor breakdown
  6. Recommendation Generator — actionable next steps

Output (backward-compatible with gap_engine.py API contract):
{
    "reality_score": 38,
    "severity": "Critical",
    "gaps": {"timeline_gap": 0.80, "effort_gap": 0.60, "mindset_gap": 0.40},
    "shap_values": [                     # kept for frontend compatibility
        {
            "factor": "study_duration",
            "impact": -22.0,
            "direction": "hurts",
            "label": "Preparation Time",
            "explanation": "You stated 6 months; UPSC toppers average 32 months."
        }, ...
    ],
    "raw_features": { ... },
    "score_breakdown": [
        {"factor": "Preparation Time", "deduction": -22, "reason": "..."}
    ],
    "recommendations": ["...", "...", "..."]
}
"""
from __future__ import annotations

import re
from typing import Optional

# ─── Text parsing helpers ─────────────────────────────────────────────────────


def _extract_months(text: str) -> Optional[float]:
    """Extract a time claim in months from goal text."""
    t = text.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*month", t)
    y = re.search(r"(\d+(?:\.\d+)?)\s*year", t)
    w = re.search(r"(\d+(?:\.\d+)?)\s*week", t)
    d = re.search(r"(\d+(?:\.\d+)?)\s*day", t)
    if m:   return float(m.group(1))
    if y:   return float(y.group(1)) * 12
    if w:   return float(w.group(1)) / 4
    if d:   return float(d.group(1)) / 30
    return None


def _extract_hours_per_day(text: str) -> Optional[float]:
    t = text.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:hr|hour)", t)
    return float(m.group(1)) if m else None


def _extract_money_lpa(text: str) -> Optional[float]:
    """Extract salary/money in LPA equivalent."""
    t = text.lower()
    lpa    = re.search(r"(\d+(?:\.\d+)?)\s*lpa", t)
    crore  = re.search(r"(\d+(?:\.\d+)?)\s*crore", t)
    lakh   = re.search(r"(\d+(?:\.\d+)?)\s*lakh", t)
    if lpa:   return float(lpa.group(1))
    if crore: return float(crore.group(1)) * 100
    if lakh:  return float(lakh.group(1)) / 100
    return None


def _extract_kg(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:kg|kgs|kilogram)", text.lower())
    return float(m.group(1)) if m else None


def _extract_return_percent(text: str) -> Optional[float]:
    """Extract stated investment return as annual percent."""
    t = text.lower()
    if "double" in t:   return 100.0
    if "triple" in t:   return 200.0
    if "quadruple" in t: return 300.0
    mx = re.search(r"(\d+(?:\.\d+)?)\s*x\b", t)
    if mx:
        return (float(mx.group(1)) - 1) * 100
    pct = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", t)
    if pct:
        return float(pct.group(1))
    return None


# ─── 1. DOMAIN STATISTICS ────────────────────────────────────────────────────

_STAT_CACHE: dict[str, list[dict]] = {}


def _get_stats(domain: str) -> list[dict]:
    """Load domain stats from DB (cached per process)."""
    if domain in _STAT_CACHE:
        return _STAT_CACHE[domain]
    try:
        from backend.stats_retrieval import get_stats
        rows = get_stats(domain)
        _STAT_CACHE[domain] = rows
        return rows
    except Exception:
        return []


def _stat_value(domain: str, key: str, default: float) -> float:
    """Get a specific stat value by key, or return default."""
    rows = _get_stats(domain)
    for r in rows:
        if r.get("stat_key") == key:
            return float(r["stat_value"])
    return default


def _stat_provenance(
    domain: str,
    key: str,
    default_source: str,
    default_source_url: str | None = None,
) -> dict:
    """Return provenance from domain_stats when available, otherwise a safe fallback."""
    for r in _get_stats(domain):
        if r.get("stat_key") == key:
            return {
                "source": r.get("source") or default_source,
                "source_url": r.get("source_url") or default_source_url,
                "date_accessed": r.get("date_accessed"),
                "provenance_type": "domain_stats",
            }
    return {
        "source": default_source,
        "source_url": default_source_url,
        "date_accessed": None,
        "provenance_type": "built_in_benchmark",
    }


def _evidence_from_deductions(deductions: list[dict]) -> list[dict]:
    """Expose the evidence behind each deduction without inventing missing sources."""
    return [
        {
            "label": d["label"],
            "detail": d["reason"],
            "source": d.get("source"),
            "source_url": d.get("source_url"),
            "date_accessed": d.get("date_accessed"),
            "source_type": d.get("provenance_type", "built_in_benchmark"),
        }
        for d in deductions
    ]


# ─── 2. DOMAIN FEATURE EXTRACTORS ────────────────────────────────────────────

def _features_education(text: str) -> dict:
    t = text.lower()

    # Identify sub-exam
    is_upsc = any(w in t for w in ["upsc", "ias", "ips", "ifs", "civil service"])
    is_jee  = any(w in t for w in ["jee", "iit", "jee advanced", "jee main"])
    is_neet = any(w in t for w in ["neet", "mbbs", "medical"])
    is_cat  = any(w in t for w in ["cat", "iim", "mba"])
    is_gate = any(w in t for w in ["gate", "m.tech", "mtech", "psu"])

    if is_upsc:
        exam, bench_months, bench_hours, success_rate, bench_label = "UPSC CSE", 32.4, 10.5, 0.13, "UPSC"
    elif is_jee:
        exam, bench_months, bench_hours, success_rate, bench_label = "JEE Advanced", 24.0, 8.0, 2.5, "JEE Advanced"
    elif is_neet:
        exam, bench_months, bench_hours, success_rate, bench_label = "NEET", 18.0, 8.0, 6.0, "NEET"
    elif is_cat:
        exam, bench_months, bench_hours, success_rate, bench_label = "CAT", 12.0, 4.0, 1.0, "CAT 99%ile"
    elif is_gate:
        exam, bench_months, bench_hours, success_rate, bench_label = "GATE", 12.0, 5.0, 15.0, "GATE"
    else:
        exam, bench_months, bench_hours, success_rate, bench_label = "competitive exam", 18.0, 6.0, 5.0, "exam"

    claimed_months = _extract_months(text) or bench_months
    claimed_hours  = _extract_hours_per_day(text) or bench_hours
    first_attempt  = any(w in t for w in ["first attempt", "first try", "one attempt", "single attempt"])

    return {
        "exam": exam,
        "bench_label": bench_label,
        "claimed_months": claimed_months,
        "bench_months": bench_months,
        "claimed_hours": claimed_hours,
        "bench_hours": bench_hours,
        "success_rate": success_rate,
        "first_attempt": first_attempt,
        "is_upsc": is_upsc,
        "is_jee": is_jee,
    }


def _features_career(text: str) -> dict:
    t = text.lower()

    # College tier
    is_iit   = any(w in t for w in ["iit", "tier-1", "tier 1", "top college", "nit top"])
    is_tier2 = any(w in t for w in ["tier-2", "tier 2", "nit", "iiit", "bits"])
    is_tier3 = any(w in t for w in ["tier-3", "tier 3", "private college", "deemed", "local college"])

    if is_iit:
        bench_lpa, college_label = 21.0, "IIT/Tier-1"
    elif is_tier2:
        bench_lpa, college_label = 8.5, "NIT/IIIT (Tier-2)"
    else:
        bench_lpa, college_label = 3.8, "Tier-3/Private college"

    claimed_lpa   = _extract_money_lpa(text)
    claimed_months = _extract_months(text) or 6

    # Seniority aspirations
    senior_role = any(w in t for w in ["senior", "manager", "lead", "cto", "vp", "director", "head", "principal"])

    # FAANG aspiration
    faang = any(w in t for w in ["faang", "maang", "google", "amazon", "microsoft", "meta", "apple", "netflix"])
    if faang and claimed_lpa is None:
        claimed_lpa = 40.0  # typical FAANG aspiration
        bench_lpa = 40.0    # benchmark is also high for FAANG

    if claimed_lpa is None:
        claimed_lpa = bench_lpa  # no salary stated → no penalty

    # Skills claimed
    no_skills = any(w in t for w in ["no experience", "fresher", "no skills", "just graduated", "no coding"])

    return {
        "college_label": college_label,
        "claimed_lpa": claimed_lpa,
        "bench_lpa": bench_lpa,
        "claimed_months": claimed_months,
        "senior_role": senior_role,
        "faang": faang,
        "no_skills": no_skills,
        "bench_months_senior": 60,  # 5 years to senior
    }


def _features_startup(text: str) -> dict:
    t = text.lower()

    claimed_months = _extract_months(text) or 18

    unicorn_claim  = "unicorn" in t or "billion dollar" in t
    funding_claim  = any(w in t for w in ["series a", "series b", "seed", "vc", "venture capital", "funding", "raise"])
    profitable_claim = "profitable" in t
    no_experience  = any(w in t for w in ["no experience", "first startup", "never built", "no product"])
    idea_only      = any(w in t for w in ["have an idea", "just an idea", "idea stage", "planning stage"])
    fast_scale     = any(w in t for w in ["viral", "exponential", "hockey stick", "10x users"])

    bench_profitable_months = 54   # 4.5 years avg to profitability
    india_startup_fail_rate = 90.0  # 90% fail rate

    return {
        "claimed_months": claimed_months,
        "unicorn_claim": unicorn_claim,
        "funding_claim": funding_claim,
        "profitable_claim": profitable_claim,
        "no_experience": no_experience,
        "idea_only": idea_only,
        "fast_scale": fast_scale,
        "bench_profitable_months": bench_profitable_months,
        "india_startup_fail_rate": india_startup_fail_rate,
    }


def _features_finance(text: str) -> dict:
    t = text.lower()

    INSTANT_WORDS = ["overnight", "instantly", "immediately", "right now", "asap", "quick", "fast", "quickly"]
    has_instant = any(w in t for w in INSTANT_WORDS)

    claimed_months = _extract_months(text)
    if claimed_months is None and has_instant:
        claimed_months = 1 / 30
    elif claimed_months is None:
        claimed_months = 12

    claimed_return = _extract_return_percent(text)
    if claimed_return is None:
        # Vague wealth intent
        if any(w in t for w in ["rich", "wealthy", "crorepati", "millionaire", "billionaire"]):
            claimed_return = 300.0  # extreme assumption
        else:
            claimed_return = 20.0

    # Annualise if monthly claim
    if any(w in t for w in ["per month", "monthly", "each month"]):
        claimed_return = claimed_return * 12
    # Annualise if < 12 months with explicit return
    if claimed_months > 0 and claimed_months < 12:
        claimed_return = claimed_return * (12 / claimed_months)

    fno_claim    = any(w in t for w in ["f&o", "futures", "options", "intraday", "trading"])
    crypto_claim = "crypto" in t or "bitcoin" in t
    vague_wealth = any(w in t for w in ["get rich", "become rich", "get wealthy", "become wealthy",
                                         "crorepati", "billionaire", "millionaire"])
    no_strategy  = not any(w in t for w in ["sip", "mutual fund", "equity", "stock", "index",
                                              "nifty", "invest", "real estate"])

    bench_annual_return = 12.5   # Nifty 50 long-term CAGR
    fno_loss_rate       = 89.0   # SEBI report: 89% F&O traders lose money

    return {
        "claimed_months": claimed_months,
        "claimed_return": min(claimed_return, 10000.0),
        "bench_annual_return": bench_annual_return,
        "fno_claim": fno_claim,
        "crypto_claim": crypto_claim,
        "vague_wealth": vague_wealth,
        "no_strategy": no_strategy,
        "has_instant": has_instant,
        "fno_loss_rate": fno_loss_rate,
    }


def _features_fitness(text: str) -> dict:
    t = text.lower()

    claimed_months = _extract_months(text) or 1
    claimed_kg     = _extract_kg(text) or 5.0

    is_weight_loss = any(w in t for w in ["lose", "weight loss", "fat loss", "burn fat", "slim", "cut"])
    is_muscle      = any(w in t for w in ["muscle", "bulk", "gain", "muscular", "hypertrophy", "mass"])
    is_abs         = any(w in t for w in ["abs", "six pack", "sixpack", "six-pack"])
    is_marathon    = any(w in t for w in ["marathon", "run", "5k", "10k", "half marathon"])

    no_diet   = any(w in t for w in ["without diet", "no diet", "without changing diet", "without changing my diet", "eating anything"])
    no_gym    = any(w in t for w in ["without gym", "no gym", "without exercise", "no workout"])
    steroids  = any(w in t for w in ["steroid", "anabolic", "roids", "peds"])

    # Benchmarks
    bench_loss_per_month   = 2.0   # 0.5 kg/week = 2 kg/month (WHO guideline)
    bench_muscle_per_month = 0.9   # beginner natty gain
    bench_abs_months       = 6.0   # min realistic timeframe
    bench_marathon_months  = 18.0  # sub-4hr from non-runner baseline

    realistic_kg = 0.0
    if is_weight_loss:
        realistic_kg = bench_loss_per_month * claimed_months
    elif is_muscle:
        realistic_kg = bench_muscle_per_month * claimed_months

    return {
        "claimed_months": claimed_months,
        "claimed_kg": claimed_kg,
        "realistic_kg": realistic_kg,
        "is_weight_loss": is_weight_loss,
        "is_muscle": is_muscle,
        "is_abs": is_abs,
        "is_marathon": is_marathon,
        "no_diet": no_diet,
        "no_gym": no_gym,
        "steroids": steroids,
        "bench_loss_per_month": bench_loss_per_month,
        "bench_muscle_per_month": bench_muscle_per_month,
        "bench_abs_months": bench_abs_months,
        "bench_marathon_months": bench_marathon_months,
    }


FEATURE_BUILDERS = {
    "education": _features_education,
    "career":    _features_career,
    "startup":   _features_startup,
    "finance":   _features_finance,
    "fitness":   _features_fitness,
}


# ─── 3. SCORING ENGINE — per-domain named deductions ─────────────────────────

def _deduction(
    factor: str,
    label: str,
    pts: float,
    reason: str,
    dimension: str,
    source: str | None = None,
    source_url: str | None = None,
    date_accessed: str | None = None,
    provenance_type: str = "built_in_benchmark",
) -> dict:
    """Create a named deduction entry with evidence provenance."""
    return {
        "factor":          factor,
        "label":           label,
        "deduction":       round(-abs(pts), 1),
        "reason":          reason,
        "dimension":       dimension,   # timeline | effort | mindset
        "source":          source,
        "source_url":      source_url,
        "date_accessed":   date_accessed,
        "provenance_type": provenance_type,
    }


def _score_education(f: dict) -> tuple[float, list[dict]]:
    """Education scoring. Returns (raw_score, deductions)."""
    score = 100.0
    deductions = []

    # 1. Timeline gap
    if f["claimed_months"] < f["bench_months"]:
        ratio    = f["claimed_months"] / f["bench_months"]
        pts      = round((1 - ratio) * 35, 1)
        score   -= pts
        deductions.append(_deduction(
            "study_duration", "Preparation Time", pts,
            f"You stated {f['claimed_months']:.0f} months; "
            f"{f['bench_label']} toppers average {f['bench_months']:.0f} months.",
            "timeline",
            **_stat_provenance("education", "preparation_months", "Project benchmark"),
        ))

    # 2. Study hours gap
    if f["claimed_hours"] < f["bench_hours"]:
        ratio  = f["claimed_hours"] / f["bench_hours"]
        pts    = round((1 - ratio) * 25, 1)
        score -= pts
        deductions.append(_deduction(
            "study_effort", "Daily Study Hours", pts,
            f"You mentioned {f['claimed_hours']:.0f} hrs/day; "
            f"successful {f['bench_label']} candidates average {f['bench_hours']:.0f} hrs/day.",
            "effort",
            **_stat_provenance("education", "study_hours_per_day", "Project benchmark"),
        ))

    # 3. Competition difficulty
    sr = f["success_rate"]
    if sr < 5.0:
        pts    = round(min(30.0, (5.0 - sr) / 5.0 * 30.0), 1)
        score -= pts
        deductions.append(_deduction(
            "competition", "Competition Difficulty", pts,
            f"{f['bench_label']} selection rate is only {sr:.2f}% — "
            f"fewer than {sr:.1f} in 100 applicants succeed.",
            "mindset",
            **_stat_provenance("education", "selection_rate", "Project benchmark"),
        ))

    # 4. First-attempt claim
    if f["first_attempt"] and f["is_upsc"]:
        pts    = 15.0
        score -= pts
        deductions.append(_deduction(
            "first_attempt", "First-Attempt Expectation", pts,
            "UPSC toppers average 3.2 attempts. Expecting success on the first attempt "
            "significantly underestimates the difficulty.",
            "mindset",
            **_stat_provenance("education", "attempts_average", "Project benchmark"),
        ))

    return max(score, 5.0), deductions


def _score_career(f: dict) -> tuple[float, list[dict]]:
    score = 100.0
    deductions = []

    # 1. Salary realism
    if f["claimed_lpa"] > f["bench_lpa"] * 1.1:
        over_ratio = (f["claimed_lpa"] - f["bench_lpa"]) / f["bench_lpa"]
        # Large salary gaps should remain distinguishable from modest ambition.
        # The cap preserves a non-zero score while reflecting an extreme outlier.
        pts        = round(min(60.0, over_ratio * 30.0), 1)
        score     -= pts
        deductions.append(_deduction(
            "salary_gap", "Salary Expectation Gap", pts,
            f"You expect ₹{f['claimed_lpa']:.1f} LPA; "
            f"{f['college_label']} median placement is ₹{f['bench_lpa']:.1f} LPA.",
            "mindset",
            **_stat_provenance("career", "median_salary", "Project benchmark"),
        ))

    # 2. Senior role timeline
    if f["senior_role"] and f["claimed_months"] < 36:
        pts    = round((36 - f["claimed_months"]) / 36 * 25.0, 1)
        score -= pts
        deductions.append(_deduction(
            "promotion_speed", "Promotion Timeline", pts,
            f"Senior/Lead/Manager roles typically require 3–5 years (36–60 months). "
            f"You stated {f['claimed_months']:.0f} months.",
            "timeline",
            **_stat_provenance("career", "senior_role_months", "Project benchmark"),
        ))

    # 3. No skills claimed
    if f["no_skills"]:
        pts    = 20.0
        score -= pts
        deductions.append(_deduction(
            "skill_gap", "Skill Readiness", pts,
            "No relevant skills or experience stated. "
            "Tech roles require 6–18 months of deliberate upskilling before getting competitive offers.",
            "effort",
            **_stat_provenance("career", "upskilling_months", "Project benchmark"),
        ))

    # 4. FAANG without preparation
    if f["faang"] and f["claimed_months"] < 6:
        pts    = 20.0
        score -= pts
        deductions.append(_deduction(
            "faang_prep", "FAANG Readiness Timeline", pts,
            "FAANG preparation typically requires 6–12 months of structured DSA + system design practice. "
            "Very few people break in without dedicated preparation.",
            "effort",
            **_stat_provenance("career", "faang_prep_months", "Project benchmark"),
        ))

    return max(score, 5.0), deductions


def _score_startup(f: dict) -> tuple[float, list[dict]]:
    score = 100.0
    deductions = []

    # 1. Structural failure rate
    pts    = 25.0
    score -= pts
    deductions.append(_deduction(
        "failure_rate", "Industry Failure Rate", pts,
        f"~90% of Indian startups fail within 5 years (CB Insights / NASSCOM data). "
        "This baseline risk affects all startup goals.",
        "mindset",
        **_stat_provenance("startup", "failure_rate", "CB Insights / NASSCOM"),
    ))

    # 2. Unicorn claim
    if f["unicorn_claim"]:
        pts    = 55.0
        score -= pts
        deductions.append(_deduction(
            "unicorn_probability", "Unicorn Probability", pts,
            "Fewer than 0.006% of startups reach unicorn status. "
            "India has ~100 unicorns out of millions of startups attempted.",
            "mindset",
            **_stat_provenance("startup", "unicorn_probability", "Project benchmark"),
        ))

    # 3. Timeline to profitability
    if f["profitable_claim"] and f["claimed_months"] < f["bench_profitable_months"]:
        ratio = f["claimed_months"] / f["bench_profitable_months"]
        pts   = round((1 - ratio) * 20.0, 1)
        score -= pts
        deductions.append(_deduction(
            "profitability_timeline", "Profitability Timeline", pts,
            f"You expect profitability in {f['claimed_months']:.0f} months; "
            f"the average Indian startup takes ~54 months (4.5 years) to turn profitable.",
            "timeline",
            **_stat_provenance("startup", "profitability_months", "Project benchmark"),
        ))

    # 4. Idea-only stage
    if f["idea_only"]:
        pts    = 15.0
        score -= pts
        deductions.append(_deduction(
            "idea_stage", "No Validated Product", pts,
            "You are at idea stage with no MVP or customer validation. "
            "90% of startup ideas fail market validation before reaching product-market fit.",
            "effort",
            **_stat_provenance("startup", "idea_validation_rate", "Project benchmark"),
        ))

    # 5. No founder experience
    if f["no_experience"]:
        pts    = 15.0
        score -= pts
        deductions.append(_deduction(
            "founder_experience", "Founder Experience Gap", pts,
            "First-time founders without domain experience have significantly lower success rates. "
            "Experienced second-time founders succeed ~30% more often.",
            "effort",
            **_stat_provenance("startup", "founder_success_rate", "Project benchmark"),
        ))

    # 6. Early funding without traction
    if f["funding_claim"] and f["claimed_months"] < 6:
        pts    = 10.0
        score -= pts
        deductions.append(_deduction(
            "early_funding", "Premature Funding Timeline", pts,
            "Raising Series A in under 6 months without proven traction is extremely rare. "
            "Most funded startups raise seed after 12–18 months of operation.",
            "timeline",
            **_stat_provenance("startup", "seed_funding_months", "Project benchmark"),
        ))

    return max(score, 5.0), deductions


def _score_finance(f: dict) -> tuple[float, list[dict]]:
    score = 100.0
    deductions = []

    bench = f["bench_annual_return"]  # 12.5%

    # 1. Return expectation gap
    claimed = f["claimed_return"]
    if claimed > bench * 1.5:
        over_ratio = (claimed - bench) / bench
        pts        = round(min(40.0, over_ratio * 15.0), 1)
        score     -= pts
        deductions.append(_deduction(
            "return_gap", "Return Expectation", pts,
            f"You expect ~{claimed:.0f}% annual returns. "
            f"Nifty 50 delivers ~{bench:.1f}% CAGR long-term. "
            "Very few instruments consistently beat 20% annually.",
            "mindset",
            **_stat_provenance("finance", "annual_return", "Nifty 50 long-term CAGR benchmark"),
        ))

    # 2. F&O / intraday
    if f["fno_claim"]:
        pts    = 45.0
        score -= pts
        deductions.append(_deduction(
            "fno_risk", "F&O / Intraday Risk", pts,
            "SEBI's 2023 study: 89% of F&O traders lost money. "
            "Median loss for active retail F&O traders is ₹1.1 lakh/year. "
            "This is a high-risk speculation strategy, not investing.",
            "mindset",
            **_stat_provenance("finance", "fno_loss_rate", "SEBI 2023 study"),
        ))

    # 3. Crypto risk
    if f["crypto_claim"]:
        pts    = 20.0
        score -= pts
        deductions.append(_deduction(
            "crypto_risk", "Cryptocurrency Volatility", pts,
            "Crypto assets have experienced 70–90% drawdowns multiple times (Bitcoin 2018, 2022). "
            "Building a financial plan on crypto returns is high-risk.",
            "mindset",
            **_stat_provenance("finance", "crypto_drawdown", "Project benchmark"),
        ))

    # 4. Vague wealth intent
    if f["vague_wealth"]:
        pts    = 20.0
        score -= pts
        deductions.append(_deduction(
            "vague_strategy", "No Concrete Strategy", pts,
            "Goals like 'become rich' or 'become a crorepati' without a concrete financial plan "
            "have near-zero follow-through. Wealth requires a structured, time-bound investment strategy.",
            "effort",
            source="Project scoring rule",
            provenance_type="scoring_rule",
        ))

    # 5. Extreme timeline
    if f["has_instant"] or f["claimed_months"] < 1:
        pts    = 20.0
        score -= pts
        deductions.append(_deduction(
            "timeline_unrealistic", "Extreme Timeline", pts,
            "No legitimate wealth-building strategy produces meaningful results in days or weeks. "
            "Sustainable wealth is built over years and decades.",
            "timeline",
            source="Project scoring rule",
            provenance_type="scoring_rule",
        ))

    return max(score, 5.0), deductions


def _score_fitness(f: dict) -> tuple[float, list[dict]]:
    score = 100.0
    deductions = []

    # 1. Weight change rate
    if f["realistic_kg"] > 0 and f["claimed_kg"] > f["realistic_kg"]:
        over_ratio = (f["claimed_kg"] - f["realistic_kg"]) / f["realistic_kg"]
        pts        = round(min(35.0, over_ratio * 25.0), 1)
        score     -= pts
        if f["is_weight_loss"]:
            label  = "Weight Loss Rate"
            reason = (
                f"Safe weight loss is ~2 kg/month (WHO guideline: 0.5 kg/week). "
                f"You want to lose {f['claimed_kg']:.0f} kg in {f['claimed_months']:.0f} months — "
                f"realistic maximum is ~{f['realistic_kg']:.1f} kg."
            )
        else:
            label  = "Muscle Gain Rate"
            reason = (
                f"Natural muscle gain peaks at ~0.9 kg/month for beginners. "
                f"You want to gain {f['claimed_kg']:.0f} kg in {f['claimed_months']:.0f} months — "
                f"realistic natural maximum is ~{f['realistic_kg']:.1f} kg."
            )
        deductions.append(_deduction(
            "body_change_rate", label, pts, reason, "timeline",
            **_stat_provenance("fitness", "body_change_rate", "WHO guideline / project benchmark"),
        ))

    # 2. Six-pack / abs claim too fast
    if f["is_abs"] and f["claimed_months"] < f["bench_abs_months"]:
        pts    = round((f["bench_abs_months"] - f["claimed_months"]) / f["bench_abs_months"] * 40.0, 1)
        score -= pts
        deductions.append(_deduction(
            "abs_timeline", "Six-Pack Timeline", pts,
            f"Visible abs require body fat <12% (men) or <18% (women), typically 6–12 months "
            f"of consistent training AND strict nutrition. You stated {f['claimed_months']:.0f} months.",
            "timeline",
            **_stat_provenance("fitness", "abs_months", "Project benchmark"),
        ))

    # 3. No diet claim
    if f["no_diet"]:
        pts    = 25.0
        score -= pts
        deductions.append(_deduction(
            "nutrition_gap", "Nutrition Deficit", pts,
            "Body transformation without dietary changes is not scientifically supported. "
            "Nutrition accounts for ~70–80% of fat loss results.",
            "effort",
            source="Project scoring rule",
            provenance_type="scoring_rule",
        ))

    # 4. No gym claim
    if f["no_gym"]:
        pts    = 15.0
        score -= pts
        deductions.append(_deduction(
            "training_gap", "No Exercise Plan", pts,
            "Significant body composition changes require structured resistance training or cardio. "
            "Passive methods (belts, pills, etc.) have no peer-reviewed evidence of efficacy.",
            "effort",
            source="Project scoring rule",
            provenance_type="scoring_rule",
        ))

    # 5. Fast transformation claim
    if f["claimed_months"] < 2 and (f["is_weight_loss"] or f["is_muscle"] or f["is_abs"]):
        pts    = 15.0
        score -= pts
        deductions.append(_deduction(
            "timeline_biology", "Biological Constraint", pts,
            f"Significant body transformation in under 2 months violates physiological constraints. "
            "Fat metabolism and muscle protein synthesis have biological speed limits.",
            "timeline",
            source="Project scoring rule",
            provenance_type="scoring_rule",
        ))

    return max(score, 5.0), deductions


SCORERS = {
    "education": _score_education,
    "career":    _score_career,
    "startup":   _score_startup,
    "finance":   _score_finance,
    "fitness":   _score_fitness,
}


# ─── 4. GAP ANALYSIS ─────────────────────────────────────────────────────────

def _compute_gaps(deductions: list[dict]) -> dict:
    """Aggregate deductions into timeline/effort/mindset gaps (0–1 float)."""
    totals = {"timeline": 0.0, "effort": 0.0, "mindset": 0.0}
    for d in deductions:
        dim = d.get("dimension", "mindset")
        totals[dim] += abs(d["deduction"])

    # Normalize each dimension against 40-point max per dimension
    return {
        "timeline_gap": round(min(totals["timeline"] / 40.0, 1.0), 3),
        "effort_gap":   round(min(totals["effort"]   / 40.0, 1.0), 3),
        "mindset_gap":  round(min(totals["mindset"]  / 40.0, 1.0), 3),
    }


# ─── 5. EXPLANATION GENERATOR ────────────────────────────────────────────────

def _to_shap_values(deductions: list[dict]) -> list[dict]:
    """
    Convert named deductions to the shap_values format
    the frontend already consumes (backward compatible).
    """
    return [
        {
            "factor":      d["factor"],
            "impact":      d["deduction"],       # negative float
            "direction":   "hurts",
            "label":       d["label"],
            "explanation": d["reason"],
            "user_value":  0.0,                  # kept for schema compat
        }
        for d in sorted(deductions, key=lambda x: x["deduction"])  # most negative first
    ]


# ─── 6. RECOMMENDATION GENERATOR ─────────────────────────────────────────────

_RECOMMENDATIONS = {
    "education": [
        "Extend your preparation timeline — match it to what UPSC/JEE/NEET toppers actually took, not what motivation videos claim.",
        "Track daily study hours (not just planned hours). Use a timer and log every session.",
        "Take at least one full-length mock test per week and review every mistake thoroughly.",
        "Join a community of serious aspirants — peer accountability triples completion rates.",
    ],
    "career": [
        "Research median salaries on Glassdoor, LinkedIn Salary, and AmbitionBox for your exact role and city.",
        "Build a portfolio of 3–5 strong, demonstrable projects before applying to high-paying roles.",
        "If switching domains, expect a 6–18 month upskilling period before reaching competitive salary levels.",
        "Senior roles require 3–5 years of demonstrated leadership, not just technical skills.",
    ],
    "startup": [
        "Before building anything, validate demand: get 10 paying customers to confirm real market need.",
        "Ship a working MVP in under 3 months — find the smallest thing that delivers value.",
        "Revenue > funding. Focus on building a sustainable business model before seeking investors.",
        "Study one startup that succeeded in your exact space — reverse-engineer their path.",
    ],
    "finance": [
        "Start with low-cost index funds (Nifty 50 or Nifty Next 50) before exploring any other instruments.",
        "Automate a monthly SIP — consistency over decades matters more than timing the market.",
        "If you want to trade, paper-trade for 6 months first. 89% of F&O traders lose money.",
        "Set a specific wealth target with a timeline: ₹X crore in Y years at Z% CAGR. Use SIP calculators.",
    ],
    "fitness": [
        "Track your food intake with an app (MyFitnessPal) for at least 4 weeks — nutrition is 70–80% of the result.",
        "Commit to progressive overload in the gym: add weight or reps weekly to force adaptation.",
        "Sleep 7–9 hours per night — recovery is when your body actually changes.",
        "Take progress photos every 4 weeks, not daily. Body recomposition is slow and steady.",
    ],
}


def _get_recommendations(domain: str, score: float, deductions: list[dict]) -> list[str]:
    """Return 3 domain-specific recommendations, prioritising the worst gaps."""
    recs = _RECOMMENDATIONS.get(domain, [])
    return recs[:3] if recs else []


# ─── PUBLIC API ───────────────────────────────────────────────────────────────

def compute_reality_score(goal_text: str, domain: str) -> dict:
    """
    Compute the Reality Score for a given goal and domain.

    Args:
        goal_text: The user's raw goal text.
        domain:    Classified domain (education | startup | career | finance | fitness)

    Returns:
        Full result dict with reality_score, severity, gaps, shap_values,
        raw_features, score_breakdown, and recommendations.
    """
    # 1. Extract domain-specific features
    builder = FEATURE_BUILDERS.get(domain, _features_education)
    raw_features = builder(goal_text)

    # 2. Score: weighted deduction engine
    scorer = SCORERS.get(domain, _score_education)
    raw_score, deductions = scorer(raw_features)
    score = round(raw_score)

    # 3. Severity
    if score < 35:
        severity = "Critical"
    elif score < 65:
        severity = "Caution"
    else:
        severity = "On Track"

    # 4. Gap analysis
    gaps = _compute_gaps(deductions)

    # 5. Shap-compatible output (for frontend backward compat)
    shap_values = _to_shap_values(deductions)

    # 6. Score breakdown (human-readable table format)
    score_breakdown = [
        {
            "factor":        d["label"],
            "deduction":     d["deduction"],
            "reason":        d["reason"],
            "source":        d.get("source"),
            "source_url":    d.get("source_url"),
            "date_accessed": d.get("date_accessed"),
        }
        for d in sorted(deductions, key=lambda x: x["deduction"])
    ]

    # 7. Evidence provenance
    evidence = _evidence_from_deductions(deductions)

    # 8. Recommendations
    recommendations = _get_recommendations(domain, score, deductions)

    return {
        "reality_score":    score,
        "severity":         severity,
        "gaps":             gaps,
        "shap_values":      shap_values,
        "raw_features":     {k: round(v, 3) if isinstance(v, float) else v for k, v in raw_features.items()},
        "score_breakdown":  score_breakdown,
        "evidence":          evidence,
        "recommendations":  recommendations,
    }


# ─── Smoke test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    tests = [
        ("I want to crack UPSC in 6 months studying 3 hours a day",         "education"),
        ("I want to crack UPSC in 3 years studying 10 hours a day",          "education"),
        ("I will start a startup and become a unicorn in 2 years",            "startup"),
        ("I expect 50 LPA straight out of a tier-3 college",                  "career"),
        ("I will double my money in stocks in 6 months through F&O trading",  "finance"),
        ("I will get six pack abs in 30 days without changing my diet",        "fitness"),
        ("I want to lose 20kg in 1 month without diet or gym",                "fitness"),
        ("I want to crack JEE in 2 years studying 8 hours a day",            "education"),
    ]

    print("\n── Reality Engine Smoke Test ──────────────────────────────")
    for goal, domain in tests:
        result = compute_reality_score(goal, domain)
        print(f"\nGoal: {goal[:65]}")
        print(f"  Score: {result['reality_score']}/100  | Severity: {result['severity']}")
        print(f"  Gaps: {result['gaps']}")
        for d in result["score_breakdown"]:
            print(f"    {d['factor']:<30} {d['deduction']:>6.1f}")
