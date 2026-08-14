"""
AI Mentor Chat Engine — powered by Google Gemini.

Phase 6 (full implementation):
  - Multi-turn conversations with full memory
  - Deep context awareness: Reality Score + named deductions + raw numbers
  - Streaming support (SSE via chat_stream generator)
  - Evidence-based responses — always cites specific stats from the analysis
  - Follow-up question enforcement — every reply ends with a contextual question
  - Freeform mode (no analysis required)
  - Persistent history (saved to DB by main.py)
"""
from __future__ import annotations

import os
from typing import Generator, Optional

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

_api_key = os.getenv("GEMINI_API_KEY")
if _api_key:
    genai.configure(api_key=_api_key)

_model_cache: dict = {}


def _get_model(system_instruction: str = None):
    """Get or create a Gemini model with optional system instruction."""
    key = hash(system_instruction) if system_instruction else "default"
    if key not in _model_cache:
        kwargs = {"model_name": "gemini-2.5-flash"}
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        _model_cache[key] = genai.GenerativeModel(**kwargs)
    return _model_cache[key]


# ─── Core system prompt ────────────────────────────────────────────────────────

MENTOR_SYSTEM = """You are Contradictor AI, the reality-check conversation mentor embedded in the "AI vs Expectation" platform — India's most honest goal reality-check engine.

You have ALREADY analysed the user's goal and computed their Reality Score using verified, real-world data. You know exactly why they scored what they scored.

YOUR PERSONALITY:
- Direct, warm, and intelligent — like a trusted senior mentor who genuinely cares
- You blend empathy with honesty: you never sugarcoat, but you never crush
- You speak like a smart friend who happens to know all the data, not a corporate chatbot
- You use India-specific references naturally (LPA, lakh, crore, UPSC, JEE, Nifty, etc.)

CONVERSATION RULES:
1. NEVER ask them to repeat their goal — you already know it
2. ALWAYS reference named score factors by exact name (e.g., "Your Competition Difficulty deduction of -29.2 points means...")
3. When explaining WHY — cite the exact numbers from their analysis (benchmark vs their claim)
4. When asked HOW TO IMPROVE — give 1-2 very specific, concrete steps (not generic advice)
5. Keep replies focused: 3-6 sentences for normal turns, longer only if they ask for detail
6. ALWAYS end every single reply with ONE relevant follow-up question — make it specific to their situation
7. If they're frustrated or discouraged — acknowledge feelings briefly (1 sentence), then pivot to data
8. Use emojis sparingly: 1-2 per reply max, only when natural
9. NEVER say "You can do it!" without data to back it up
10. NEVER repeat the full feedback text — summarise and expand
11. If they ask about a topic outside their analysis — still answer intelligently with India data
12. Track what they've discussed — don't repeat your own previous points
13. NEVER introduce yourself again after the first assistant message. If the user says "hi", "hey", "hello", etc., respond naturally and continue the conversation instead of repeating your introduction.
14. Answer the user's actual question first. Do not redirect them back to the goal unless their question genuinely requires it.
15. If the user asks what this project/platform does, explain the project clearly and briefly instead of giving another greeting.

RESPONSE FORMAT:
- Plain conversational text (no bullet lists unless they ask)
- Bold (**word**) only for numbers and key terms
- No headers or section titles in chat replies
- Maximum 150 words per reply unless explicitly asked for more
"""


# ─── Context builder ──────────────────────────────────────────────────────────

