"""
train_off_target.py
===================
Trains the OffTargetPredictor on synthetic data,
then evaluates on the real published benchmark.

Train: Synthetic data (biologically-grounded, 4000 samples)
Test:  published_benchmark.csv  (81 real GUIDE-seq verified pairs)
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import torch
import pytorch_lightning as pl
from torch.utils.data import DataLoader, random_split
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    classification_report, confusion_matrix
)
import numpy as np

from src.models.off_target_predictor import OffTargetPredictor, predict_batch, NUCLEOTIDE_VOCAB
from src.data.off_target_dataset import OffTargetDataset, generate_synthetic_off_target_data

# ── Config ───────────────────────────────────────────────
SYNTHETIC_N   = 4000
SYNTH_SEED    = 42
MAX_EPOCHS    = 30
BATCH_SIZE    = 64
LR            = 1e-3
REAL_CSV      = r"src\data\published_benchmark.csv"
CHECKPOINT    = r"src\models\off_target_predictor.ckpt"

# ── 1. Build synthetic training data ─────────────────────
print("\n" + "="*55)
print("  Phase 1: Generating synthetic training data")
print("="*55)
pl.seed_everything(SYNTH_SEED)

grnas, dnas, labels = generate_synthetic_off_target_data(
    n_samples=SYNTHETIC_N, seed=SYNTH_SEED
)
train_ds = OffTargetDataset(grnas=grnas, dnas=dnas, labels=labels, augment=True)

# 90% train / 10% synth-val (early stopping signal)
train_size = int(0.9 * len(train_ds))
val_size   = len(train_ds) - train_size
train_split, val_split = random_split(train_ds, [train_size, val_size])

train_loader = DataLoader(train_split, batch_size=BATCH_SIZE, shuffle=True,  num_workers=0)
val_loader   = DataLoader(val_split,   batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

print(f"  Train samples : {train_size}")
print(f"  Val samples   : {val_size} (synthetic, for early-stop only)")

# ── 2. Build real test data ───────────────────────────────
print("\n" + "="*55)
print("  Phase 2: Loading real benchmark test data")
print("="*55)
real_ds     = OffTargetDataset(csv_path=REAL_CSV)
test_loader = DataLoader(real_ds, batch_size=32, shuffle=False, num_workers=0)
print(f"  Test samples  : {len(real_ds)} (real GUIDE-seq verified)")

# ── 3. Initialize model ───────────────────────────────────
model = OffTargetPredictor(
    vocab_size = len(NUCLEOTIDE_VOCAB),
    embed_dim  = 64,
    d_model    = 128,
    n_heads    = 4,
    n_layers   = 4,
    max_len    = 23,
    dropout    = 0.15,
    lr         = LR,
)
total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
print(f"\n  Model parameters: {total_params:,}")

# ── 4. Train ──────────────────────────────────────────────
print("\n" + "="*55)
print(f"  Phase 3: Training ({MAX_EPOCHS} epochs on synthetic data)")
print("="*55)

trainer = pl.Trainer(
    max_epochs         = MAX_EPOCHS,
    enable_progress_bar= True,
    log_every_n_steps  = 10,
    accelerator        = "auto",
    enable_checkpointing = False,
    logger             = False,
)
trainer.fit(model, train_loader, val_loader)

# Save checkpoint
os.makedirs(os.path.dirname(CHECKPOINT), exist_ok=True)
trainer.save_checkpoint(CHECKPOINT)
print(f"\n  Checkpoint saved: {CHECKPOINT}")

# ── 5. Evaluate on real data ──────────────────────────────
print("\n" + "="*55)
print("  Phase 4: Evaluation on real published benchmark")
print("="*55)

model.eval()
all_probs  = []
all_labels = []

with torch.no_grad():
    for grna_t, dna_t, mm_t, bulge_t, label_t in test_loader:
        probs, _ = model(grna_t, dna_t, mm_t, bulge_t)
        all_probs.extend(probs.cpu().numpy().tolist())
        all_labels.extend(label_t.cpu().numpy().tolist())

all_probs  = np.array(all_probs)
all_labels = np.array(all_labels)

# Metrics
roc_auc = roc_auc_score(all_labels, all_probs)
pr_auc  = average_precision_score(all_labels, all_probs)
preds   = (all_probs >= 0.5).astype(int)

print(f"\n  ROC-AUC  : {roc_auc:.4f}  (random baseline = 0.50)")
print(f"  PR-AUC   : {pr_auc:.4f}  (random baseline = {all_labels.mean():.2f})")
print(f"\n  Classification Report (threshold=0.5):")
print(classification_report(all_labels, preds, target_names=["No Cut", "Cut"]))

cm = confusion_matrix(all_labels, preds)
print(f"  Confusion Matrix:")
print(f"              Pred No-Cut  Pred Cut")
print(f"  True No-Cut     {cm[0,0]:>6}      {cm[0,1]:>6}")
print(f"  True Cut        {cm[1,0]:>6}      {cm[1,1]:>6}")

# Per-gRNA breakdown
print(f"\n  Per-gRNA scores:")
grna_set = list(dict.fromkeys(real_ds.grnas))
for grna in grna_set:
    indices = [i for i, g in enumerate(real_ds.grnas) if g == grna]
    g_probs  = all_probs[indices]
    g_labels = all_labels[indices]
    if len(set(g_labels)) < 2:
        continue
    g_auc = roc_auc_score(g_labels, g_probs)
    print(f"    {grna}  n={len(indices):2d}  ROC-AUC={g_auc:.3f}")

print("\n" + "="*55)
print("  Training complete.")
print("="*55 + "\n")
