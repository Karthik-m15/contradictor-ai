"""
FastAPI main application — AI Reality vs Expectation Engine.
All API endpoints + CORS + session persistence.

Phase 6 additions:
  - /chat/stream     — SSE streaming endpoint for AI Mentor
  - /chat/history/{session_id} — retrieve stored conversation
  - score_breakdown passed to mentor context from new Reality Engine
  - chat_history persisted to DB on each /chat/message call
"""
from __future__ import annotations

import json
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Literal, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.action_plan import build_action_plan
from backend.database import UserSession, create_tables, ensure_columns, ensure_seeded, get_db
from backend.llm_feedback import generate_feedback
from backend.mentor_chat import (
    chat as mentor_chat,
    chat_freeform,
    chat_freeform_stream,
    chat_stream as mentor_chat_stream,
    get_greeting,
    get_opening_message,
)
from backend.stats_retrieval import get_stats
from backend.stress_test import build_stress_test
from ml.classify import classify_goal
from ml.gap_engine import compute_reality_score   # shim → reality_engine

# ─── App setup ─────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks: create tables and seed domain stats."""
    print("[Startup] AI Reality Engine starting up...")
    try:
        create_tables()
        ensure_columns()
        print("[Startup] Database tables ready")
        ensure_seeded()
    except Exception as e:
        print(f"[Startup] WARNING: DB init warning (non-fatal): {e}")
    print("[Startup] Ready to serve requests")
    yield
    print("[Startup] Shutting down...")


app = FastAPI(
    title="AI Reality vs Expectation Engine",
    description="Analyse your life goals against real-world data and get a Reality Score.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Request / Response models ────────────────────────────────────────────────


class AnalyzeRequest(BaseModel):
    goal_text: str


class AnalyzeResponse(BaseModel):
    session_id: str
    domain: str
    confidence: float
    all_scores: dict[str, float]


class ScoreRequest(BaseModel):
    session_id: str
    goal_text: str
    domain: str


class ScoreResponse(BaseModel):
    session_id: str
    reality_score: int
    severity: str
    gaps: dict[str, float]
    shap_values: list[dict]
    raw_features: dict
    score_breakdown: list[dict] = []
    recommendations: list[str]  = []


class ExplainRequest(BaseModel):
    session_id: str


class ExplainResponse(BaseModel):
    session_id: str
    shap_values: list[dict]
    raw_features: dict
    score_breakdown: list[dict] = []


class FeedbackRequest(BaseModel):
    session_id: str
    goal_text: str
    domain: str
    score: int
    gaps: dict[str, float]
    shap_values: list[dict]
    mode: Literal["brutal", "kind"] = "brutal"


class FeedbackResponse(BaseModel):
    session_id: str
    mode: str
    feedback_text: str


class PlanRequest(BaseModel):
    session_id: str
    domain: str
    gaps: dict[str, float]
    score: int


class PlanResponse(BaseModel):
    session_id: str
    domain: str
    milestones: list[dict]


class StressTestRequest(BaseModel):
    session_id: str
    goal_text: str
    domain: str
    confidence: float
    score: int
    severity: str
    gaps: dict[str, float]
    score_breakdown: list[dict] = []
    recommendations: list[str] = []


# ─── Endpoints ────────────────────────────────────────────────────────────────


@app.get("/health")
def health_check():
    """Quick health check endpoint."""
    from backend.database import DATABASE_URL, _USING_SQLITE
    db_type = "sqlite" if _USING_SQLITE else "postgresql"
    return {
        "status": "ok",
        "version": "2.0.0",
        "database": db_type,
        "database_url": DATABASE_URL.split("@")[-1] if "@" in DATABASE_URL else DATABASE_URL,
        "engine": "reality_engine_v2 (deterministic)",
    }


@app.get("/history")
def get_history(limit: int = 10, db: Session = Depends(get_db)):
    """
    Return the most recent analysis sessions (newest first).
    Useful for reviewing past goal analyses.
    """
    sessions = (
        db.query(UserSession)
        .filter(UserSession.reality_score.isnot(None))
        .order_by(UserSession.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )
    return [
        {
            "session_id":    s.session_id,
            "goal_text":     s.goal_text,
            "domain":        s.detected_domain,
            "reality_score": s.reality_score,
            "severity":      s.severity,
            "created_at":    s.created_at.isoformat() if s.created_at else None,
        }
        for s in sessions
    ]


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)):
    """
    Step 1 — Classify a goal text into one of 5 domains.
    Returns a session_id to track the analysis.
    """
    if not req.goal_text.strip():
        raise HTTPException(status_code=400, detail="goal_text cannot be empty")

    try:
        classification = classify_goal(req.goal_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    session_id = str(uuid.uuid4())

    session = UserSession(
        session_id=session_id,
        goal_text=req.goal_text,
        detected_domain=classification["domain"],
        confidence=classification["confidence"],
    )
    db.add(session)
    db.commit()

    return AnalyzeResponse(
        session_id=session_id,
        domain=classification["domain"],
        confidence=classification["confidence"],
        all_scores=classification["all_scores"],
    )


@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest, db: Session = Depends(get_db)):
    """
    Step 2 — Compute Reality Score, gap breakdown, and named deductions.
    """
    result = compute_reality_score(req.goal_text, req.domain)

    session = db.query(UserSession).filter_by(session_id=req.session_id).first()
    if session:
        session.reality_score   = result["reality_score"]
        session.severity        = result["severity"]
        session.gaps            = result["gaps"]
        session.shap_values     = result["shap_values"]
        session.score_breakdown = result.get("score_breakdown", [])
        db.commit()

    return ScoreResponse(
        session_id      = req.session_id,
        reality_score   = result["reality_score"],
        severity        = result["severity"],
        gaps            = result["gaps"],
        shap_values     = result["shap_values"],
        raw_features    = result.get("raw_features", {}),
        score_breakdown = result.get("score_breakdown", []),
        recommendations = result.get("recommendations", []),
    )