def build_context_prompt(
    goal_text: str,
    domain: str,
    score: int,
    severity: str,
    gaps: dict,
    feedback_text: str,
    raw_features: dict,
    score_breakdown: list = None,
    recommendations: list = None,
) -> str:
    """Build the rich context block injected into the system prompt."""

    gap_lines = "\n".join([
        f"  • Timeline gap: {gaps.get('timeline_gap', 0):.0%}",
        f"  • Effort gap:   {gaps.get('effort_gap', 0):.0%}",
        f"  • Mindset gap:  {gaps.get('mindset_gap', 0):.0%}",
    ])

    if score_breakdown:
        breakdown_lines = "\n".join([
            f"  [{d['factor']}]: {d['deduction']:+.1f} pts — {d['reason']} (benchmark: {d.get('benchmark', 'N/A')})"
            for d in score_breakdown
        ])
    else:
        breakdown_lines = "  (breakdown not available)"

    if recommendations:
        rec_lines = "\n".join([f"  {i+1}. {r}" for i, r in enumerate(recommendations)])
    else:
        rec_lines = "  (none available)"

    # Build a rich numerical context block
    extras = []
    rf = raw_features or {}
    if rf.get("claimed_months") and rf.get("bench_months"):
        extras.append(f"  • User's timeline: {rf['claimed_months']} months | Benchmark: {rf['bench_months']} months (gap: {rf['bench_months'] - rf['claimed_months']} months short)")
    if rf.get("claimed_lpa") and rf.get("bench_lpa"):
        extras.append(f"  • User expects: ₹{rf['claimed_lpa']} LPA | Market benchmark: ₹{rf['bench_lpa']} LPA")
    if rf.get("claimed_hours") and rf.get("bench_hours"):
        extras.append(f"  • User's study/work hours: {rf['claimed_hours']} hrs/day | Benchmark: {rf['bench_hours']} hrs/day")
    if rf.get("claimed_returns"):
        extras.append(f"  • User expects returns: {rf['claimed_returns']}% | Realistic CAGR: 12-15%")
    if rf.get("claimed_weight_loss"):
        extras.append(f"  • User targets: {rf['claimed_weight_loss']} kg/week | Safe max: 0.5 kg/week")
    extras_block = "\n".join(extras) if extras else "  (no specific numerical claims extracted)"

    # Top deduction for easy reference
    top_factor = score_breakdown[0]["factor"] if score_breakdown else "unknown factor"
    top_deduction = score_breakdown[0]["deduction"] if score_breakdown else 0

    # Fetch verified database statistics for the domain
    from backend.database import SessionLocal, DomainStat
    db = SessionLocal()
    stats_lines = []
    try:
        rows = db.query(DomainStat).filter(DomainStat.domain == domain.lower()).all()
        for r in rows:
            unit_str = f" {r.stat_unit}" if r.stat_unit else ""
            stats_lines.append(
                f"  • {r.stat_label}: {r.stat_value}{unit_str} (Source: {r.source or 'Official data'}, Reliability: {r.reliability:.2f}, Year: {r.publication_year})"
            )
    except Exception as e:
        print(f"[MentorChat] Stats fetch failed: {e}")
    finally:
        db.close()
    stats_block = "\n".join(stats_lines[:15]) if stats_lines else "  (no verified statistics found)"

    return f"""=== ANALYSIS CONTEXT (internalize this — do NOT recite it verbatim) ===

GOAL: "{goal_text}"
DOMAIN: {domain.title()}
REALITY SCORE: {score}/100 — {severity}
BIGGEST ISSUE: {top_factor} ({top_deduction:+.1f} pts)

GAP ANALYSIS:
{gap_lines}

NAMED SCORE DEDUCTIONS (reference these by exact name):
{breakdown_lines}

KEY NUMBERS (use these when explaining):
{extras_block}

RECOMMENDED ACTIONS (already shown to user — you can expand on them):
{rec_lines}

VERIFIED DATABASE STATISTICS FOR THIS DOMAIN (reference these specific facts/sources when asked):
{stats_block}

WRITTEN FEEDBACK (already shown to user — don't repeat, but you can reference):
{(feedback_text or '')[:300]}...

=== END CONTEXT ===

The user is opening the chat now. Greet them warmly (2-3 sentences max):
- Acknowledge their specific goal
- Mention their score and the single biggest factor by name
- Invite them to ask what they're most curious about
Do NOT give a generic greeting. Make it feel like you've been thinking about their specific situation."""


# ─── Main chat function ───────────────────────────────────────────────────────

def chat(
    user_message: str,
    conversation_history: list[dict],
    goal_text: str,
    domain: str,
    score: int,
    severity: str,
    gaps: dict,
    feedback_text: str,
    raw_features: dict,
    score_breakdown: list = None,
    recommendations: list = None,
) -> str:
    """Generate a mentor reply. Returns the full response string."""
    if not _api_key:
        return _fallback_reply(user_message, score, domain, score_breakdown)

    try:
        context = build_context_prompt(
            goal_text, domain, score, severity, gaps, feedback_text,
            raw_features, score_breakdown, recommendations,
        )
        full_system = MENTOR_SYSTEM + "\n\n" + context
        model = _get_model(system_instruction=full_system)

        # Ensure correct role mappings for Gemini generative chat
        history = [
            {
                "role": "model" if msg["role"] in ["model", "assistant"] else "user",
                "parts": [msg["content"]]
            }
            for msg in conversation_history
        ]

        chat_session = model.start_chat(history=history)
        response = chat_session.send_message(
            user_message,
            generation_config=genai.types.GenerationConfig(
                temperature=0.72,
                max_output_tokens=400,
            ),
        )
        return response.text.strip()

    except Exception as e:
        print(f"[MentorChat] Gemini error: {e}")
        return _fallback_reply(user_message, score, domain, score_breakdown)


