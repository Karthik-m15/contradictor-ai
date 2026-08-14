"""Quick 1-epoch BERT train on subset to validate label fix."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

LABELS = ["education", "startup", "career", "finance", "fitness"]
LABEL2ID = {l: i for i, l in enumerate(LABELS)}
ID2LABEL = {i: l for i, l in enumerate(LABELS)}
MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = str(ROOT / "ml" / "models" / "domain_classifier")
SEED = 42

df = pd.read_csv(ROOT / "data" / "training_data.csv")
if "text" in df.columns:
    df = df.rename(columns={"text": "goal_text", "label": "domain"})
df = df.sample(n=min(8000, len(df)), random_state=SEED)
df["label"] = df["domain"].map(LABEL2ID)

train_df, test_df = train_test_split(df, test_size=0.15, random_state=SEED, stratify=df["label"])
print(f"Quick train: {len(train_df)} train, {len(test_df)} test")


class GoalDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_length=128):
        self.encodings = tokenizer(list(texts), truncation=True, padding=True, max_length=max_length, return_tensors="pt")
        self.labels = torch.tensor(list(labels), dtype=torch.long)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        item = {k: v[idx] for k, v in self.encodings.items()}
        item["labels"] = self.labels[idx]
        return item


tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME, num_labels=5,
    id2label=ID2LABEL, label2id=LABEL2ID,
)
train_ds = GoalDataset(train_df["goal_text"], train_df["label"], tokenizer)
test_ds = GoalDataset(test_df["goal_text"], test_df["label"], tokenizer)

args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=1,
    per_device_train_batch_size=128,
    per_device_eval_batch_size=128,
    learning_rate=2e-5,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="eval_accuracy",
    logging_steps=20,
    report_to="none",
    seed=SEED,
    fp16=torch.cuda.is_available(),
)

trainer = Trainer(
    model=model,
    args=args,
    train_dataset=train_ds,
    eval_dataset=test_ds,
    compute_metrics=lambda p: {"accuracy": accuracy_score(p.label_ids, np.argmax(p.predictions, axis=-1))},
)

trainer.train()
pred_ids = np.argmax(trainer.predict(test_ds).predictions, axis=-1)
true = test_df["domain"].tolist()
pred = [ID2LABEL[i] for i in pred_ids]
acc = accuracy_score(true, pred)
print(f"\nQuick validation accuracy: {acc:.4f} ({acc*100:.2f}%)")
print(classification_report(true, pred, labels=LABELS, zero_division=0))

os.makedirs(OUTPUT_DIR, exist_ok=True)
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"Model saved to {OUTPUT_DIR}")

# Cross-domain benchmark
import csv
from ml.classify import classify_goal
import ml.classify as c
c._loaded = False
c._use_finetuned = False
c._tokenizer = c._model = None

bench = list(csv.DictReader(open(ROOT / "data" / "cross_domain_benchmark.csv", encoding="utf-8")))
ok = 0
print("\nCross-domain benchmark (retrained BERT):")
for r in bench:
    p = classify_goal(r["text"])["domain"]
    ok += p == r["label"]
    mark = "OK" if p == r["label"] else "X"
    print(f"  [{mark}] exp={r['label']:<10} pred={p:<10} | {r['text'][:50]}")
print(f"Benchmark: {ok}/{len(bench)}")