@app.post("/explain", response_model=ExplainResponse)
def explain(req: ExplainRequest, db: Session = Depends(get_db)):
    """
    Step 3 — Return explanation for a previous session.
    """
    session = db.query(UserSession).filter_by(session_id=req.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return ExplainResponse(
        session_id      = req.session_id,
        shap_values     = session.shap_values or [],
        raw_features    = {},
        score_breakdown = session.score_breakdown or [],
    )


@app.post("/feedback", response_model=FeedbackResponse)
def feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    """
    Step 4 — Generate LLM feedback in Brutal or Kind mode.
    """
    text = generate_feedback(
        goal_text=req.goal_text,
        domain=req.domain,
        score=req.score,
        gaps=req.gaps,
        shap_values=req.shap_values,
        mode=req.mode,
    )

    session = db.query(UserSession).filter_by(session_id=req.session_id).first()
    if session:
        session.mode = req.mode
        session.feedback_text = text
        db.commit()

    return FeedbackResponse(
        session_id=req.session_id,
        mode=req.mode,
        feedback_text=text,
    )


@app.post("/plan", response_model=PlanResponse)
def plan(req: PlanRequest, db: Session = Depends(get_db)):
    """
    Step 5 — Generate a realistic, time-bound action plan.
    """
    milestones = build_action_plan(
        domain=req.domain,
        gaps=req.gaps,
        score=req.score,
    )

    session = db.query(UserSession).filter_by(session_id=req.session_id).first()
    if session:
        session.action_plan = milestones
        db.commit()

    return PlanResponse(
        session_id=req.session_id,
        domain=req.domain,
        milestones=milestones,
    )


@app.post("/stress-test")
def stress_test(req: StressTestRequest):
    """Return the structured Devil AI / Reality Path layer without an LLM call."""
    if not req.goal_text.strip():
        raise HTTPException(status_code=400, detail="goal_text cannot be empty")
    return build_stress_test(
        goal_text=req.goal_text,
        domain=req.domain,
        confidence=req.confidence,
        score=req.score,
        severity=req.severity,
        gaps=req.gaps,
        score_breakdown=req.score_breakdown,
        recommendations=req.recommendations,
    )


# ─── Chat models ─────────────────────────────────────────────────────────────

class ChatOpenRequest(BaseModel):
    session_id: str
    goal_text: str
    domain: str
    score: int
    severity: str
    gaps: dict[str, float]
    feedback_text: str
    raw_features: dict
    score_breakdown: list[dict] = []
    recommendations: list[str]  = []

class ChatOpenResponse(BaseModel):
    session_id: str
    opening_message: str

class ChatMessage(BaseModel):
    role: str      # "user" or "model"
    content: str

class ChatRequest(BaseModel):
    session_id: str
    user_message: str
    conversation_history: list[ChatMessage]
    goal_text: str
    domain: str
    score: int
    severity: str
    gaps: dict[str, float]
    feedback_text: str
    raw_features: dict
    score_breakdown: list[dict] = []
    recommendations: list[str]  = []

class ChatResponse(BaseModel):
    session_id: str
    reply: str

class GreetRequest(BaseModel):
    user_name: str = ""

class GreetResponse(BaseModel):
    greeting: str

class FreeformRequest(BaseModel):
    user_message: str
    conversation_history: list[ChatMessage]
    analysis_context: dict = {}

class FreeformResponse(BaseModel):
    reply: str


# ─── Chat endpoints ───────────────────────────────────────────────────────────

@app.post("/chat/open", response_model=ChatOpenResponse)
def chat_open(req: ChatOpenRequest):
    """
    Generate the AI mentor's opening greeting, injected with the full analysis context.
    Call this once when the user opens the chat panel after analysis.
    """
    opening = get_opening_message(
        goal_text        = req.goal_text,
        domain           = req.domain,
        score            = req.score,
        severity         = req.severity,
        gaps             = req.gaps,
        feedback_text    = req.feedback_text,
        raw_features     = req.raw_features,
        score_breakdown  = req.score_breakdown,
        recommendations  = req.recommendations,
    )
    return ChatOpenResponse(session_id=req.session_id, opening_message=opening)


@app.post("/chat/message", response_model=ChatResponse)
def chat_message(req: ChatRequest, db: Session = Depends(get_db)):
    """
    Send a user message and get an AI mentor reply.
    Passes full conversation history for multi-turn context.
    Persists conversation history to the database session.
    """
    reply = mentor_chat(
        user_message          = req.user_message,
        conversation_history  = [m.model_dump() for m in req.conversation_history],
        goal_text             = req.goal_text,
        domain                = req.domain,
        score                 = req.score,
        severity              = req.severity,
        gaps                  = req.gaps,
        feedback_text         = req.feedback_text,
        raw_features          = req.raw_features,
        score_breakdown       = req.score_breakdown,
        recommendations       = req.recommendations,
    )

    # Persist updated conversation history (user message + model reply)
    session = db.query(UserSession).filter_by(session_id=req.session_id).first()
    if session:
        history = [m.model_dump() for m in req.conversation_history]
        history.append({"role": "user", "content": req.user_message})
        history.append({"role": "model", "content": reply})
        session.chat_history = history
        db.commit()

    return ChatResponse(session_id=req.session_id, reply=reply)


@app.post("/chat/stream")
async def chat_stream_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    """
    Streaming SSE endpoint for the AI Mentor.
    Returns text chunks as Server-Sent Events.
    Also saves conversation history to the DB on completion.
    """
    async def _event_generator() -> AsyncGenerator[str, None]:
        accumulated = ""
        try:
            gen = mentor_chat_stream(
                user_message          = req.user_message,
                conversation_history  = [m.model_dump() for m in req.conversation_history],
                goal_text             = req.goal_text,
                domain                = req.domain,
                score                 = req.score,
                severity              = req.severity,
                gaps                  = req.gaps,
                feedback_text         = req.feedback_text,
                raw_features          = req.raw_features,
                score_breakdown       = req.score_breakdown,
                recommendations       = req.recommendations,
            )
            for chunk in gen:
                accumulated += chunk
                # SSE format: "data: <json>\n\n"
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
            
            # Save completed stream reply to user session history
            if req.session_id and req.session_id != "freeform":
                session = db.query(UserSession).filter_by(session_id=req.session_id).first()
                if session:
                    history = [m.model_dump() for m in req.conversation_history]
                    history.append({"role": "user", "content": req.user_message})
                    history.append({"role": "model", "content": accumulated})
                    session.chat_history = history
                    db.commit()

            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":       "no-cache",
            "X-Accel-Buffering":   "no",
            "Connection":          "keep-alive",
        },
    )


