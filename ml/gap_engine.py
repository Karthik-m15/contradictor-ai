"""
Gap Analysis Engine — backward-compatibility shim.

All scoring logic has been moved to ml/reality_engine.py (Phase 4–5 refactor).

Rationale for replacement:
  The previous implementation used XGBoost trained on 2,000 synthetic random
  samples and SHAP for a 3-feature near-linear model.  This provided no genuine
  ML benefit over a direct weighted formula, added unnecessary startup latency,
  and produced abstract factor names that were hard to explain to users.

  The new engine is:
  - Deterministic and fully reproducible
  - Explainable: every deduction has a named factor and human-readable reason
  - Fast: no model loading or SHAP computation
  - Extensible: add a new domain module without touching existing code

This shim re-exports compute_reality_score so that existing imports in
backend/main.py continue to work without any changes.
"""
from ml.reality_engine import compute_reality_score  # noqa: F401

__all__ = ["compute_reality_score"]
