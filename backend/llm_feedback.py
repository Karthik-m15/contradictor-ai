"""
LLM Feedback Engine — powered by Google Gemini API.
Generates Brutal and Kind mode feedback based on Reality Score + gaps.
"""
from __future__ import annotations

import os
from typing import Literal

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# ─── Configure Gemini ─────────────────────────────────────────────────────────
_api_key = os.getenv("GEMINI_API_KEY")
if _api_key:
    genai.configure(api_key=_api_key)

_model = None


def _get_model():
    global _model
    if _model is None:
        _model = genai.GenerativeModel("gemini-2.5-flash")
    return _model


# ─── System prompts ───────────────────────────────────────────────────────────

BRUTAL_SYSTEM = """You are a zero-bias reality advisor for Indian professionals and students.
Your job is to deliver the brutal truth about someone's life goal based on real data.

Output format — ALWAYS use these exact sections:
🎯 THE REALITY CHECK
(1 punchy paragraph — the single most important truth about this goal)

📊 EXPECTATION vs REALITY
(3–4 bullet points in this format: "• What you expect: X → Reality: Y")

🚨 KEY GAPS (numbered, max 3)
(Specific data points and statistics — India-relevant where possible)

🛣️ REALISTIC PATH FORWARD
(2–3 concrete, actionable steps to make this goal actually achievable)

Rules:
- Use India-specific statistics (UPSC success rates, Nifty CAGR, placement data, etc.)
- Be direct and data-first — no sugarcoating
- Max 280 words total"""

KIND_SYSTEM = """You are a compassionate mentor and life coach for Indian professionals and students.
Your job is to deliver the same truth about someone's life goal — but with empathy and genuine warmth.

Output format — ALWAYS use these exact sections:
🌟 I SEE YOUR AMBITION
(1 warm, genuine paragraph acknowledging the goal and the drive behind it)

📊 EXPECTATION vs REALITY
(3–4 bullet points in this format: "• What you're expecting: X → What data shows: Y")

💛 GAPS TO BRIDGE (numbered, max 3)
(Explain gaps with compassion — frame each as something fixable)

🗺️ YOUR REALISTIC PATH FORWARD
(2–3 encouraging, specific, actionable steps)

Rules:
- Acknowledge ambition sincerely before addressing gaps
- Use real statistics but frame them constructively
- End on a genuinely motivating note
- Max 280 words total"""


def _build_prompt(goal_text: str, domain: str, score: int, gaps: dict, shap_values: list, mode: str) -> str:
    severity_text = (
        "CRITICAL — major misalignment with reality" if score < 35
        else "CAUTION — significant gaps to address" if score < 65
        else "ON TRACK — minor gaps"
    )

    top_factors = ", ".join(
        f"{sv['factor']} (gap: {abs(sv['impact']):.2f})"
        for sv in (shap_values or [])[:3]
        if sv.get('direction') == 'hurts'
    ) or "general unrealism"

    gap_details = "\n".join([
        f"  • Timeline gap: {gaps.get('timeline_gap', 0):.0%} off from what studies show is needed",
        f"  • Effort/resource gap: {gaps.get('effort_gap', 0):.0%} below realistic benchmark",
        f"  • Mindset/overconfidence gap: {gaps.get('mindset_gap', 0):.0%} — unrealistic assumptions detected",
    ])

    return f"""USER GOAL: "{goal_text}"
DOMAIN: {domain.title()}
REALITY SCORE: {score}/100 — {severity_text}

GAP BREAKDOWN:
{gap_details}

MOST IMPACTFUL FACTORS: {top_factors}

Now generate feedback using the exact section format specified. Be specific, use numbers, be India-relevant."""


def generate_feedback(
    goal_text: str,
    domain: str,
    score: int,
    gaps: dict,
    shap_values: list,
    mode: Literal["brutal", "kind"] = "brutal",
) -> str:
    """
    Generate LLM feedback for a user's goal.

    Args:
        goal_text:   User's original goal text
        domain:      Classified domain
        score:       Reality Score (0–100)
        gaps:        Gap dict from gap engine
        shap_values: SHAP values list from gap engine
        mode:        'brutal' or 'kind'

    Returns:
        Feedback string (200–250 words)
    """
    if not _api_key:
        return _fallback_feedback(score, domain, mode)

    system = BRUTAL_SYSTEM if mode == "brutal" else KIND_SYSTEM
    prompt = _build_prompt(goal_text, domain, score, gaps, shap_values, mode)

    try:
        model = _get_model()
        response = model.generate_content(
            f"{system}\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=800,
            ),
        )
        return response.text.strip()
    except Exception as e:
        print(f"[LLMFeedback] Gemini API error: {e}")
        return _fallback_feedback(score, domain, mode)


