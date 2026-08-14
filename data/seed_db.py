"""
Seed script — reads data/stats.json and inserts all stats into PostgreSQL.
Run this once after `docker-compose up -d db`.

Usage:
    python data/seed_db.py
"""
import json
import os
import sys
from pathlib import Path

# Allow running from any directory
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from sqlalchemy import text

load_dotenv(ROOT / ".env")

from backend.database import DomainStat, SessionLocal, engine  # noqa: E402


def seed():
    stats_path = ROOT / "data" / "stats.json"
    with open(stats_path, encoding="utf-8") as f:
        all_stats: dict = json.load(f)

    session = SessionLocal()

    try:
        # Wipe existing rows so re-running is idempotent
        session.execute(text("DELETE FROM domain_stats"))
        session.commit()
        print("🗑️  Cleared existing domain_stats rows.")

        total = 0
        for domain, stats_list in all_stats.items():
            for stat in stats_list:
                row = DomainStat(
                    domain=domain,
                    stat_key=stat["stat_key"],
                    stat_label=stat["stat_label"],
                    stat_value=stat["stat_value"],
                    stat_unit=stat.get("stat_unit"),
                    source=stat.get("source"),
                    source_url=stat.get("source_url"),
                    notes=stat.get("notes"),
                )
                session.add(row)
                total += 1

            session.commit()
            count = session.query(DomainStat).filter_by(domain=domain).count()
            print(f"  ✅ {domain:<12} → {count} rows inserted")

        print(f"\n🎉 Total rows seeded: {total}")

    except Exception as e:
        session.rollback()
        print(f"❌ Seeding failed: {e}")
        raise
    finally:
        session.close()


def verify():
    """Print per-domain counts to confirm data loaded correctly."""
    session = SessionLocal()
    try:
        print("\n📊 Verification — Row counts per domain:")
        domains = ["education", "startup", "career", "finance", "fitness"]
        for domain in domains:
            count = session.query(DomainStat).filter_by(domain=domain).count()
            status = "✅" if count >= 5 else "⚠️ "
            print(f"  {status} {domain:<12} → {count} rows")
    finally:
        session.close()


if __name__ == "__main__":
    seed()
    verify()
