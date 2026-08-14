"""
SQLAlchemy ORM models for AI Reality Engine.
Mirrors backend/schema.sql — used by FastAPI endpoints.

Phase 6 additions:
  - UserSession.chat_history (JSON) — persistent conversation history
  - UserSession.score_breakdown (JSON) — named deductions from new engine

Phase 8 additions:
  - DomainStat.reliability (Float) — data reliability score 0–1
  - DomainStat.publication_year (Integer) — year of original publication
  - DomainStat.last_updated (Date) — when this record was last reviewed

Database: PostgreSQL (required). SQLite is a development fallback only.
"""
import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import (
    JSON,
    Column,
    Date,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

ROOT = Path(__file__).parent.parent

_PG_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://reality_user:reality_pass@localhost:5432/reality_engine",
)
_SQLITE_URL = f"sqlite:///{ROOT / 'data' / 'reality_engine.db'}"


def _make_engine():
    """Try PostgreSQL first; fall back to SQLite if it's unreachable."""
    if _PG_URL.startswith("postgresql"):
        try:
            eng = create_engine(
                _PG_URL,
                echo=False,
                pool_pre_ping=True,
                connect_args={},
            )
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("[DB] Connected to PostgreSQL")
            return eng, False
        except Exception as e:
            print(f"[DB] WARNING: PostgreSQL unavailable ({e.__class__.__name__})")
            print(f"[DB] Falling back to SQLite at {_SQLITE_URL}")
    # SQLite fallback (also used if DATABASE_URL already points to sqlite://)
    eng = create_engine(
        _SQLITE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )
    print(f"[DB] Using SQLite database at {ROOT / 'data' / 'reality_engine.db'}")
    return eng, True


engine, _USING_SQLITE = _make_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
DATABASE_URL = str(engine.url)


class Base(DeclarativeBase):
    pass


# ─── Models ──────────────────────────────────────────────────────────────────


class DomainStat(Base):
    """Ground-truth statistics for each domain."""

    __tablename__ = "domain_stats"

    id               = Column(Integer, primary_key=True, index=True)
    domain           = Column(String(50), nullable=False, index=True)
    stat_key         = Column(String(100), nullable=False)
    stat_label       = Column(String(255), nullable=False)
    stat_value       = Column(Float, nullable=False)
    stat_unit        = Column(String(50))
    source           = Column(String(255))
    source_url       = Column(Text)
    notes            = Column(Text)
    # Phase 8 additions
    reliability      = Column(Float, default=0.9)        # 0–1 confidence in this stat
    publication_year = Column(Integer, default=2023)     # year of source publication
    last_updated     = Column(Date, default=date.today)
    date_accessed    = Column(Date, default=date.today)
    created_at       = Column(DateTime, default=datetime.utcnow)


class UserSession(Base):
    """Records every user analysis run."""

    __tablename__ = "user_sessions"

    id              = Column(Integer, primary_key=True, index=True)
    session_id      = Column(String(36), index=True)
    goal_text       = Column(Text, nullable=False)
    detected_domain = Column(String(50))
    confidence      = Column(Float)
    reality_score   = Column(Integer)
    severity        = Column(String(20))
    gaps            = Column(JSON)
    shap_values     = Column(JSON)
    score_breakdown = Column(JSON)      # Phase 6: named deductions
    chat_history    = Column(JSON)      # Phase 6: persistent conversation
    mode            = Column(String(10), default="brutal")
    feedback_text   = Column(Text)
    action_plan     = Column(JSON)
    created_at      = Column(DateTime, default=datetime.utcnow)


# ─── Helpers ─────────────────────────────────────────────────────────────────


def get_db():
    """FastAPI dependency: yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all tables if they don't exist (dev only — use schema.sql in prod)."""
    Base.metadata.create_all(bind=engine)


def ensure_columns() -> None:
    """
    Additive migration for existing databases (SQLite dev fallback).
    Adds Phase 6/8 columns if tables were created before they existed.
    """
    from sqlalchemy import inspect

    insp = inspect(engine)
    table_names = set(insp.get_table_names())

    with engine.begin() as conn:
        if "user_sessions" in table_names:
            cols = {c["name"] for c in insp.get_columns("user_sessions")}
            if "score_breakdown" not in cols:
                conn.execute(text("ALTER TABLE user_sessions ADD COLUMN score_breakdown JSON"))
                print("[DB] Added user_sessions.score_breakdown")
            if "chat_history" not in cols:
                conn.execute(text("ALTER TABLE user_sessions ADD COLUMN chat_history JSON"))
                print("[DB] Added user_sessions.chat_history")

        if "domain_stats" in table_names:
            cols = {c["name"] for c in insp.get_columns("domain_stats")}
            if "reliability" not in cols:
                conn.execute(text("ALTER TABLE domain_stats ADD COLUMN reliability FLOAT DEFAULT 0.9"))
                print("[DB] Added domain_stats.reliability")
            if "publication_year" not in cols:
                conn.execute(text("ALTER TABLE domain_stats ADD COLUMN publication_year INTEGER DEFAULT 2023"))
                print("[DB] Added domain_stats.publication_year")
            if "last_updated" not in cols:
                conn.execute(text("ALTER TABLE domain_stats ADD COLUMN last_updated DATE"))
                print("[DB] Added domain_stats.last_updated")


def ensure_seeded() -> None:
    """
    Additive seed: insert stats from data/stats.json if not already present.
    Checks by (domain, stat_key) — safe to call on every startup.
    Will not duplicate or overwrite existing rows.
    """
    db = SessionLocal()
    try:
        stats_path = ROOT / "data" / "stats.json"
        if not stats_path.exists():
            print(f"[DB] WARNING: stats.json not found at {stats_path} -- skipping seed.")
            return

        with open(stats_path, encoding="utf-8") as f:
            all_stats: dict = json.load(f)

        # Build set of existing (domain, stat_key) pairs for fast lookup
        existing = set(
            db.query(DomainStat.domain, DomainStat.stat_key).all()
        )

        inserted = 0
        for domain, stats_list in all_stats.items():
            for stat in stats_list:
                key = (domain, stat["stat_key"])
                if key in existing:
                    continue  # already seeded — skip
                row = DomainStat(
                    domain           = domain,
                    stat_key         = stat["stat_key"],
                    stat_label       = stat["stat_label"],
                    stat_value       = stat["stat_value"],
                    stat_unit        = stat.get("stat_unit"),
                    source           = stat.get("source"),
                    source_url       = stat.get("source_url"),
                    notes            = stat.get("notes"),
                    reliability      = stat.get("reliability", 0.9),
                    publication_year = stat.get("publication_year", 2023),
                    last_updated     = date.today(),
                )
                db.add(row)
                inserted += 1

        db.commit()

        total = db.query(DomainStat).count()
        if inserted > 0:
            print(f"[DB] Seeded {inserted} new stats rows. Total: {total}")
        else:
            print(f"[DB] domain_stats already has {total} rows — no new rows needed.")

    except Exception as e:
        db.rollback()
        print(f"[DB] ERROR: Auto-seed failed: {e}")
    finally:
        db.close()


def check_connection() -> bool:
    """Verify database connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"DB connection failed: {e}")
        return False
