"""
Stats retrieval layer — queries PostgreSQL for domain benchmarks.
Used by the gap engine to compare user goals against reality.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from backend.database import DomainStat, SessionLocal


def get_stats(domain: str, session: Optional[Session] = None) -> list[dict]:
    """
    Return all stats for a given domain as a list of plain dicts.

    Args:
        domain: One of 'education' | 'startup' | 'career' | 'finance' | 'fitness'
        session: Optional SQLAlchemy session (uses a new one if not provided)

    Returns:
        List of stat dicts with keys: stat_key, stat_label, stat_value, stat_unit, notes
    """
    close_after = session is None
    if session is None:
        session = SessionLocal()

    try:
        rows = (
            session.query(DomainStat)
            .filter(DomainStat.domain == domain.lower())
            .all()
        )
        return [
            {
                "stat_key": r.stat_key,
                "stat_label": r.stat_label,
                "stat_value": r.stat_value,
                "stat_unit": r.stat_unit,
                "notes": r.notes,
                "source": r.source,
            }
            for r in rows
        ]
    finally:
        if close_after:
            session.close()


def get_stat_by_key(domain: str, stat_key: str, session: Optional[Session] = None) -> Optional[dict]:
    """Return a single stat by domain + key, or None if not found."""
    close_after = session is None
    if session is None:
        session = SessionLocal()

    try:
        row = (
            session.query(DomainStat)
            .filter(DomainStat.domain == domain.lower(), DomainStat.stat_key == stat_key)
            .first()
        )
        if not row:
            return None
        return {
            "stat_key": row.stat_key,
            "stat_label": row.stat_label,
            "stat_value": row.stat_value,
            "stat_unit": row.stat_unit,
            "notes": row.notes,
        }
    finally:
        if close_after:
            session.close()


def get_benchmark(domain: str, key: str, default: float = 0.0, session: Optional[Session] = None) -> float:
    """Convenience: return just the float value for a stat key."""
    stat = get_stat_by_key(domain, key, session=session)
    return stat["stat_value"] if stat else default