def _fallback_feedback(score: int, domain: str, mode: str) -> str:
    """Rule-based fallback when API key is missing or call fails."""
    severity = "CRITICAL" if score < 35 else "CAUTION" if score < 65 else "ON TRACK"

    domain_facts = {
        "education": {
            "brutal": "UPSC has a 0.1–0.3% selection rate. Toppers average 32 months and 10+ hrs/day.",
            "kind": "UPSC toppers typically spend 2–3 years and 10+ hours daily. That's the real benchmark.",
        },
        "startup": {
            "brutal": "90% of startups fail within 5 years. The average time to profitability is 4.5 years.",
            "kind": "Most successful startups take 4–5 years to become profitable. That's the honest timeline.",
        },
        "career": {
            "brutal": "Tier-3 college median placement is ₹3.2 LPA. Salary growth takes 5–7 years of consistent work.",
            "kind": "Most tech professionals reach senior roles in 5–7 years with consistent skill-building.",
        },
        "finance": {
            "brutal": "Nifty 50 delivers ~12.5% CAGR long-term. 85% of F&O traders lose money. Wealth takes decades.",
            "kind": "Sustainable wealth is built over 10–20 years through consistent investing, not quick gains.",
        },
        "fitness": {
            "brutal": "Safe weight loss is 0.5kg/week. Visible abs take 6–12 months of consistent training AND diet.",
            "kind": "Lasting body transformation happens over 6–12 months with consistent effort and good nutrition.",
        },
    }

    fact = domain_facts.get(domain, {"brutal": "The data shows a major gap between your goal and reality.", "kind": "Your goal is achievable with realistic adjustments."})

    if mode == "brutal":
        if score < 35:
            return (
                f"🎯 THE REALITY CHECK\n"
                f"Your {domain} goal scores {score}/100 — CRITICAL territory. {fact['brutal']}\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• What you expect: Quick results with minimal time → Reality: This domain demands years, not months\n"
                f"• What you expect: High returns with low effort → Reality: Benchmarks show 3–5× more commitment needed\n"
                f"• What you expect: First-attempt success → Reality: Most achievers take 2–3 attempts\n\n"
                f"🚨 KEY GAPS\n"
                f"1. Timeline is far too aggressive compared to what data shows works\n"
                f"2. Effort level is significantly below what top performers invest\n"
                f"3. Overconfidence in outcome without matching input commitment\n\n"
                f"🛣️ REALISTIC PATH FORWARD\n"
                f"1. Triple your timeline estimate based on real benchmarks\n"
                f"2. Find people who actually achieved this goal and model their exact approach\n"
                f"3. Start with one small, measurable milestone — not the end goal"
            )
        elif score < 65:
            return (
                f"🎯 THE REALITY CHECK\n"
                f"Your {domain} goal scores {score}/100 — CAUTION zone. You're not far off, but gaps remain.\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• Your timeline: Slightly compressed → Reality: Needs 20–40% more time\n"
                f"• Your effort level: Close but not quite → Reality: Consistency matters more than intensity\n"
                f"• Your assumptions: Mostly realistic → Reality: One key factor is underestimated\n\n"
                f"🚨 KEY GAPS\n"
                f"1. Timeline needs adjustment — you're cutting it close\n"
                f"2. Effort consistency is the biggest risk factor here\n"
                f"3. Review your assumptions against real-world data\n\n"
                f"🛣️ REALISTIC PATH FORWARD\n"
                f"1. Extend your timeline by 25–30% as a buffer\n"
                f"2. Track your daily input metrics, not just the outcome\n"
                f"3. Find a mentor or community already doing this"
            )
        else:
            return (
                f"🎯 THE REALITY CHECK\n"
                f"Your {domain} goal scores {score}/100 — ON TRACK. Your expectations align well with data.\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• Your timeline: Realistic → Reality: Matches what achievers report\n"
                f"• Your effort level: Appropriate → Reality: You understand the commitment needed\n"
                f"• Your expectations: Grounded → Reality: Good foundation to build on\n\n"
                f"🚨 KEY GAPS\n"
                f"1. Execution consistency will be your biggest challenge\n"
                f"2. Stay adaptive — adjust your approach based on early feedback\n"
                f"3. Don't underestimate the emotional difficulty of the journey\n\n"
                f"🛣️ REALISTIC PATH FORWARD\n"
                f"1. Break your goal into 30-day milestones and track them rigorously\n"
                f"2. Build accountability systems — goals achieved alone have lower completion rates\n"
                f"3. Review and recalibrate every quarter"
            )
    else:  # kind
        if score < 35:
            return (
                f"🌟 I SEE YOUR AMBITION\n"
                f"I can see the genuine drive behind your {domain} goal — that ambition is real and valuable. "
                f"Your Reality Score of {score}/100 tells us there's a meaningful gap to bridge, and that's completely okay.\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• What you're expecting: Fast results → What data shows: This takes longer, but it IS achievable\n"
                f"• What you're expecting: High output from current input → What data shows: More consistent effort is the key\n"
                f"• What you're expecting: Smooth journey → What data shows: Setbacks are part of every success story\n\n"
                f"💛 GAPS TO BRIDGE\n"
                f"1. Timeline — give yourself more runway; it's not weakness, it's wisdom\n"
                f"2. Effort planning — daily habits beat occasional sprints every time\n"
                f"3. Expectation calibration — {fact['kind']}\n\n"
                f"🗺️ YOUR REALISTIC PATH FORWARD\n"
                f"1. Reset your timeline using real benchmark data, not motivation quotes\n"
                f"2. Find one person who achieved exactly this and study their actual journey\n"
                f"3. Start today with one tiny action — momentum is everything"
            )
        elif score < 65:
            return (
                f"🌟 I SEE YOUR AMBITION\n"
                f"You're genuinely on the right track with your {domain} goal — scoring {score}/100 shows solid thinking. "
                f"A few adjustments will make a real difference.\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• What you're expecting: Tight timeline → What data shows: A little more runway will serve you better\n"
                f"• What you're expecting: Strong effort → What data shows: Consistency matters more than intensity\n"
                f"• What you're expecting: Clear path → What data shows: Expect and embrace some uncertainty\n\n"
                f"💛 GAPS TO BRIDGE\n"
                f"1. Give your timeline 25–30% more breathing room\n"
                f"2. Focus on daily input habits rather than outcomes\n"
                f"3. Build in review checkpoints every 4–6 weeks\n\n"
                f"🗺️ YOUR REALISTIC PATH FORWARD\n"
                f"1. Map out your week with specific daily actions, not just big goals\n"
                f"2. Find a community or accountability partner in this domain\n"
                f"3. Celebrate small wins — they compound into big results"
            )
        else:
            return (
                f"🌟 I SEE YOUR AMBITION\n"
                f"Your {domain} goal is genuinely well-thought-out — scoring {score}/100 means your expectations "
                f"are grounded in reality. That's rarer than you think, and it gives you a real advantage.\n\n"
                f"📊 EXPECTATION vs REALITY\n"
                f"• What you're expecting: Realistic timeline → What data shows: You're in the right range\n"
                f"• What you're expecting: Reasonable effort → What data shows: Your commitment level fits the goal\n"
                f"• What you're expecting: Achievable outcome → What data shows: Highly plausible with consistency\n\n"
                f"💛 AREAS TO WATCH\n"
                f"1. Execution discipline will be your true differentiator\n"
                f"2. Stay flexible — the path will look different from the plan\n"
                f"3. Avoid complacency — even well-set goals need active monitoring\n\n"
                f"🗺️ YOUR REALISTIC PATH FORWARD\n"
                f"1. Break this into 90-day sprints with clear milestones\n"
                f"2. Build review rituals to catch drift early\n"
                f"3. Share your goal publicly — accountability accelerates results"
            )