@app.get("/chat/history/{session_id}")
def get_chat_history(session_id: str, db: Session = Depends(get_db)):
    """
    Retrieve stored conversation history for a session.
    """
    session = db.query(UserSession).filter_by(session_id=session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id":   session_id,
        "chat_history": session.chat_history or [],
    }


@app.post("/chat/greet", response_model=GreetResponse)
def chat_greet(req: GreetRequest):
    """
    Returns the AI mentor's first greeting when the floating widget opens.
    No analysis context needed — works at any time.
    """
    greeting = get_greeting(req.user_name)
    return GreetResponse(greeting=greeting)


@app.post("/chat/freeform", response_model=FreeformResponse)
def chat_freeform_endpoint(req: FreeformRequest, db: Session = Depends(get_db)):
    """
    Free-form GPT-style conversation — works BEFORE and AFTER analysis.
    Saves message history to session DB if session is available in context.
    """
    reply = chat_freeform(
        user_message          = req.user_message,
        conversation_history  = [m.model_dump() for m in req.conversation_history],
        analysis_context      = req.analysis_context,
    )

    # Save to history if session_id is active in context
    session_id = req.analysis_context.get("session_id")
    if session_id and session_id != "freeform":
        session = db.query(UserSession).filter_by(session_id=session_id).first()
        if session:
            history = [m.model_dump() for m in req.conversation_history]
            history.append({"role": "user", "content": req.user_message})
            history.append({"role": "model", "content": reply})
            session.chat_history = history
            db.commit()

    return FreeformResponse(reply=reply)


@app.post("/chat/freeform/stream")
async def chat_freeform_stream_endpoint(req: FreeformRequest, db: Session = Depends(get_db)):
    """
    Streaming SSE endpoint for freeform mentor chat (pre- or post-analysis).
    Persists conversation when session_id is present in analysis_context.
    """
    session_id = req.analysis_context.get("session_id")

    async def _event_generator() -> AsyncGenerator[str, None]:
        accumulated = ""
        try:
            gen = chat_freeform_stream(
                user_message         = req.user_message,
                conversation_history = [m.model_dump() for m in req.conversation_history],
                analysis_context     = req.analysis_context,
            )
            for chunk in gen:
                accumulated += chunk
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

            if session_id and session_id != "freeform":
                session = db.query(UserSession).filter_by(session_id=session_id).first()
                if session:
                    history = [m.model_dump() for m in req.conversation_history]
                    history.append({"role": "user", "content": req.user_message})
                    history.append({"role": "model", "content": accumulated})
                    session.chat_history = history
                    db.commit()

            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
            "Connection":        "keep-alive",
        },
    )


# ─── Dev server entrypoint ────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