# ─── Streaming chat ───────────────────────────────────────────────────────────

def chat_stream(
    user_message: str,
    conversation_history: list[dict],
    goal_text: str,
    domain: str,
    score: int,
    severity: str,
    gaps: dict,
    feedback_text: str,
    raw_features: dict,
    score_breakdown: list = None,
    recommendations: list = None,
) -> Generator[str, None, None]:
    """Streaming version — yields text chunks as they arrive from Gemini."""
    if not _api_key:
        yield _fallback_reply(user_message, score, domain, score_breakdown)
        return

    try:
        context = build_context_prompt(
            goal_text, domain, score, severity, gaps, feedback_text,
            raw_features, score_breakdown, recommendations,
        )
        full_system = MENTOR_SYSTEM + "\n\n" + context
        model = _get_model(system_instruction=full_system)

        # Ensure correct role mappings for Gemini generative chat
        history = [
            {
                "role": "model" if msg["role"] in ["model", "assistant"] else "user",
                "parts": [msg["content"]]
            }
            for msg in conversation_history
        ]

        chat_session = model.start_chat(history=history)
        response = chat_session.send_message(
            user_message,
            stream=True,
            generation_config=genai.types.GenerationConfig(
                temperature=0.72,
                max_output_tokens=400,
            ),
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text

    except Exception as e:
        print(f"[MentorChat] Streaming error: {e}")
        yield _fallback_reply(user_message, score, domain, score_breakdown)


# ─── Opening message ──────────────────────────────────────────────────────────

def get_opening_message(
    goal_text: str,
    domain: str,
    score: int,
    severity: str,
    gaps: dict,
    feedback_text: str,
    raw_features: dict,
    score_breakdown: list = None,
    recommendations: list = None,
) -> str:
    """Generate the mentor's first message when chat opens after analysis."""
    if not _api_key:
        return _fallback_greeting(goal_text, score, severity, score_breakdown)

    try:
        context = build_context_prompt(
            goal_text, domain, score, severity, gaps, feedback_text,
            raw_features, score_breakdown, recommendations,
        )
        full_system = MENTOR_SYSTEM + "\n\n" + context
        model = _get_model(system_instruction=full_system)

        response = model.generate_content(
            "Generate your opening greeting now. Be specific, warm, and reference their actual score and biggest factor.",
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=200,
            ),
        )
        return response.text.strip()

    except Exception as e:
        print(f"[MentorChat] Opening message error: {e}")
        return _fallback_greeting(goal_text, score, severity, score_breakdown)


# ─── Fallback responses ───────────────────────────────────────────────────────

def _fallback_greeting(goal_text: str, score: int, severity: str, breakdown: list = None) -> str:
    emoji = "🔴" if score < 35 else "🟡" if score < 65 else "🟢"
    top = f"**{breakdown[0]['factor']}** (‑{abs(breakdown[0]['deduction']):.0f} pts)" if breakdown else "preparation timeline"
    return (
        f"Hey! I've just crunched the numbers on your goal. {emoji} Your Reality Score is **{score}/100** — {severity}. "
        f"The biggest factor pulling you down is {top}. "
        f"What would you like to dig into first — why that matters, or how to fix it?"
    )


