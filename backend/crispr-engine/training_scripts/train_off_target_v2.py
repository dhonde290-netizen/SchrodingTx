"""
train_off_target_v2.py
======================
Improved training with 3 targeted fixes:

Fix 1: Balance synthetic data (45% positives to match benchmark distribution)
Fix 2: Fine-tune on real data using Leave-One-gRNA-Out cross-validation
Fix 3: Optimal threshold selection (Youden's J statistic)
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import torch
import pytorch_lightning as pl
import numpy as np
from torch.utils.data import DataLoader, random_split, ConcatDataset
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    classification_report, confusion_matrix, roc_curve
)

from src.models.off_target_predictor import OffTargetPredictor, NUCLEOTIDE_VOCAB
from src.data.off_target_dataset import OffTargetDataset, generate_synthetic_off_target_data

# ── Config ───────────────────────────────────────────────
SYNTHETIC_N        = 5000
PRETRAIN_EPOCHS    = 40
FINETUNE_EPOCHS    = 15
BATCH_SIZE         = 64
PRETRAIN_LR        = 1e-3
FINETUNE_LR        = 3e-4   # Lower LR for fine-tuning
REAL_CSV           = r"src\data\published_benchmark.csv"
CHECKPOINT         = r"src\models\off_target_predictor_v2.ckpt"


def make_model(lr=PRETRAIN_LR):
    return OffTargetPredictor(
        vocab_size = len(NUCLEOTIDE_VOCAB),
        embed_dim  = 64,
        d_model    = 128,
        n_heads    = 4,
        n_layers   = 4,
        max_len    = 23,
        dropout    = 0.15,
        lr         = lr,
    )


def evaluate(model, loader, threshold=0.5):
    model.eval()
    all_probs, all_labels = [], []
    with torch.no_grad():
        for grna_t, dna_t, mm_t, bulge_t, label_t in loader:
            probs, _ = model(grna_t, dna_t, mm_t, bulge_t)
            all_probs.extend(probs.cpu().numpy())
            all_labels.extend(label_t.cpu().numpy())
    return np.array(all_probs), np.array(all_labels)


def optimal_threshold(probs, labels):
    """Find threshold maximizing Youden's J = sensitivity + specificity - 1."""
    fpr, tpr, thresholds = roc_curve(labels, probs)
    j_scores = tpr - fpr
    return float(thresholds[np.argmax(j_scores)])


# ══════════════════════════════════════════════════════════
# PHASE 1: Pre-train on BALANCED synthetic data
# ══════════════════════════════════════════════════════════
print("\n" + "="*55)
print("  Phase 1: Balanced synthetic pre-training")
print("="*55)

pl.seed_everything(42)

# FIX 1: positive_rate=0.45 matches real benchmark (was 0.10)
grnas, dnas, labels = generate_synthetic_off_target_data(
    n_samples=SYNTHETIC_N, seed=42, positive_rate=0.45
)
print(f"  Positives: {sum(labels)} ({sum(labels)/len(labels)*100:.1f}%)  "
      f"Negatives: {len(labels)-sum(labels)}")

full_ds  = OffTargetDataset(grnas=grnas, dnas=dnas, labels=labels, augment=True)
t_size   = int(0.9 * len(full_ds))
v_size   = len(full_ds) - t_size
t_ds, v_ds = random_split(full_ds, [t_size, v_size])

