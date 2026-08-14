"""Structured, deterministic decision stress-testing layer.

This module deliberately does not present itself as a predictive ML model.  It
turns the existing classifier output and transparent scoring deductions into a
repeatable adversarial review that the UI can render as distinct sections.
"""
from __future__ import annotations

import re
from typing import Any, Optional
def _timeline(text: str) -> str:
    match = re.search(r"\b(\d+(?:\.\d+)?)\s*(days?|weeks?|months?|years?)\b", text, re.I)
    return match.group(0) if match else "Not specified"


def _gap_label(score: int) -> str:
    if score < 35:
        return "Very High"
    if score < 50:
        return "High"
    if score < 65:
        return "Moderate"
    return "Low"


def _risk_level(deduction: float) -> str:
    if abs(deduction) >= 20:
        return "High"
    if abs(deduction) >= 10:
        return "Medium"
    return "Low"

def _build_contradiction(
    factor: dict[str, Any],
    goal_text: str,
    domain: str,
) -> dict[str, str]:
    """
    Convert a scoring factor into a domain-aware contradiction.

    The function does not create new evidence. It only interprets the
    deterministic evidence already produced by the Reality Engine.
    """
    factor_name = factor.get("factor", "Unknown factor")
    reason = factor.get(
        "reason",
        "The available evidence does not clearly support the claim.",
    )

    factor_lower = factor_name.lower()
    domain_lower = domain.lower()

    # Career-specific contradictions
    if domain_lower == "career":
        if "salary" in factor_lower or "lpa" in reason.lower():
            contradiction = (
                f"Your stated salary target is materially above the benchmark "
                f"identified by the scoring engine. The plan therefore needs "
                f"strong evidence that your specific profile can outperform "
                f"that benchmark."
            )
            challenge = (
                "What concrete evidence shows that your current skills, "
                "experience, role target, and market can support this salary "
                "within the stated timeline?"
            )
            proof_required = (
                "Show recent interview callbacks, relevant offers, "
                "role-specific salary data, or demonstrated skills that "
                "match positions at the target salary."
            )
        else:
            contradiction = (
                f"The career plan contains a constraint identified by the "
                f"scoring engine: {reason}"
            )
            challenge = (
                f"What measurable evidence would show that you can overcome "
                f"this career constraint within the stated timeline?"
            )
            proof_required = (
                "Provide measurable progress such as interviews, offers, "
                "completed milestones, or role-specific evidence."
            )

    # Education-specific contradictions
    elif domain_lower == "education":
        contradiction = (
            f"The education goal conflicts with the preparation constraint "
            f"identified by the scoring engine: {reason}"
        )
        challenge = (
            "What measurable evidence would prove that your current "
            "preparation pace is sufficient for the target outcome?"
        )
        proof_required = (
            "Use mock-test scores, syllabus completion, study-hour logs, "
            "or other measurable preparation milestones."
        )

    # Startup-specific contradictions
    elif domain_lower == "startup":
        contradiction = (
            f"The startup goal assumes an unusually strong outcome despite "
            f"the risk identified by the scoring engine: {reason}"
        )
        challenge = (
            "What evidence shows that this startup is progressing beyond "
            "the normal base-rate risk rather than simply assuming an "
            "exceptional outcome?"
        )
        proof_required = (
            "Show measurable traction such as paying customers, retention, "
            "revenue, validated demand, or repeatable growth."
        )

    # Finance-specific contradictions
    elif domain_lower == "finance":
        contradiction = (
            f"The financial target conflicts with the risk or return "
            f"constraint identified by the scoring engine: {reason}"
        )
        challenge = (
            "What evidence supports achieving the claimed financial outcome "
            "without relying on an unusually optimistic return assumption?"
        )
        proof_required = (
            "Provide a documented strategy, realistic benchmark, risk limits, "
            "and measurable historical or simulated results."
        )

    # Fitness-specific contradictions
    elif domain_lower == "fitness":
        contradiction = (
            f"The fitness goal conflicts with a physiological or execution "
            f"constraint identified by the scoring engine: {reason}"
        )
        challenge = (
            "What measurable evidence would show that the target is "
            "physiologically achievable within the stated timeline?"
        )
        proof_required = (
            "Use measurable progress such as body measurements, training "
            "performance, nutrition adherence, or other appropriate milestones."
        )

    # Safe fallback for future domains
    else:
        contradiction = (
            f"The plan depends on an assumption challenged by the available "
            f"evidence for {factor_name}: {reason}"
        )
        challenge = (
            f"What concrete evidence would show that the plan can overcome "
            f"the {factor_name.lower()} constraint?"
        )
        proof_required = (
            "Provide a measurable result, relevant benchmark, or other "
            "concrete evidence that directly addresses this constraint."
        )

    return {
        "factor": factor_name,
        "evidence": reason,
        "contradiction": contradiction,
        "challenge": challenge,
        "proof_required": proof_required,
    }

