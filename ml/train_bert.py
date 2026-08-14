# ─────────────────────────────────────────────────────────────────────────────
# AI Reality Engine — BERT Domain Classifier Training Script
#
# Uses distilbert-base-uncased (3× faster than BERT, 97% accuracy retained).
# Can run locally on CPU in ~30-40 mins with 2000 samples.
# On GPU: ~5 minutes.
#
# After training, model is saved to ml/models/domain_classifier/
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
import io

# Force UTF-8 output on Windows (avoids cp1252 emoji encoding errors)
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Suppress HuggingFace symlinks warning on Windows (non-critical)
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

# ── Dependency check ──────────────────────────────────────────────────────────
try:
    import torch
    from torch.utils.data import Dataset
    from transformers import (
        AutoTokenizer,
        AutoModelForSequenceClassification,
        TrainingArguments,
        Trainer,
        EarlyStoppingCallback,
    )
except ImportError:
    print("❌ Missing dependencies. Run:")
    print("   pip install transformers datasets scikit-learn torch accelerate -q")
    sys.exit(1)

# ── Configuration ─────────────────────────────────────────────────────────────
MODEL_NAME   = "distilbert-base-uncased"   # 3× faster than bert-base, 97% accuracy
ROOT         = Path(__file__).parent.parent
DATA_PATH    = ROOT / "data" / "training_data.csv"
OUTPUT_DIR   = str(ROOT / "ml" / "models" / "domain_classifier")
NUM_LABELS   = 5
LABELS       = ["education", "startup", "career", "finance", "fitness"]
MAX_LENGTH   = 128
BATCH_SIZE   = 128
NUM_EPOCHS   = 3
LEARNING_RATE = 2e-5
SEED         = 42

torch.manual_seed(SEED)
np.random.seed(SEED)

print(f"\n{'='*60}")
print(f"  AI Reality Engine — Domain Classifier Training")
print(f"  Model: {MODEL_NAME}")
print(f"  Data:  {DATA_PATH}")
print(f"  Output: {OUTPUT_DIR}")
print(f"  Device: {'GPU ✅' if torch.cuda.is_available() else 'CPU (will take ~30-40 min)'}")
print(f"{'='*60}\n")

# ── Load & prepare data ───────────────────────────────────────────────────────
if not DATA_PATH.exists():
    print(f"❌ Training data not found at {DATA_PATH}")
    print("   Run: python data/generate_training_data.py first")
    sys.exit(1)

df = pd.read_csv(DATA_PATH)

# Support both column naming conventions:
# New generated CSV: 'text', 'label'
# Old CSV format:    'goal_text', 'domain'
if 'text' in df.columns and 'label' in df.columns:
    df = df.rename(columns={'text': 'goal_text', 'label': 'domain'})
elif 'goal_text' not in df.columns or 'domain' not in df.columns:
    print(f"ERROR: CSV must have columns 'text'+'label' OR 'goal_text'+'domain'")
    print(f"Found columns: {df.columns.tolist()}")
    sys.exit(1)

print(f"✅ Loaded {len(df)} training examples")
print("\nClass distribution:")
print(df["domain"].value_counts().to_string())

# Validate all labels are known
unknown = set(df["domain"].unique()) - set(LABELS)
if unknown:
    print(f"\n⚠️  Unknown domain labels found: {unknown} — removing them")
    df = df[df["domain"].isin(LABELS)]

# Must match HuggingFace id2label order — do NOT use sklearn LabelEncoder (sorts alphabetically)
LABEL2ID = {label: i for i, label in enumerate(LABELS)}
ID2LABEL = {i: label for i, label in enumerate(LABELS)}
df["label"] = df["domain"].map(LABEL2ID)
if df["label"].isna().any():
    print("ERROR: Some rows have unknown domain labels")
    sys.exit(1)

train_df, test_df = train_test_split(
    df, test_size=0.15, random_state=SEED, stratify=df["label"]
)
print(f"\n✅ Split: Train={len(train_df)} | Test={len(test_df)}")


# ── Dataset class ─────────────────────────────────────────────────────────────
class GoalDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_length):
        self.encodings = tokenizer(
            list(texts),
            truncation=True,
            padding=True,
            max_length=max_length,
            return_tensors="pt",
        )
        self.labels = torch.tensor(list(labels), dtype=torch.long)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        item = {k: v[idx] for k, v in self.encodings.items()}
        item["labels"] = self.labels[idx]
        return item


# ── Load tokenizer + model ────────────────────────────────────────────────────
print(f"\n⏳ Loading {MODEL_NAME} tokenizer + model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=NUM_LABELS,
    id2label={i: l for i, l in enumerate(LABELS)},
    label2id={l: i for i, l in enumerate(LABELS)},
)
print(f"✅ Model loaded ({sum(p.numel() for p in model.parameters()) / 1e6:.1f}M parameters)")

train_dataset = GoalDataset(train_df["goal_text"], train_df["label"], tokenizer, MAX_LENGTH)
test_dataset  = GoalDataset(test_df["goal_text"],  test_df["label"],  tokenizer, MAX_LENGTH)


# ── Metrics ───────────────────────────────────────────────────────────────────
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    acc = accuracy_score(labels, preds)
    return {"accuracy": acc}


# ── Training arguments ────────────────────────────────────────────────────────
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=NUM_EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    per_device_eval_batch_size=BATCH_SIZE,
    learning_rate=LEARNING_RATE,
    weight_decay=0.01,
    warmup_ratio=0.1,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="accuracy",
    greater_is_better=True,
    logging_steps=20,
    seed=SEED,
    fp16=torch.cuda.is_available(),   # FP16 only on GPU
    report_to="none",                 # No wandb/tensorboard
    dataloader_num_workers=0,         # Safer on Windows
)


# ── Train ─────────────────────────────────────────────────────────────────────
print(f"\n🚀 Starting training ({NUM_EPOCHS} epochs)...")
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=test_dataset,
    compute_metrics=compute_metrics,
    callbacks=[EarlyStoppingCallback(early_stopping_patience=3)],
)

trainer.train()


# ── Evaluate ──────────────────────────────────────────────────────────────────
print(f"\n{'='*60}")
eval_results = trainer.evaluate()
final_acc = eval_results.get("eval_accuracy", 0)
print(f"  Final Test Accuracy: {final_acc:.4f} ({final_acc*100:.1f}%)")
print(f"{'='*60}\n")

preds_output = trainer.predict(test_dataset)
pred_ids     = np.argmax(preds_output.predictions, axis=-1)
true_domains = test_df["domain"].tolist()
pred_domains = [ID2LABEL[i] for i in pred_ids]

print("Detailed Classification Report (domain labels):")
print(classification_report(true_domains, pred_domains, labels=LABELS, zero_division=0))


# ── Save model ────────────────────────────────────────────────────────────────
os.makedirs(OUTPUT_DIR, exist_ok=True)
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)

print(f"\n✅ Model saved to: {OUTPUT_DIR}")
print(f"   config.json present: {os.path.exists(os.path.join(OUTPUT_DIR, 'config.json'))}")
print(f"\n🎉 Training complete! The backend will automatically use this model on next startup.")
print(f"   Restart the backend server to load the fine-tuned model.\n")
