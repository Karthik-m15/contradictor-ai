"""Validate Phase 3 dataset quality."""
import csv
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from ml.classify import _domain_correction, _keyword_classify

df = pd.read_csv(ROOT / "data" / "training_data.csv")
print(f"Rows: {len(df):,}  Unique: {df['text'].nunique():,}")

SIGS = {
    "education": ["upsc", "jee", "gate", "cat", "exam", "study", "iit"],
    "startup": ["startup", "unicorn", "mvp", "funding", "saas", "founder"],
    "career": ["lpa", "job", "salary", "ctc", "placement"],
    "finance": ["invest", "stock", "sip", "trading", "crypto", "mutual"],
    "fitness": ["gym", "workout", "weight", "muscle", "diet", "abs", "kg"],
}
zero_sig = cross_sig = 0
for _, row in df.iterrows():
    t = row["text"].lower()
    hits = [d for d, kws in SIGS.items() if any(k in t for k in kws)]
    if not hits:
        zero_sig += 1
    if hits and row["label"] not in hits:
        cross_sig += 1
print(f"Zero-signature: {zero_sig:,} ({100*zero_sig/len(df):.1f}%)")
print(f"Cross-signature: {cross_sig:,} ({100*cross_sig/len(df):.1f}%)")

bench_path = ROOT / "data" / "cross_domain_benchmark.csv"
if bench_path.exists():
    bench = list(csv.DictReader(open(bench_path, encoding="utf-8")))
    ok_kw = ok_hy = 0
    print("\nCross-domain benchmark:")
    for r in bench:
        kw_r = _keyword_classify(r["text"])
        kw = kw_r["domain"]
        hy = _domain_correction(r["text"], kw, kw_r["all_scores"])
        ok_kw += kw == r["label"]
        ok_hy += hy == r["label"]
        mark = "OK" if kw == r["label"] else "X "
        print(f"  [{mark}] exp={r['label']:<10} kw={kw:<10} | {r['text'][:55]}")
    print(f"\nKeyword: {ok_kw}/{len(bench)}  Hybrid: {ok_hy}/{len(bench)}")