def _extract_target(goal_text: str, domain: str) -> Optional[str]:
    """
    Extract an explicit target/outcome from the user's statement.
    Returns None when no clear target is present.
    """
    text = goal_text.strip()

    # Career: salary target such as 15 LPA, ₹15 LPA, 15 lakh
    if domain == "career":
        match = re.search(
            r"(?:₹\s*)?(\d+(?:\.\d+)?)\s*(?:LPA|lpa|lakhs?|lakh)",
            text,
            re.IGNORECASE,
        )
        if match:
            return f"{match.group(1)} LPA"

        # Common career outcomes
        match = re.search(
            r"\b(?:get|land|secure|achieve)\s+(?:a|an)?\s*"
            r"([A-Za-z0-9₹$+\- ]{2,40}?)\s+job\b",
            text,
            re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()

    # Startup
    if domain == "startup":
        if re.search(r"\bunicorn\b", text, re.IGNORECASE):
            return "unicorn"

        if re.search(r"\bprofitable\b", text, re.IGNORECASE):
            return "profitable startup"

    # Finance
    if domain == "finance":
        match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*%",
            text,
            re.IGNORECASE,
        )
        if match:
            return f"{match.group(1)}% return"

        if re.search(r"\bfinancially independent\b", text, re.IGNORECASE):
            return "financial independence"

    # Education
    if domain == "education":
        if re.search(r"\bmaster\b|\bmastery\b", text, re.IGNORECASE):
            return "mastery"

        if re.search(r"\bcrack\b|\bclear\b", text, re.IGNORECASE):
            match = re.search(
                r"\b(?:crack|clear)\s+(.+?)(?:\s+in\s+|\s+within\s+|$)",
                text,
                re.IGNORECASE,
            )
            if match:
                return match.group(1).strip()

    # Fitness
    if domain == "fitness":
        if re.search(r"\bsix[- ]pack\b", text, re.IGNORECASE):
            return "six-pack abs"

        match = re.search(
            r"\blose\s+(\d+(?:\.\d+)?)\s*kg\b",
            text,
            re.IGNORECASE,
        )
        if match:
            return f"lose {match.group(1)} kg"

    return None


