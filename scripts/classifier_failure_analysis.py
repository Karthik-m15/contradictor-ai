"""
Phase 2 — Classifier Failure Analysis
Evaluates BERT, keyword-only, and hybrid (with domain correction) classifiers.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

LABELS = ["education", "startup", "career", "finance", "fitness"]

# ─── Import classifier internals ─────────────────────────────────────────────
from ml import classify as clf_mod

# ─── Load data ───────────────────────────────────────────────────────────────
DATA_PATH = ROOT / "data" / "training_data.csv"
df = pd.read_csv(DATA_PATH)
if "text" in df.columns:
    df = df.rename(columns={"text": "goal_text", "label": "domain"})
df = df[df["domain"].isin(LABELS)].reset_index(drop=True)

_, test_df = train_test_split(
    df, test_size=0.15, random_state=42, stratify=df["domain"]
)
print(f"Test set size: {len(test_df)} (15% holdout, seed=42 — matches train_bert.py)\n")


def predict_bert_raw(text: str) -> str:
    """BERT only — no gibberish guard, no domain correction."""
    if not clf_mod._loaded:
        clf_mod._try_load_finetuned()
    if clf_mod._use_finetuned:
        return clf_mod._classify_finetuned(text)["domain"]
    return clf_mod._keyword_classify(text)["domain"]


def predict_keyword(text: str) -> str:
    return clf_mod._keyword_classify(text)["domain"]


def predict_hybrid(text: str) -> str:
    """Full production path (minus gibberish guard for test set)."""
    if not clf_mod._loaded:
        clf_mod._try_load_finetuned()
    if clf_mod._use_finetuned:
        result = clf_mod._classify_finetuned(text)
    else:
        result = clf_mod._keyword_classify(text)
    return clf_mod._domain_correction(text, result["domain"], result["all_scores"])


def evaluate(name: str, predict_fn) -> dict:
    truths, preds = [], []
    for _, row in test_df.iterrows():
        truths.append(row["domain"])
        preds.append(predict_fn(row["goal_text"]))
    acc = accuracy_score(truths, preds)
    prec, rec, f1, support = precision_recall_fscore_support(
        truths, preds, labels=LABELS, zero_division=0
    )
    per_class_acc = {}
    for label in LABELS:
        mask = [t == label for t in truths]
        if sum(mask) == 0:
            per_class_acc[label] = 0.0
        else:
            correct = sum(1 for t, p in zip(truths, preds) if t == label and p == label)
            per_class_acc[label] = correct / sum(mask)
    cm = confusion_matrix(truths, preds, labels=LABELS)
    return {
        "name": name,
        "accuracy": acc,
        "precision": dict(zip(LABELS, prec)),
        "recall": dict(zip(LABELS, rec)),
        "f1": dict(zip(LABELS, f1)),
        "per_class_acc": per_class_acc,
        "support": dict(zip(LABELS, support)),
        "cm": cm,
        "truths": truths,
        "preds": preds,
    }


# Reset classifier state for clean load
clf_mod._loaded = False
clf_mod._use_finetuned = False
clf_mod._try_load_finetuned()
bert_available = clf_mod._use_finetuned
print(f"Fine-tuned BERT available: {bert_available}\n")

results = []
if bert_available:
    results.append(evaluate("BERT (raw)", predict_bert_raw))
    results.append(evaluate("BERT + domain correction", predict_hybrid))
results.append(evaluate("Keyword only", predict_keyword))

# ─── Print reports ───────────────────────────────────────────────────────────
for r in results:
    print("=" * 70)
    print(f"  {r['name']}")
    print("=" * 70)
    print(f"Overall Accuracy: {r['accuracy']:.4f} ({r['accuracy']*100:.2f}%)\n")
    print(f"{'Domain':<12} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Per-Class Acc':>14} {'Support':>8}")
    print("-" * 66)
    for label in LABELS:
        print(
            f"{label:<12} {r['precision'][label]:>10.4f} {r['recall'][label]:>10.4f} "
            f"{r['f1'][label]:>10.4f} {r['per_class_acc'][label]:>14.4f} {r['support'][label]:>8}"
        )
    print("\nConfusion Matrix (rows=true, cols=predicted):")
    print(f"{'':12} " + " ".join(f"{l:>10}" for l in LABELS))
    for i, label in enumerate(LABELS):
        row = " ".join(f"{v:>10}" for v in r["cm"][i])
        print(f"{label:<12} {row}")
    print()

# ─── Keyword leakage analysis on training data ─────────────────────────────
print("=" * 70)
print("  DATASET KEYWORD LEAKAGE ANALYSIS")
print("=" * 70)

DOMAIN_SIGNATURES = {
    "education": ["upsc", "jee", "neet", "gate", "cat", "exam", "study", "iit", "ias", "mba", "iim"],
    "startup": ["startup", "unicorn", "mvp", "funding", "vc", "saas", "founder", "pitch", "series a"],
    "career": ["lpa", "job", "salary", "ctc", "placement", "offer", "google", "microsoft", "faang"],
    "finance": ["invest", "stock", "sip", "trading", "crypto", "returns", "portfolio", "mutual fund", "fire"],
    "fitness": ["gym", "workout", "weight", "muscle", "diet", "abs", "marathon", "kg", "fat loss"],
}

def has_any(text: str, kws: list[str]) -> bool:
    t = text.lower()
    return any(kw in t for kw in kws)

leakage_rows = []
for _, row in df.iterrows():
    text, true_label = row["goal_text"], row["domain"]
    hits = {d: has_any(text, kws) for d, kws in DOMAIN_SIGNATURES.items()}
    n_domains = sum(hits.values())
    wrong_domain_hits = [d for d, h in hits.items() if h and d != true_label]
    leakage_rows.append({
        "true_label": true_label,
        "n_domain_signatures": n_domains,
        "wrong_domain_hits": wrong_domain_hits,
        "has_cross_signature": len(wrong_domain_hits) > 0,
    })

leak_df = pd.DataFrame(leakage_rows)
print(f"Total training examples: {len(df)}")
print(f"Examples with ZERO domain signature keywords: {(leak_df['n_domain_signatures']==0).sum()} ({100*(leak_df['n_domain_signatures']==0).mean():.1f}%)")
print(f"Examples with cross-domain signature keywords: {leak_df['has_cross_signature'].sum()} ({100*leak_df['has_cross_signature'].mean():.1f}%)")
print("\nPer-domain: % with at least one signature keyword from ANOTHER domain:")
for label in LABELS:
    subset = leak_df[leak_df["true_label"] == label]
    pct = 100 * subset["has_cross_signature"].mean()
    print(f"  {label:<12}: {pct:.1f}%")

# Unique text collision rate (duplicate templates)
dup_rate = 1 - df["goal_text"].nunique() / len(df)
print(f"\nDuplicate/near-duplicate texts: {len(df) - df['goal_text'].nunique()} ({100*dup_rate:.2f}% of dataset)")

# ─── BERT misclassification patterns ─────────────────────────────────────────
if bert_available:
    bert_r = results[0]
    print("\n" + "=" * 70)
    print("  BERT FAILURE PATTERN ANALYSIS")
    print("=" * 70)
    misclassified = []
    for (_, row), pred in zip(test_df.iterrows(), bert_r["preds"]):
        if row["domain"] != pred:
            misclassified.append((row["goal_text"], row["domain"], pred))
    print(f"Misclassified on test set: {len(misclassified)} / {len(test_df)} ({100*len(misclassified)/len(test_df):.1f}%)")

    # Top confusion pairs
    pair_counts = Counter((t, p) for t, p in zip(bert_r["truths"], bert_r["preds"]) if t != p)
    print("\nTop confusion pairs (true -> pred):")
    for (t, p), cnt in pair_counts.most_common(10):
        print(f"  {t:12} -> {p:12}: {cnt}")

    # Sample failures per true class
    print("\nSample misclassifications per true domain:")
    by_true = defaultdict(list)
    for text, true, pred in misclassified:
        by_true[true].append((text[:80], pred))
    for label in LABELS:
        samples = by_true[label][:3]
        print(f"\n  [{label}]")
        for text, pred in samples:
            print(f"    -> {pred}: {text}")

# ─── Cross-domain manual test set ────────────────────────────────────────────
print("\n" + "=" * 70)
print("  CROSS-DOMAIN / AMBIGUOUS GOALS (manual benchmark)")
print("=" * 70)
CROSS_DOMAIN = [
    ("I want to crack GATE and get a 25 LPA package.", "education+career"),
    ("I want financial freedom by building a fintech startup.", "finance+startup"),
    ("I want to lose weight before starting my company.", "fitness+startup"),
    ("I want to invest in stocks to pay for my MBA.", "finance+education"),
    ("Get rich by clearing UPSC and joining IAS.", "finance+education"),
    ("I want a 20 LPA job after cracking CAT.", "career+education"),
    ("Build muscle while preparing for JEE.", "fitness+education"),
    ("Start a SaaS and earn passive income.", "startup+finance"),
    ("I will become a data scientist and invest in crypto.", "career+finance"),
    ("Crack NEET and open a health startup.", "education+startup"),
    ("I want to be fit enough to run a marathon and get promoted to manager.", "fitness+career"),
    ("Save 50 lakhs through SIP while studying for UPSC.", "finance+education"),
]

print(f"{'Expected':<22} {'BERT raw':<12} {'Keyword':<12} {'Hybrid':<12} Goal")
print("-" * 100)
for text, expected in CROSS_DOMAIN:
    bert_p = predict_bert_raw(text) if bert_available else "n/a"
    kw_p = predict_keyword(text)
    hy_p = predict_hybrid(text)
    print(f"{expected:<22} {bert_p:<12} {kw_p:<12} {hy_p:<12} {text[:45]}")

print("\nDone.")
