"""Validation smoke test for the Reality Engine."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from ml.reality_engine import compute_reality_score

tests = [
    ("I want to crack UPSC in 6 months studying 3 hours a day", "education"),
    ("I want to crack UPSC in 3 years studying 10 hours a day", "education"),
    ("I will start a startup and become a unicorn in 2 years", "startup"),
    ("I expect 50 LPA straight out of a tier-3 college", "career"),
    ("I will double my money in stocks in 6 months through FnO trading", "finance"),
    ("I will get six pack abs in 30 days without changing my diet", "fitness"),
    ("I want to lose 20kg in 1 month without diet or gym", "fitness"),
    ("I want to crack JEE in 2 years studying 8 hours a day", "education"),
]

print("Reality Engine Smoke Test")
print("="*60)
ok = 0
fails = []
for goal, domain in tests:
    result = compute_reality_score(goal, domain)
    s = result["reality_score"]
    sev = result["severity"]
    bd = result["score_breakdown"]
    recs = result["recommendations"]
    print(f"Goal: {goal[:55]}")
    print(f"  Score={s}/100  Severity={sev}  Factors={len(bd)}  Recs={len(recs)}")
    for d in bd:
        print(f"    {d['factor']:<30} {d['deduction']:>+6.1f}")
    print()
    # Validate extreme cases
    if "unicorn" in goal.lower() and s >= 60:
        fails.append(f"FAIL: unicorn startup scored too high ({s})")
    if "3 years" in goal.lower() and "UPSC" in goal and s < 60:
        fails.append(f"FAIL: realistic UPSC scored too low ({s})")
    ok += 1

print(f"{ok}/{len(tests)} tests completed.")
if fails:
    for f in fails:
        print(f"  {f}")
else:
    print("All sanity checks passed.")
