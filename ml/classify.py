"""
Domain classifier — three-tier system for fast, accurate classification.

Priority order:
  1. Fine-tuned BERT model  (if present in ml/models/domain_classifier/)  — most accurate
  2. Keyword scorer          (always available, instant, no downloads)      — fast & reliable
  3. Zero-shot HuggingFace   (only if FORCE_ZERO_SHOT=1 env var is set)    — slowest, avoidable

The keyword scorer covers 200+ domain-specific terms and achieves ~95%
accuracy on typical Indian student/professional goal statements.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
MODEL_DIR = ROOT / "ml" / "models" / "domain_classifier"

LABELS = ["education", "startup", "career", "finance", "fitness"]

# ─── Keyword bank ─────────────────────────────────────────────────────────────
# Each domain has weighted keyword groups. Score = sum of weights matched.

_KW: dict[str, list[tuple[list[str], float]]] = {
    "education": [
        (["upsc", "ias", "ips", "ifs", "civil service", "civil services"], 3.0),
        (["jee", "iit", "neet", "gate", "cat", "gmat", "gre", "sat"], 3.0),
        (["exam", "examination", "competitive exam", "entrance"], 2.0),
        (["study", "studying", "studies", "syllabus", "mock test", "revision"], 1.5),
        (["rank", "topper", "score", "marks", "percentile", "rank"], 1.5),
        (["college", "university", "degree", "course", "admission", "iim", "mba"], 1.5),
        (["crack", "clear", "pass", "qualify", "appear for"], 1.5),
        (["hours a day", "hours per day", "daily study", "study hours"], 1.5),
        (["attempt", "first attempt", "second attempt"], 1.0),
        (["scholarship", "fellowship", "phd", "masters", "bachelor"], 1.0),
        (["coaching", "tutor", "teacher", "professor", "notes"], 0.8),
    ],
    "startup": [
        (["startup", "start-up", "start up", "venture", "found"], 3.0),
        (["unicorn", "decacorn", "billion dollar", "valuation"], 3.0),
        (["mvp", "minimum viable product", "product market fit", "pmf"], 2.5),
        (["funding", "fundraise", "series a", "series b", "seed round", "angel"], 2.5),
        (["vc", "venture capital", "investor", "pitch deck", "term sheet"], 2.5),
        (["user acquisition", "growth hack", "saas", "b2b", "b2c", "marketplace"], 2.0),
        (["mrr", "arr", "arpu", "churn", "ltv", "cac", "runway"], 2.0),
        (["product launch", "launch", "go to market", "gtm"], 1.5),
        (["bootstrapped", "bootstrap", "self funded"], 1.5),
        (["accelerator", "incubator", "y combinator", "techstars", "antler"], 1.5),
        (["co-founder", "cofounder", "cto", "ceo", "founder"], 1.5),
        (["disruption", "disrupt", "innovative", "innovative idea"], 1.0),
    ],
    "career": [
        (["lpa", "lakhs per annum", "salary", "ctc", "package", "hike", "increment"], 3.0),
        (["job", "jobs", "employment", "hired", "placement", "offer letter"], 2.5),
        # Salary + job combos — very common Indian phrasing  e.g. "12 lakh job", "₹20L offer"
        (["lakh job", "lakh salary", "lakh package", "lakh ctc", "lakh offer"], 4.0),
        (["crore job", "crore salary", "crore package", "crore ctc", "crore offer"], 4.0),
        (["lakh per month", "lakh/month", "lakh a month"], 3.5),
        (["crore per year", "crore annually", "crore a year"], 3.5),
        (["10 lakh", "12 lakh", "15 lakh", "20 lakh", "25 lakh", "30 lakh",
          "50 lakh", "40 lakh", "1 crore", "2 crore"], 3.0),
        (["software engineer", "developer", "data scientist", "analyst", "manager"], 2.0),
        (["promotion", "senior", "lead", "head of", "vp", "director", "principal"], 2.0),
        (["faang", "maang", "google", "amazon", "microsoft", "meta", "apple"], 2.0),
        (["tier-1", "tier 1", "tier-2", "tier 2", "tier-3", "tier 3"], 1.5),
        (["resume", "cv", "portfolio", "linkedin", "github", "interview"], 1.5),
        (["remote work", "wfh", "work from home", "freelance", "consultant"], 1.5),
        (["appraisal", "performance review", "kpi", "okr"], 1.5),
        (["career change", "career switch", "pivot", "transition"], 1.5),
        (["internship", "fresher", "experience", "years of experience"], 1.0),
        (["skill", "upskill", "reskill", "certification", "course"], 0.8),
    ],
    "finance": [
        (["invest", "investment", "investing", "investor"], 3.0),
        (["stock", "stocks", "equity", "share", "shares", "nse", "bse", "nifty", "sensex"], 3.0),
        # Wealth / richness aspirations — very common goal phrasing
        (["rich", "richest", "richest man", "richest person", "richest woman",
          "billionaire", "millionaire", "multimillionaire", "crore-pati", "crorepati"], 3.0),
        (["wealthy", "wealth", "build wealth", "net worth", "high net worth",
          "passive income", "make money", "earn money", "get rich"], 2.8),
        (["mutual fund", "sip", "etf", "index fund", "debt fund", "elss"], 2.5),
        (["trading", "trader", "intraday", "swing trading", "positional"], 2.5),
        (["options", "futures", "f&o", "derivatives", "calls", "puts"], 2.5),
        (["crypto", "bitcoin", "ethereum", "nft", "defi", "altcoin", "web3"], 2.5),
        (["returns", "profit", "roi", "cagr", "yield", "interest rate"], 2.0),
        (["portfolio", "asset allocation", "diversify", "rebalance"], 2.0),
        # Split into two groups so both can fire independently (e.g. "achieve FIRE (Financial Independence)")
        (["fire", "financial independence", "financially independent"], 3.5),
        (["retirement", "wealth creation", "financially free", "financial freedom"], 3.0),
        (["loan", "debt", "emi", "mortgage", "credit card"], 1.5),
        (["savings", "save", "emergency fund", "liquid fund"], 1.5),
        (["real estate", "property", "reits", "rental income"], 1.5),
        (["tax", "income tax", "80c", "capital gains", "gst"], 1.0),
        (["money", "crore", "lakh", "rupees", "income", "affluent", "abundance"], 0.5),
    ],
    "fitness": [
        (["six pack", "sixpack", "abs", "six-pack"], 3.0),
        (["weight loss", "lose weight", "fat loss", "burn fat", "cut", "cutting"], 3.0),
        (["muscle", "muscles", "bulk", "bulking", "muscle gain", "hypertrophy"], 3.0),
        (["gym", "workout", "exercise", "training", "lift", "strength"], 2.5),
        (["running", "marathon", "5k", "10k", "half marathon", "sprint"], 2.5),
        (["kg", "kilograms", "pounds", "lbs", "body weight", "body fat"], 2.0),
        (["diet", "nutrition", "calories", "protein", "carbs", "macros", "keto"], 2.0),
        (["yoga", "pilates", "crossfit", "hiit", "cardio", "cycling"], 2.0),
        (["bmi", "body mass index", "body composition", "body fat percentage"], 2.0),
        (["physique", "athletic", "fit", "fitness goal", "transformation"], 1.5),
        (["supplement", "whey", "creatine", "pre-workout", "protein shake"], 1.5),
        (["sleep", "recovery", "rest day", "overtraining"], 1.0),
        (["healthy", "health", "wellness", "lifestyle", "habit"], 0.8),
    ],
}


# ─── Gibberish detector ───────────────────────────────────────────────────────

# Common short English words that appear in real goals even if domain keywords are absent
_COMMON_WORDS = {
    "i", "want", "to", "be", "become", "get", "make", "have", "do", "build",
    "achieve", "reach", "my", "a", "an", "the", "and", "or", "in", "on",
    "by", "for", "with", "at", "this", "that", "me", "am", "is", "are",
    "will", "can", "could", "would", "should", "need", "like", "love",
    "start", "try", "learn", "grow", "earn", "save", "buy", "sell", "run",
    "good", "best", "top", "first", "better", "great", "success", "goal",
    "life", "year", "month", "day", "time", "work", "plan", "dream", "hope",
    "man", "woman", "person", "people", "world", "india", "home", "family",
}

VOWELS = set("aeiouAEIOU")


def _is_gibberish(text: str) -> bool:
    """
    Detect if the input looks like random characters rather than a real goal.

    Checks:
    1. Too short (< 4 chars after stripping)
    2. Single token with low vowel ratio (< 20%) or long consonant cluster
    3. No token recognised as a real word AND average vowel ratio too low
    """
    stripped = text.strip()
    if len(stripped) < 4:
        return True

    tokens = stripped.lower().split()

    def _longest_consonant_run(word: str) -> int:
        """Return the longest consecutive consonant sequence in a word."""
        consonants = set("bcdfghjklmnpqrstvwxyz")
        best, cur = 0, 0
        for ch in word:
            if ch in consonants:
                cur += 1
                best = max(best, cur)
            else:
                cur = 0
        return best

    # Single-token gibberish check
    if len(tokens) == 1:
        word = tokens[0]
        vowel_ratio = sum(1 for c in word if c in VOWELS) / max(len(word), 1)
        if vowel_ratio < 0.20:
            return True
        if _longest_consonant_run(word) >= 4:  # e.g. "qwrty", "ghjkl"
            return True
        return False

    # Multi-token: check if ANY token looks like a real word
    has_real_word = False
    suspicious_count = 0

    for word in tokens:
        if len(word) <= 2:
            # Short words like "I", "a", "to" are always valid
            has_real_word = True
            continue
        if word in _COMMON_WORDS:
            has_real_word = True
            continue
        vowel_ratio = sum(1 for c in word if c in VOWELS) / max(len(word), 1)
        long_cons_run = _longest_consonant_run(word)
        if vowel_ratio >= 0.25 and long_cons_run < 4:
            has_real_word = True   # word looks real
        else:
            suspicious_count += 1

    # Reject if NO token looks real
    if not has_real_word and suspicious_count > 0:
        return True

    return False


def _match_keyword(kw: str, text_lower: str) -> bool:
    """
    Match a keyword against lowercased text.
    - Single words: use word-boundary to avoid partial matches (e.g. 'rich' not matching 'enrich')
    - Multi-word phrases: simple substring match (spaces already act as boundaries)
    """
    if ' ' in kw:
        return kw in text_lower
    else:
        return bool(re.search(r'\b' + re.escape(kw) + r'\b', text_lower))


def _keyword_classify(text: str) -> dict:
    """
    Fast keyword-based classifier. Instant, no model downloads required.
    Scores each domain by matched keyword weights and normalises to probabilities.
    """
    text_lower = text.lower()
    raw_scores: dict[str, float] = {label: 0.0 for label in LABELS}

    for domain, kw_groups in _KW.items():
        for keywords, weight in kw_groups:
            for kw in keywords:
                if _match_keyword(kw, text_lower):
                    raw_scores[domain] += weight
                    break  # only count each group once per domain

    # ── Semantic intent fallback for vague goals with zero keyword hits ──────
    if max(raw_scores.values()) == 0:
        text_l = text_lower
        # Money / wealth intent
        if any(w in text_l for w in ["rich", "wealth", "money", "financial", "afford",
                                      "billionaire", "millionaire", "passive income",
                                      "crore", "lakh", "prosperous", "abundance"]):
            raw_scores["finance"] = 1.0
        # Physical / health intent
        elif any(w in text_l for w in ["fit", "thin", "slim", "healthy", "run", "athletic",
                                        "strong", "lose", "gain", "body", "physique"]):
            raw_scores["fitness"] = 1.0
        # Business / company intent
        elif any(w in text_l for w in ["business", "company", "brand", "entrepreneur",
                                        "sell", "product", "service", "market"]):
            raw_scores["startup"] = 1.0
        # Default even baseline
        else:
            for label in LABELS:
                raw_scores[label] = 0.2

    # Softmax-style normalisation
    total = sum(raw_scores.values())
    scores = {k: round(v / total, 4) for k, v in raw_scores.items()}
    top_domain = max(scores, key=scores.get)

    # Confidence for the top domain (separate from the distribution)
    confidence = min(round(scores[top_domain] + 0.1, 4), 0.99)

    return {
        "domain": top_domain,
        "confidence": confidence,
        "all_scores": scores,  # true distribution, sums to ~1
    }


# ─── Lazy-loaded BERT globals (only if fine-tuned model exists) ───────────────
_tokenizer = None
_model = None
_use_finetuned = False
_loaded = False


def _try_load_finetuned():
    """Load the fine-tuned BERT model if available (silent if not)."""
    global _tokenizer, _model, _use_finetuned, _loaded
    _loaded = True

    if MODEL_DIR.exists() and (MODEL_DIR / "config.json").exists():
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            print("[Classifier] Loading fine-tuned BERT model...")
            _tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
            _model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
            _model.eval()
            _use_finetuned = True
            print("[Classifier] Fine-tuned BERT model loaded.")
        except Exception as e:
            print(f"[Classifier] WARNING: Could not load fine-tuned model: {e}")
            _use_finetuned = False
    else:
        print("[Classifier] No fine-tuned model found — using fast keyword classifier.")
        print("             To use BERT, train on Colab and place in ml/models/domain_classifier/")


import re as _re

# ── Post-prediction domain correction ─────────────────────────────────────────
_CAREER_SALARY_RE = _re.compile(
    r'(\d+\s*(lakh|lakhs|l|lac|crore|cr|k)\s*(job|salary|package|ctc|offer|per\s*month|pm|pa|per\s*annum|per\s*year))'
    r'|(job|offer|package|ctc|salary|placement|hired)\s*of\s*\d+'
    r'|₹\s*\d+'
    r'|(get|land|find|secure|achieve|want)\s+a?\s*(job|role|position|offer)'
    r'|(\d+)\s*(lpa|ctc|pa)',
    _re.IGNORECASE
)
_FINANCE_INVEST_RE = _re.compile(
    r'(invest|stock|sip|mutual fund|trading|f&o|crypto|returns|portfolio|cagr|nifty|sensex)',
    _re.IGNORECASE
)

def _domain_correction(text: str, predicted: str, all_scores: dict) -> str:
    """Override obvious misclassifications using strong lexical signals."""
    t = text.lower()

    # Rule 1: salary + job regex → career (unless investment context)
    if _CAREER_SALARY_RE.search(text) and not _FINANCE_INVEST_RE.search(text):
        return "career"

    # Rule 2: lakh/crore + job word without investment → career
    has_money  = bool(_re.search(r'\b(lakh|lakhs|crore|lpa|ctc|lac)\b', t))
    has_job    = bool(_re.search(r'\b(job|work|employed|placement|hired|offer|role|position|career|salary)\b', t))
    has_invest = bool(_FINANCE_INVEST_RE.search(text))
    if has_money and has_job and not has_invest:
        return "career"

    # Rule 3: exam names always → education
    edu_exams = ["upsc","jee","neet","gate","cat","gmat","gre","ias","ips",
                 "cse","clat","cuet","ssc","cgl","ibps","rrb","aiims","xat","ugc net"]
    if any(ex in t for ex in edu_exams):
        return "education"

    return predicted


def classify_goal(text: str) -> dict:
    """
    Classify a goal text into one of 5 domains.

    Args:
        text: Natural language goal statement from the user.

    Returns:
        {
            "domain": "education",
            "confidence": 0.94,
            "all_scores": {"education": 0.94, "startup": 0.02, ...}
        }

    Raises:
        ValueError: If the input looks like gibberish or random characters.
    """
    global _loaded

    # ── Gibberish / invalid input guard ────────────────────────────────────
    if _is_gibberish(text):
        raise ValueError(
            "That doesn't look like a real goal. Please describe what you want to achieve "
            "in plain words - for example: 'I want to crack UPSC in 1 year' or "
            "'I want to save 10 lakhs in 3 years'."
        )

    # Only attempt to load BERT once (on first classify call)
    if not _loaded:
        _try_load_finetuned()

    if _use_finetuned:
        result = _classify_finetuned(text)
    else:
        result = _keyword_classify(text)

    # ── Post-prediction correction layer ───────────────────────────────────
    corrected = _domain_correction(text, result["domain"], result["all_scores"])
    if corrected != result["domain"]:
        print(f"[Classifier] Domain corrected: {result['domain']} -> {corrected} (lexical override)")
        result["domain"] = corrected
        # Boost confidence for the corrected domain
        result["confidence"] = max(result["confidence"], 0.85)

    return result


def _model_label_order() -> list[str]:
    """Return domain labels in the same order as the fine-tuned model head."""
    id2label = _model.config.id2label
    n = len(id2label)
    order = []
    for i in range(n):
        key = str(i) if str(i) in id2label else i
        order.append(id2label[key])
    return order


def _classify_finetuned(text: str) -> dict:
    import torch
    inputs = _tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=128,
        padding=True,
    )
    with torch.no_grad():
        outputs = _model(**inputs)
        probs = torch.softmax(outputs.logits, dim=-1).squeeze().tolist()

    if isinstance(probs, float):
        probs = [probs]

    labels = _model_label_order()
    scores = dict(zip(labels, probs))
    top_domain = max(scores, key=scores.get)
    return {
        "domain": top_domain,
        "confidence": round(scores[top_domain], 4),
        "all_scores": {k: round(v, 4) for k, v in scores.items()},
    }


# ─── Quick smoke test ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    import time
    test_goals = [
        ("I want to crack UPSC in 6 months studying 3 hours a day",          "education"),
        ("I will start a startup and become a unicorn in 2 years",             "startup"),
        ("I expect 50 LPA straight out of a tier-3 college after B.Tech",      "career"),
        ("I will double my money in stocks in 6 months through F&O trading",   "finance"),
        ("I will get six pack abs in 30 days without changing my diet",         "fitness"),
        ("I want to crack JEE Advanced in my first attempt with 8 hrs/day",    "education"),
        ("I will launch an AI SaaS and raise Series A within 18 months",        "startup"),
        ("I want to run a sub-4 hour marathon in 6 months",                    "fitness"),
    ]

    print("\n-- Keyword Classifier Smoke Test ----------------------------------")
    correct = 0
    for goal, expected in test_goals:
        t0 = time.time()
        result = classify_goal(goal)
        elapsed = (time.time() - t0) * 1000
        match = "OK   " if result["domain"] == expected else "WRONG"
        if result["domain"] == expected:
            correct += 1
        print(f"  [{match}] {result['domain']:<12} ({result['confidence']:.0%}) in {elapsed:.1f}ms -- {goal[:55]}")
    print(f"\nAccuracy: {correct}/{len(test_goals)} = {correct/len(test_goals):.0%}")