t_loader = DataLoader(t_ds, batch_size=BATCH_SIZE, shuffle=True,  num_workers=0)
v_loader = DataLoader(v_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

model = make_model(lr=PRETRAIN_LR)
total_p = sum(p.numel() for p in model.parameters() if p.requires_grad)
print(f"  Model params: {total_p:,}")

trainer = pl.Trainer(
    max_epochs=PRETRAIN_EPOCHS, enable_progress_bar=True,
    log_every_n_steps=10, accelerator="auto",
    enable_checkpointing=False, logger=False,
)
trainer.fit(model, t_loader, v_loader)
print("  Pre-training complete.")


# ══════════════════════════════════════════════════════════
# PHASE 2: Fine-tune on real data (Leave-One-gRNA-Out CV)
# ══════════════════════════════════════════════════════════
print("\n" + "="*55)
print("  Phase 2: Fine-tune — Leave-One-gRNA-Out CV")
print("="*55)

real_ds  = OffTargetDataset(csv_path=REAL_CSV)
gRNA_ids = list(dict.fromkeys(real_ds.grnas))  # unique, ordered
print(f"  Real samples: {len(real_ds)}  |  gRNAs: {len(gRNA_ids)}")

logo_results = {}

for held_out in gRNA_ids:
    # Split: train on all other gRNAs, test on held-out gRNA
    train_idx = [i for i, g in enumerate(real_ds.grnas) if g != held_out]
    test_idx  = [i for i, g in enumerate(real_ds.grnas) if g == held_out]

    # Build sub-datasets
    train_grnas  = [real_ds.grnas[i]  for i in train_idx]
    train_dnas   = [real_ds.dnas[i]   for i in train_idx]
    train_labels = [real_ds.labels[i] for i in train_idx]
    test_grnas   = [real_ds.grnas[i]  for i in test_idx]
    test_dnas    = [real_ds.dnas[i]   for i in test_idx]
    test_labels  = [real_ds.labels[i] for i in test_idx]

    if len(set(test_labels)) < 2:
        print(f"  Skipping {held_out[:20]}... (only one class in test)")
        continue

    ft_ds    = OffTargetDataset(grnas=train_grnas, dnas=train_dnas,
                                labels=train_labels, augment=True)
    test_ds  = OffTargetDataset(grnas=test_grnas,  dnas=test_dnas,
                                labels=test_labels)
    ft_loader   = DataLoader(ft_ds,   batch_size=16, shuffle=True,  num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=16, shuffle=False, num_workers=0)

    # Clone model weights for each fold
    fold_model = make_model(lr=FINETUNE_LR)
    fold_model.load_state_dict(model.state_dict())

    fold_trainer = pl.Trainer(
        max_epochs=FINETUNE_EPOCHS, enable_progress_bar=False,
        log_every_n_steps=5, accelerator="auto",
        enable_checkpointing=False, logger=False,
    )
    fold_trainer.fit(fold_model, ft_loader)

    probs, labs = evaluate(fold_model, test_loader)
    auc = roc_auc_score(labs, probs)
    logo_results[held_out] = {"auc": auc, "probs": probs, "labels": labs, "n": len(labs)}
    print(f"  Held-out {held_out[:22]}  n={len(labs):2d}  ROC-AUC={auc:.3f}")

mean_logo_auc = np.mean([v["auc"] for v in logo_results.values()])
print(f"\n  Mean LOGO-CV ROC-AUC: {mean_logo_auc:.4f}")


# ══════════════════════════════════════════════════════════
# PHASE 3: Final model — fine-tune on ALL real data + threshold
# ══════════════════════════════════════════════════════════
print("\n" + "="*55)
print("  Phase 3: Final fine-tune on all real data")
print("="*55)

all_real_loader = DataLoader(real_ds, batch_size=16, shuffle=True,  num_workers=0)
test_loader_all = DataLoader(real_ds, batch_size=32, shuffle=False, num_workers=0)

final_model = make_model(lr=FINETUNE_LR)
final_model.load_state_dict(model.state_dict())

final_trainer = pl.Trainer(
    max_epochs=FINETUNE_EPOCHS, enable_progress_bar=True,
    log_every_n_steps=5, accelerator="auto",
    enable_checkpointing=False, logger=False,
)
final_trainer.fit(final_model, all_real_loader)

# FIX 3: Optimal threshold
all_probs, all_labels = evaluate(final_model, test_loader_all)
thresh = optimal_threshold(all_probs, all_labels)
print(f"\n  Optimal threshold (Youden J): {thresh:.4f}  (was 0.500)")

# ── Final metrics ─────────────────────────────────────────
roc_auc  = roc_auc_score(all_labels, all_probs)
pr_auc   = average_precision_score(all_labels, all_probs)

preds_default = (all_probs >= 0.500).astype(int)
preds_optimal = (all_probs >= thresh).astype(int)

acc_default = (preds_default == all_labels).mean()
acc_optimal = (preds_optimal == all_labels).mean()

print(f"\n  {'Metric':<28} {'Default (0.5)':>14}  {'Optimal thr':>12}")
print(f"  {'-'*28} {'-'*14}  {'-'*12}")
print(f"  {'ROC-AUC':<28} {roc_auc:>14.4f}  {roc_auc:>12.4f}")
print(f"  {'PR-AUC':<28} {pr_auc:>14.4f}  {pr_auc:>12.4f}")
print(f"  {'Accuracy':<28} {acc_default:>14.4f}  {acc_optimal:>12.4f}")

print(f"\n  Classification Report (optimal threshold={thresh:.3f}):")
print(classification_report(all_labels, preds_optimal, target_names=["No Cut", "Cut"]))

cm = confusion_matrix(all_labels, preds_optimal)
print(f"  Confusion Matrix:")
print(f"              Pred No-Cut  Pred Cut")
print(f"  True No-Cut     {cm[0,0]:>6}      {cm[0,1]:>6}")
print(f"  True Cut        {cm[1,0]:>6}      {cm[1,1]:>6}")

print(f"\n  LOGO-CV mean AUC : {mean_logo_auc:.4f}  (generalisation estimate)")
print(f"  Final ROC-AUC    : {roc_auc:.4f}  (on training data — optimistic)")

# Save
final_trainer.save_checkpoint(CHECKPOINT)
print(f"\n  Checkpoint saved: {CHECKPOINT}")
print("\n" + "="*55)
print("  Done.")
print("="*55 + "\n")