def _extract_goal(goal_text: str, domain: str) -> Optional[str]:
    """
    Extract the main outcome/goal from the user's statement.
    This is intentionally conservative and returns None when unclear.
    """
    text = goal_text.strip()

    if domain == "career":
        # Remove an explicitly stated salary target before extracting
        # the actual job/outcome.
        cleaned = re.sub(
            r"(?:₹\s*)?\d+(?:\.\d+)?\s*(?:LPA|lakh|lakhs)\b",
            "",
            text,
            flags=re.IGNORECASE,
        )

        match = re.search(
            r"\b(?:get|land|secure)\s+(?:a|an)?\s*(.+?)\s+job\b",
            cleaned,
            re.IGNORECASE,
        )

        if match:
            return f"{match.group(1).strip()} job"

        if re.search(r"\bsoftware job\b", cleaned, re.IGNORECASE):
            return "software job"

    if domain == "startup":
        if re.search(r"\bstartup\b", text, re.IGNORECASE):
            return "startup"

    if domain == "finance":
        if re.search(r"\bfinancially independent\b", text, re.IGNORECASE):
            return "financial independence"

        if re.search(r"\bdouble my money\b", text, re.IGNORECASE):
            return "double my money"

    if domain == "education":
        match = re.search(
            r"\b(?:crack|clear)\s+(.+?)(?:\s+in\s+|\s+within\s+|$)",
            text,
            re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()

        if re.search(r"\bmaster\b|\bmastery\b", text, re.IGNORECASE):
            return "mastery"

    if domain == "fitness":
        if re.search(r"\bsix[- ]pack\b", text, re.IGNORECASE):
            return "six-pack abs"

        if re.search(r"\blose\s+\d+(?:\.\d+)?\s*kg\b", text, re.IGNORECASE):
            return "weight loss"

    return None


def _extract_expectation_type(goal_text: str, domain: str) -> str:
    """
    Classify the type of expectation using explicit language and domain.
    This is a lightweight deterministic label, not an ML prediction.
    """
    text = goal_text.lower()

    if domain == "career":
        if re.search(r"\blpa\b|\bsalary\b|\bpay\b", text):
            return "career salary outcome"
        return "career outcome"

    if domain == "startup":
        if "profitable" in text:
            return "business profitability outcome"
        if "unicorn" in text:
            return "business scale outcome"
        return "business outcome"

    if domain == "finance":
        if "financially independent" in text:
            return "financial independence outcome"
        if "double my money" in text or "%" in text:
            return "financial return outcome"
        return "financial outcome"

    if domain == "education":
        return "learning outcome"

    if domain == "fitness":
        return "physical outcome"

    return "general outcome"


def _extract_constraints(goal_text: str, domain: str) -> list[str]:
    """
    Extract constraints explicitly stated by the user.
    Never invent constraints.
    """
    text = goal_text.lower()
    constraints = []

    patterns = [
        (r"\bwithout\s+([^,.]+)", "without \\1"),
        (r"\bno\s+([^,.]+)", "no \\1"),
        (r"\bwith\s+no\s+([^,.]+)", "with no \\1"),
    ]

    for pattern, template in patterns:
        for match in re.finditer(pattern, text):
            value = match.group(1).strip()
            if value:
                constraints.append(template.replace("\\1", value))

    # Remove duplicates while preserving order
    return list(dict.fromkeys(constraints))

def build_stress_test(
    goal_text: str,
    domain: str,
    confidence: float,
    score: int,
    severity: str,
    gaps: dict[str, float],
    score_breakdown: list[dict[str, Any]],
    recommendations: list[str],
) -> dict[str, Any]:
    """Build a transparent structured analysis from existing engine outputs."""
    factors = sorted(score_breakdown, key=lambda item: item.get("deduction", 0))
    weakest = factors[0] if factors else {
        "factor": "Evidence quality",
        "deduction": 0,
        "reason": "The available inputs do not yet identify a single dominant constraint.",
    }
    assumptions = [
        {
            "assumption": factor["factor"],
            "importance": _risk_level(factor.get("deduction", 0)),
            "risk_level": _risk_level(factor.get("deduction", 0)),
            "explanation": factor["reason"],
        }
        for factor in factors[:4]
    ]
    if not assumptions:
        assumptions.append({
            "assumption": "Key constraints are known",
            "importance": "Medium",
            "risk_level": "Medium",
            "explanation": "The statement does not provide enough constraints to test this assumption fully.",
        })

    biases: list[dict[str, str]] = []
    if gaps.get("timeline_gap", 0) >= 0.45:
        biases.append({
            "name": "Unrealistic timeline assumption",
            "strength": "Moderate",
            "why": "The requested timeline conflicts with a material timeline constraint identified by the scoring engine.",
            "effect": "It can make the plan look feasible before the required preparation or execution work is counted.",
        })
    if gaps.get("mindset_gap", 0) >= 0.45:
        biases.append({
            "name": "Base-rate neglect",
            "strength": "Moderate",
            "why": "The plan has meaningful competition or outcome-distribution constraints in the available evidence.",
            "effect": "Exceptional outcomes can be mistaken for typical outcomes without a fallback plan.",
        })
    if gaps.get("effort_gap", 0) >= 0.55:
        biases.append({
            "name": "Planning fallacy",
            "strength": "Moderate",
            "why": "The plan leaves a substantial readiness or effort requirement unaccounted for.",
            "effect": "The work, iteration, and recovery time may be under-estimated.",
        })
    if not biases:
        bias_summary = "No specific reasoning bias detected from the available inputs."
    else:
        bias_summary = f"{len(biases)} potential reasoning bias(es) detected."

    contradictions = [
    _build_contradiction(
        factor=factor,
        goal_text=goal_text,
        domain=domain,
    )
    for factor in factors[:5]
]

    # ─── Devil AI: independent stress checks ────────────────────────────────
    challenges = []

# 1. Timeline
    timeline = _timeline(goal_text)
    if timeline:
        challenges.append({
        "title": "Timeline",
        "type": "Timeline challenge",
        "status": "unknown",
        "challenge": f"Can the required work realistically be completed within {timeline}?",
        "proof_required": "Show a measurable milestone that can be completed before the final deadline.",
        "what_would_save_it": "Break the timeline into measurable weekly milestones and reassess progress early.",
    })
    else:
        challenges.append({
        "title": "Timeline",
        "type": "Timeline challenge",
        "status": "unknown",
        "challenge": "The plan does not provide enough timeline information to test whether the deadline is realistic.",
        "proof_required": "Provide a concrete deadline and measurable milestones.",
        "what_would_save_it": "Define a realistic deadline and track progress against it.",
    })


# 2. Skill readiness
    challenges.append({
    "title": "Skill readiness",
    "type": "Readiness challenge",
    "status": "unknown",
    "challenge": "Are the current skills and preparation sufficient to achieve the stated goal?",
    "proof_required": "Provide measurable evidence such as completed projects, test results, interview performance, or other goal-specific results.",
    "what_would_save_it": "Validate readiness with a measurable assessment before relying on the final outcome.",
})


# 3. Evidence
    if factors:
        evidence_status = "risk"
        evidence_challenge = (
        "The current plan contains constraints identified by the Reality Engine. "
        "What concrete evidence shows that these constraints can be overcome?"
    )
    else:
        evidence_status = "unknown"
        evidence_challenge = (
        "What concrete evidence currently supports the expectation?"
    )

    challenges.append({
    "title": "Evidence",
    "type": "Evidence challenge",
    "status": evidence_status,
    "challenge": evidence_challenge,
    "proof_required": "Provide measurable results, relevant benchmarks, or other concrete evidence supporting the expectation.",
    "what_would_save_it": "Define an early measurable checkpoint and reassess the plan using the result.",
})


# 4. Competition
    challenges.append({
    "title": "Competition",
    "type": "Competition challenge",
    "status": "unknown",
    "challenge": "What happens if other people are competing for the same outcome or opportunity?",
    "proof_required": "Provide relevant market, competition, selection, or benchmark evidence.",
    "what_would_save_it": "Identify the competitive benchmark and show how the plan can realistically outperform or satisfy it.",
})


# 5. Dependencies
    challenges.append({
    "title": "Dependencies",
    "type": "Dependency challenge",
    "status": "unknown",
    "challenge": "Which parts of the outcome depend on people, markets, institutions, or other factors outside the user's direct control?",
    "proof_required": "Identify the important external dependencies and how the plan handles them.",
    "what_would_save_it": "Create fallback options for important dependencies outside the user's control.",
})


# 6. Assumptions
    if assumptions:
        assumption_status = "risk"
        assumption_challenge = (
        f"The plan depends on {len(assumptions)} identified assumption(s). "
        "Which of these assumptions is most fragile?"
    )
    else:
        assumption_status = "unknown"
        assumption_challenge = (
        "The available input does not identify enough assumptions to fully stress-test the plan."
    )

    challenges.append({
    "title": "Assumptions",
    "type": "Assumption challenge",
    "status": assumption_status,
    "challenge": assumption_challenge,
    "proof_required": "Identify the assumptions that must remain true for the plan to succeed.",
    "what_would_save_it": "Turn the most important assumptions into measurable checkpoints.",
})


# 7. Failure point
    if factors:
        failure_status = "risk"
        failure_challenge = (
        f"What is most likely to break first, given the current evidence? "
        f"The strongest identified constraint is {factors[0]['factor']}."
    )
    else:
        failure_status = "unknown"
        failure_challenge = (
        "There is not enough evidence yet to identify a single dominant failure point."
    )

    challenges.append({
    "title": "Failure point",
    "type": "Failure-point challenge",
    "status": failure_status,
    "challenge": failure_challenge,
    "proof_required": "Identify the earliest measurable signal that would show the plan is failing.",
    "what_would_save_it": "Define a fallback plan and an early warning checkpoint before committing fully.",
}) 
       # ─── Devil AI: assess each challenge independently ──────────────────────

    # Timeline check
    if gaps.get("timeline_gap", 0) < 0.45:
        challenges[0]["status"] = "Supported"
    else:
        challenges[0]["status"] = "Risk"

    # Skill readiness cannot be established from the current input alone.
    challenges[1]["status"] = "Unknown"

    # Evidence check
    if factors:
        challenges[2]["status"] = "Risk"
    else:
        challenges[2]["status"] = "Supported"

    # Competition check
    if gaps.get("mindset_gap", 0) < 0.45:
        challenges[3]["status"] = "Supported"
    else:
        challenges[3]["status"] = "Risk"

    # External dependencies cannot be proven from the current input.
    challenges[4]["status"] = "Unknown"

    # Assumption check
    if assumptions:
        challenges[5]["status"] = "Risk"
    else:
        challenges[5]["status"] = "Supported"

    # Failure-point check
    if factors:
        challenges[6]["status"] = "Risk"
    else:
        challenges[6]["status"] = "Unknown"

    # Only explicitly supported checks count as survived.
    survived = sum(
        1
        for challenge in challenges
        if challenge.get("status") == "Supported"
    )

    realistic_steps = recommendations[:3] or [
        "Define a measurable first milestone."
    ]
    realistic_steps = recommendations[:3] or ["Define a measurable first milestone."]
    expectation = {
        "statement": goal_text,
        "domain": domain.title(),
        "goal": _extract_goal(goal_text, domain),
        "target": _extract_target(goal_text, domain),
        "timeline": _timeline(goal_text),
        "expectation_type": _extract_expectation_type(goal_text, domain),
        "constraints": _extract_constraints(goal_text, domain),
    }
      
     
    return {
        "methodology": "System assessment derived from the existing deterministic Reality Score and its named deductions; it is not a probability prediction.",
         "expectation": expectation,
        "ml_understanding": {
            "domain": domain.title(),
            "confidence": round(confidence, 2),
            "model_note": "Domain is classified by the project's persisted BERT classifier; the stress test itself is deterministic logic.",
        },
        "reality_gap": {
            "label": _gap_label(score),
            "score": score,
            "severity": severity,
            "contributors": [factor["factor"] for factor in factors[:3]],
            "explanation": "The gap summarizes the existing score deductions, not a scientific forecast of the final outcome.",
        },
        "assumptions": assumptions,
        "evidence": [
            {"label": factor["factor"], "detail": factor["reason"], "source_type": "Existing scoring-rule evidence"}
            for factor in factors[:3]
        ],
        "biases": biases,
        "bias_summary": bias_summary,
        "devil_ai": {
            "verdict": "I will try to break the plan by testing its most fragile assumptions.",
            "challenges": challenges,
            "survival_score": {"survived": survived, "out_of": 7, "label": "System assessment"},
            "weakest_assumption": weakest["factor"],
            "weakest_explanation": weakest["reason"],
        },
        "scenarios": [
    {
        "name": "Current path",
        "tone": "risk",
        "assumption": (
            f"The user continues pursuing {expectation['target'] or expectation['goal']} "
            f"within {expectation['timeline']} without changing the current approach."
        ),
        "outcome": (
            f"The current plan remains exposed to the main constraint: "
            f"{weakest['factor']}. The Reality Score is {score}/100, so the "
            f"current path carries meaningful execution risk."
        ),
        "risk": weakest["factor"],
        "what_must_be_true": (
            "The current assumptions must hold despite the identified constraints."
        ),
    },
    {
        "name": "Reality path",
        "tone": "realistic",
        "assumption": (
            f"The user addresses the weakest assumption, {weakest['factor']}, "
            "and measures progress before committing fully to the final outcome."
        ),
        "outcome": (
            f"The {expectation['goal'] or 'goal'} is approached through measurable "
            f"milestones rather than treating {expectation['timeline']} as guaranteed."
        ),
        "risk": "Consistency in executing and measuring the revised plan.",
        "what_must_be_true": (
            "The highest-impact constraint must improve and early progress "
            "must provide evidence that the revised plan is working."
        ),
    },
    {
        "name": "Optimistic path",
        "tone": "positive",
        "assumption": (
            "Favourable conditions occur, execution is consistently strong, "
            "and the user performs better than the current benchmark."
        ),
        "outcome": (
            f"The target of {expectation['target'] or expectation['goal']} "
            f"could be reached within or ahead of the stated {expectation['timeline']}, "
            "but the same validation checkpoints still apply."
        ),
        "risk": (
            "Treating early success as proof that the underlying constraints "
            "no longer matter."
        ),
        "what_must_be_true": (
            "Strong execution and favourable conditions must occur while the "
            "identified risks remain controlled."
        ),
    },
],
     
        "reality_path": {
    "current_expectation": goal_text,

    "main_problem": (
        f"The main constraint is {weakest['factor']}: "
        f"{weakest['reason']}"
    ),

    "what_needs_to_change": [
        factor["factor"] for factor in factors[:3]
    ],

    "revised_target": (
        f"Turn the {expectation['target'] or expectation['goal'] or 'stated goal'} "
        f"into a measurable milestone within {expectation['timeline'] or 'a defined timeline'}, "
        "then reassess the plan using the result."
    ),

    "action_steps": realistic_steps,

    "reassessment": (
        "Review the measurable result at the next checkpoint and decide "
        "whether to continue, adjust the target, or extend the timeline."
    ),
},
    }
