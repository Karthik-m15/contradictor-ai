"""
Action Plan Generator — builds realistic, time-bound milestones
based on the user's domain and identified gaps.
"""
from __future__ import annotations

from typing import Optional


# ─── Domain milestone templates ───────────────────────────────────────────────

_TEMPLATES: dict[str, list[dict]] = {
    "education": [
        {
            "step": 1,
            "action": "Audit your current knowledge: take a full mock test or diagnostic test to find your baseline score and weak areas",
            "duration": "Week 1",
            "success_looks_like": "You have a written list of your top 5 weak topics per subject",
        },
        {
            "step": 2,
            "action": "Build a realistic daily schedule: 6–10 hours of focused study, topic-wise with dedicated revision slots",
            "duration": "Week 2",
            "success_looks_like": "A 90-day study calendar with daily targets is created and visible",
        },
        {
            "step": 3,
            "action": "Complete first content pass: cover all syllabus topics at least once using standard resources (NCERT, standard books)",
            "duration": "Months 2–6",
            "success_looks_like": "All syllabus topics marked as 'first read' in your tracker",
        },
        {
            "step": 4,
            "action": "Start rigorous mock test practice: minimum 1 full-length test per week, followed by thorough error analysis",
            "duration": "Months 7–10",
            "success_looks_like": "Mock test scores show consistent improvement trend; error patterns reducing",
        },
        {
            "step": 5,
            "action": "Final revision and answer writing practice (for UPSC): complete 3 revision passes of all topics + interview preparation",
            "duration": "Months 11–14",
            "success_looks_like": "Consistently scoring within top 5% on mock tests; interview-ready for GS + optional",
        },
        {
            "step": 6,
            "action": "Join a study group or find an accountability partner: peer learning significantly improves retention",
            "duration": "Ongoing",
            "success_looks_like": "Weekly group study sessions happening; regular peer feedback on answers",
        },
    ],
    "startup": [
        {
            "step": 1,
            "action": "Validate the problem before building anything: conduct 30+ user interviews with potential customers",
            "duration": "Month 1",
            "success_looks_like": "30+ interviews done; 3+ consistent pain points identified from real users",
        },
        {
            "step": 2,
            "action": "Build a Minimum Viable Product (MVP): the simplest version that solves the core problem — not a full product",
            "duration": "Months 2–4",
            "success_looks_like": "Working MVP deployed; first 10 beta users using it",
        },
        {
            "step": 3,
            "action": "Get to first revenue: charge real money from beta users — even ₹500/month validates willingness to pay",
            "duration": "Month 5–6",
            "success_looks_like": "First paying customer acquired; MRR > 0",
        },
        {
            "step": 4,
            "action": "Achieve product-market fit signals: target 40%+ users saying they would be 'very disappointed' without your product",
            "duration": "Months 6–18",
            "success_looks_like": "Sean Ellis test score >40%; 3 consecutive months of organic growth",
        },
        {
            "step": 5,
            "action": "Build repeatable sales process before seeking funding: investors want traction, not just ideas",
            "duration": "Months 12–24",
            "success_looks_like": "Predictable CAC and LTV metrics; 50+ paying customers; MRR growing 15%+ month-on-month",
        },
        {
            "step": 6,
            "action": "Explore funding only after product-market fit: angel investors, startup accelerators (YC, Antler India, 100X.VC)",
            "duration": "Month 18–30",
            "success_looks_like": "First term sheet received; funding closed; runway extended to 18+ months",
        },
    ],
    "career": [
        {
            "step": 1,
            "action": "Skill gap analysis: compare your current skills with job descriptions for your target role at your target salary",
            "duration": "Week 1",
            "success_looks_like": "Written list of 5 skills you need to build, with resources identified for each",
        },
        {
            "step": 2,
            "action": "Build in public: create a GitHub profile, LinkedIn profile, and start sharing projects or learnings weekly",
            "duration": "Month 1",
            "success_looks_like": "Active GitHub with 3+ projects; LinkedIn with 500+ connections; 4 posts published",
        },
        {
            "step": 3,
            "action": "Complete skill-building with real projects: build 2–3 portfolio projects that solve real problems",
            "duration": "Months 2–6",
            "success_looks_like": "3 portfolio projects deployed and publicly accessible",
        },
        {
            "step": 4,
            "action": "Start applying strategically: 10 quality applications/week, customize every cover letter and resume",
            "duration": "Months 4–8",
            "success_looks_like": "5%+ interview conversion rate from applications",
        },
        {
            "step": 5,
            "action": "Aggressively network in target companies: reach out to 5 employees per week at target companies for coffee chats",
            "duration": "Months 3–9",
            "success_looks_like": "5+ referrals from company insiders; at least 3 interviews via referral",
        },
        {
            "step": 6,
            "action": "Negotiate your offer: research market rates on Glassdoor and Levels.fyi; always counter-offer",
            "duration": "At offer stage",
            "success_looks_like": "Offer negotiated up by at least 10–20% from initial offer",
        },
    ],
    "finance": [
        {
            "step": 1,
            "action": "Calculate your net worth and monthly cash flow: track every income source and expense for 30 days",
            "duration": "Month 1",
            "success_looks_like": "Complete net worth spreadsheet; monthly surplus/deficit calculated",
        },
        {
            "step": 2,
            "action": "Build an emergency fund: 6 months of expenses in a high-yield savings account or liquid fund",
            "duration": "Months 2–8",
            "success_looks_like": "Emergency fund fully funded; do not invest in equity before this",
        },
        {
            "step": 3,
            "action": "Start SIP in index funds: Nifty 50 or Nifty Next 50 index fund — at least 20% of monthly income",
            "duration": "Month 3 onwards",
            "success_looks_like": "SIP running for 3+ months without interruption; automated monthly deduction",
        },
        {
            "step": 4,
            "action": "Learn before you trade: complete at least 100 hours of learning about equity analysis before putting money in individual stocks",
            "duration": "Months 3–9",
            "success_looks_like": "Can read a P&L statement; understand PE ratio and DCF at a basic level",
        },
        {
            "step": 5,
            "action": "Increase income before increasing investment: every 10% income increase → route 50% to investments",
            "duration": "Years 2–5",
            "success_looks_like": "Investment rate increasing year-over-year; income growing from upskilling/side income",
        },
        {
            "step": 6,
            "action": "Review and rebalance annually: check portfolio allocation, rebalance if equity/debt ratio drifts more than 5%",
            "duration": "Every January",
            "success_looks_like": "Annual review documented; portfolio rebalanced; insurance coverage checked",
        },
    ],
    "fitness": [
        {
            "step": 1,
            "action": "Get a baseline assessment: measure current weight, body fat %, strength levels, and cardiovascular fitness",
            "duration": "Week 1",
            "success_looks_like": "All baseline metrics recorded; progress photos taken; doctor cleared if needed",
        },
        {
            "step": 2,
            "action": "Fix nutrition first: calculate TDEE, set realistic calorie target (deficit for loss, surplus for muscle), track for 30 days",
            "duration": "Month 1",
            "success_looks_like": "Consistently hitting calorie + protein targets (1.6g protein/kg bodyweight) for 30 days",
        },
        {
            "step": 3,
            "action": "Start structured training: follow a proven beginner program (e.g., Starting Strength, StrongLifts 5x5 for muscle; Couch to 5K for running)",
            "duration": "Months 1–3",
            "success_looks_like": "3 training sessions/week completed consistently for 12 weeks; no major injuries",
        },
        {
            "step": 4,
            "action": "Track visible progress at 8-week mark: photos, measurements, performance benchmarks — not just scale weight",
            "duration": "Month 2",
            "success_looks_like": "Measurable improvement in at least 2 of: scale weight, measurements, strength, endurance",
        },
        {
            "step": 5,
            "action": "Prioritise sleep and recovery: 7–9 hours of sleep is as important as training — this is where adaptation happens",
            "duration": "Ongoing",
            "success_looks_like": "Consistent 7+ hours sleep; active rest days scheduled; no overtraining signs",
        },
        {
            "step": 6,
            "action": "Set a 6-month performance goal (not appearance goal): e.g., 'run 5km in 28 minutes' or 'deadlift 80kg' — performance is measurable",
            "duration": "Month 6",
            "success_looks_like": "6-month performance goal achieved; new goal set; sustainable lifestyle established",
        },
    ],
}


def build_action_plan(domain: str, gaps: dict, score: int = 50) -> list[dict]:
    """
    Return a realistic, time-bound action plan for the given domain and gaps.

    Args:
        domain: Classified domain
        gaps:   Gap dict from gap engine (used to prioritize steps)
        score:  Reality Score (affects how many urgent steps are highlighted)

    Returns:
        List of milestone dicts with step, action, duration, success_looks_like, priority
    """
    plan = _TEMPLATES.get(domain.lower(), _TEMPLATES["career"])

    # Mark priority based on score
    for i, step in enumerate(plan):
        if score < 35:
            step["priority"] = "urgent" if i < 2 else "important"
        elif score < 65:
            step["priority"] = "important" if i < 3 else "recommended"
        else:
            step["priority"] = "recommended"

    return plan