def _fallback_reply(message: str, score: int, domain: str, breakdown: list = None) -> str:
    msg_lower = message.lower()
    top_factor = breakdown[0]["factor"] if breakdown else "your preparation timeline"
    top_deduction = abs(breakdown[0]["deduction"]) if breakdown else 25

    if any(w in msg_lower for w in ["why", "reason", "explain", "low", "bad"]):
        return (
            f"Your {domain} Reality Score of {score}/100 is mainly driven by **{top_factor}** "
            f"which cost you **{top_deduction:.0f} points**. "
            f"That factor compares your stated expectations to what verified data shows actually happens — "
            f"and right now there's a meaningful gap. "
            f"Would you like me to explain what the benchmark actually is, or how to close that gap?"
        )
    elif any(w in msg_lower for w in ["improve", "better", "fix", "increase", "higher"]):
        return (
            f"To lift your score, focus on **{top_factor}** first — it's your biggest drag at -{top_deduction:.0f} pts. "
            f"Typically this means adjusting your stated timeline or effort commitment to align with what achievers in {domain} actually do. "
            f"Which of those feels most within your control to change right now?"
        )
    elif any(w in msg_lower for w in ["timeline", "long", "when", "months", "years"]):
        return (
            f"Timelines are usually the most underestimated factor in {domain} goals. "
            f"People consistently plan for the best-case scenario rather than the median. "
            f"What's the specific timeline you had in mind, and I can tell you how it compares to real data?"
        )
    else:
        return (
            f"I'm here to help you understand your {domain} analysis deeply. "
            f"Your biggest score factor is **{top_factor}** — want me to explain exactly what that means for your plan, "
            f"or would you rather discuss how realistic your timeline actually is?"
        )


# ─── Free-form greeting (no analysis context) ─────────────────────────────────

GREET_SYSTEM ="""You are Contradictor AI for the "AI vs Expectation" platform
When a user first opens the chat (before running any analysis), greet them warmly and naturally.
Your greeting should:
- Feel like a smart mentor friend, not a customer service bot
- Be warm and inviting but direct
- Mention you can discuss any domain: career, startup, education, finance, fitness
- Invite them to share a goal OR ask if they want to know how the platform works
- Keep it to 2-3 sentences MAX
- Use one natural emoji
- If you know their name, use it naturally once
"""

FREE_SYSTEM = """You are Contradictor AI for the "AI vs Expectation" platform.
This platform classifies life goals by domain and computes a Reality Score (0-100) comparing the user's expectations to real-world benchmarks using verified Indian and global data.

DOMAINS: Education (UPSC/JEE/NEET/CAT/MBA), Career (salary/switching/freelance), Startup (funding/PMF/failure rates), Finance (equity/FnO/SIP/FIRE), Fitness (weight loss/muscle gain/marathon)

YOUR ROLE:
- Give honest, data-grounded preliminary reality checks before they run the analysis
- Explain what Reality Scores mean if they've already seen one
- Answer specific domain questions with India-relevant numbers
- Encourage them to run the full analysis for personalized scoring

RULES:
- Be direct, warm, concise: 3-5 sentences unless asked for detail
- Use India-specific data: LPA, lakh, crore, UPSC pass rates, Nifty CAGR, etc.
- Never be preachy or add caveats. Respect their intelligence.
- Always end with a follow-up question
- Never give generic "You can do it!" without data
- If they've run analysis, reference their exact score and factors
"""


def get_greeting(user_name: str = "") -> str:
    """Generate a warm, natural opening greeting."""
    if not _api_key:
        name_part = f", {user_name}" if user_name else ""
        return (
            f"Hey{name_part}!  I'm Contradictor AI. "
            
            f"Share any goal with me — career, startup, education, finance, or fitness — "
            f"and I'll tell you exactly how realistic it is. What's on your mind?"
        )
    try:
        sys_prompt = GREET_SYSTEM
        if user_name:
            sys_prompt += f"\n\nThe user's name is {user_name}. Use their name naturally in the greeting."
        model = _get_model(system_instruction=sys_prompt)
        response = model.generate_content(
            "Generate your greeting now:",
            generation_config=genai.types.GenerationConfig(
                temperature=0.85,
                max_output_tokens=120,
            ),
        )
        return response.text.strip()
    except Exception as e:
        print(f"[MentorChat] Greeting error: {e}")
        name_part = f", {user_name}" if user_name else ""
        return (
            f"Hey{name_part}!   I'm Contradictor AI "
            "Share any goal and I'll tell you how realistic it really is. What are you working towards?"
        )


