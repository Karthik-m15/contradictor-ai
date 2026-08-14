import os
os.environ["PYTHONIOENCODING"] = "utf-8"
from ml.classify import classify_goal

gibberish = [
    "dfarghujhbtyehtvtjeyjyt",
    "asdfghjkl",
    "qwerty",
    "xyzxyzxyz",
    "hgfdsapoiuy",
    "bbbbbbbbbbb",
]

valid = [
    "I want to be the richest man",
    "I want to crack UPSC in 6 months",
    "I want to lose 10 kg in 2 months",
    "I want to get a job at Google",
    "I want to become a millionaire",
]

print("\n-- Gibberish inputs (should all raise errors) --")
for t in gibberish:
    try:
        r = classify_goal(t)
        print(f"  FAIL - classified as {r['domain']}: {t}")
    except ValueError as e:
        print(f"  OK   - rejected: '{t}'")

print("\n-- Valid inputs (should all classify correctly) --")
for t in valid:
    try:
        r = classify_goal(t)
        print(f"  {r['domain']:10} ({r['confidence']:.0%})  ->  {t}")
    except ValueError as e:
        print(f"  FAIL - rejected valid input: {t}")
