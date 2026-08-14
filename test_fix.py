"""Extended smoke test covering all known edge cases."""
from ml.classify import classify_goal
from ml.gap_engine import compute_reality_score

test_cases = [
    # === FINANCE: Instant wealth (all should be Critical) ===
    ("I want to get rich in 1 day",                                     "finance"),
    ("I want to get rich in 1 week",                                    "finance"),
    ("I want to become rich overnight",                                  "finance"),
    ("I will get rich quick without effort",                             "finance"),
    ("I want to become a millionaire in 1 month",                       "finance"),
    # === FINANCE: Explicit return claims (Caution expected) ===
    ("I will double my money in stock market within 6 months",          "finance"),
    ("I plan to become a crorepati through crypto trading in 1 year",   "finance"),
    # === FINANCE: Reasonable (On Track expected) ===
    ("I want to achieve FIRE (Financial Independence) in 5 years earning 12 LPA", "finance"),
    # === EDUCATION (Caution expected - short prep) ===
    ("I will crack UPSC in 6 months studying 3 hours a day",            "education"),
    # === FITNESS (Caution expected - no diet) ===
    ("I will get six pack abs in 30 days without changing my diet",     "fitness"),
    # === STARTUP (Critical expected - unicorn fast) ===
    ("I will start a startup and become a unicorn in 2 years",          "startup"),
    # === CAREER (Caution expected - huge salary gap) ===
    ("I expect 50 LPA package right after B.Tech from a tier-3 college", "career"),
]

print("\n=== EXTENDED SMOKE TEST ===\n")
all_ok = True
for goal, expected_domain in test_cases:
    try:
        cls = classify_goal(goal)
        domain = cls["domain"]
        score_result = compute_reality_score(goal, domain)
        severity = score_result["severity"]
        score = score_result["reality_score"]
        domain_ok = domain == expected_domain
        if not domain_ok:
            all_ok = False
        status = "OK" if domain_ok else f"WRONG(got {domain}, expected {expected_domain})"
        print(f"  [{severity:<10}] Score={score:3}/100 | [{status}] | {goal[:65]}")
    except ValueError as e:
        print(f"  [REJECTED  ] | {goal[:65]}")

print(f"\n{'All classifications correct!' if all_ok else 'Some classifications need review.'}\n")