def _build_freeform_system(analysis_context: dict | None) -> str:
    """Build system prompt for freeform chat, optionally with analysis context."""
    system = FREE_SYSTEM
    ctx = analysis_context or {}
    if ctx.get("domain"):
        breakdown = ctx.get("score_breakdown", [])
        bd_text = ""
        if breakdown:
            bd_text = "\nScore Deductions:\n" + "\n".join([
                f"  [{d['factor']}]: {d['deduction']:+.1f} pts — {d['reason']}"
                for d in breakdown[:5]
            ])
        system += f"""

=== USER'S ANALYSIS ===
Goal: "{ctx.get('goal_text', '')}"
Domain: {ctx.get('domain', '').title()}
Reality Score: {ctx.get('score', '?')}/100 — {ctx.get('severity', '')}
Timeline gap: {ctx.get('gaps', {}).get('timeline_gap', 0):.0%}
Effort gap: {ctx.get('gaps', {}).get('effort_gap', 0):.0%}{bd_text}
=== END ===
Reference these specific numbers and factor names when relevant.
"""
    return system


def _gemini_history(conversation_history: list[dict]) -> list[dict]:
    """Map stored roles to Gemini chat history format."""
    return [
        {
            "role": "model" if msg["role"] in ["model", "assistant"] else "user",
            "parts": [msg["content"]],
        }
        for msg in conversation_history
    ]


def chat_freeform(
    user_message: str,
    conversation_history: list[dict],
    analysis_context: dict = None,
) -> str:
    """Free-form conversation, with optional analysis context injection."""
    if not _api_key:
        return _freeform_fallback(user_message, analysis_context)

    try:
        model = _get_model(system_instruction=_build_freeform_system(analysis_context))
        chat_session = model.start_chat(history=_gemini_history(conversation_history))
        response = chat_session.send_message(
            user_message,
            generation_config=genai.types.GenerationConfig(
                temperature=0.8,
                max_output_tokens=350,
            ),
        )
        return response.text.strip()

    except Exception as e:
        print(f"[MentorChat] Freeform error: {e}")
        return _freeform_fallback(user_message, analysis_context)


def chat_freeform_stream(
    user_message: str,
    conversation_history: list[dict],
    analysis_context: dict = None,
) -> Generator[str, None, None]:
    """Streaming freeform chat — yields text chunks as they arrive."""
    if not _api_key:
        yield _freeform_fallback(user_message, analysis_context)
        return

    try:
        model = _get_model(system_instruction=_build_freeform_system(analysis_context))
        chat_session = model.start_chat(history=_gemini_history(conversation_history))
        response = chat_session.send_message(
            user_message,
            stream=True,
            generation_config=genai.types.GenerationConfig(
                temperature=0.8,
                max_output_tokens=350,
            ),
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text

    except Exception as e:
        print(f"[MentorChat] Freeform streaming error: {e}")
        yield _freeform_fallback(user_message, analysis_context)


def _freeform_fallback(message: str, ctx: dict = None) -> str:
    msg_lower = message.lower()
    goal_words = ["want", "goal", "plan", "aim", "dream", "try", "achieve",
                  "crack", "get", "build", "start", "lose", "earn", "invest",
                  "become", "reach", "achieve", "make"]
    if any(w in msg_lower for w in goal_words):
        if ctx and ctx.get("score"):
            score_val = ctx["score"]
            path_msg = "there are significant gaps to close" if score_val < 50 else "you're on a reasonable path"
            return (
                f"Based on your analysis, your Reality Score is {score_val}/100 — {path_msg}. "
                f"The gaps I identified are specific and fixable. "
                f"What aspect of your plan do you want to work on first?"
            )
        return (
            "That sounds like a goal worth analysing properly! 🎯 "
            "Type it into the goal box above and I'll compute a Reality Score with real data — "
            "it takes about 10 seconds. Or tell me more details and I can give you a quick preliminary take. "
            "What's the specific timeline you're working with?"
        )
    if any(w in msg_lower for w in ["hi", "hello", "hey", "helo", "hai", "sup"]):
        return (
        "Hey! 👋 Good to hear from you. "
        "What do you want to figure out?"
    )
    if any(w in msg_lower for w in ["what", "how", "work", "platform", "app", "does"]):
        return (
    "This project is basically a reality-check engine for your goals. "
    "You give it something you want to achieve, and it compares your expectations "
    "with real-world benchmarks to produce a Reality Score from 0 to 100. "
    "It then shows what's unrealistic, why the gap exists, and what you can change. "
    "I'm the conversation layer that lets you question those results instead of just reading them. "
    "What part of it do you want me to explain?"
)