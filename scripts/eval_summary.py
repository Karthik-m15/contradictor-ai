"""Print before/after summary metrics."""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from ml import classify as c

df = pd.read_csv(ROOT / "data" / "training_data.csv")
if "text" in df.columns:
    df = df.rename(columns={"text": "goal_text", "label": "domain"})
_, test_df = train_test_split(df, test_size=0.15, random_state=42, stratify=df["domain"])

c._loaded = False
c._try_load_finetuned()

truths = test_df["domain"].tolist()
bert_preds, hyb_preds, kw_preds = [], [], []
for text in test_df["goal_text"]:
    if c._use_finetuned:
        r = c._classify_finetuned(text)
        bert_preds.append(r["domain"])
        hyb_preds.append(c._domain_correction(text, r["domain"], r["all_scores"]))
    kw_preds.append(c._keyword_classify(text)["domain"])

print("=== AFTER (quick-trained model on 8k subset, full test set eval) ===")
if c._use_finetuned:
    print(f"BERT raw:     {accuracy_score(truths, bert_preds):.4f}")
    print(f"BERT+rules:   {accuracy_score(truths, hyb_preds):.4f}")
print(f"Keyword only: {accuracy_score(truths, kw_preds):.4f}")
if c._use_finetuned:
    print("\nBERT raw report:")
    print(classification_report(truths, bert_preds, zero_division=0))
