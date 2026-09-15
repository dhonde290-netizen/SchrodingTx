"""
train_off_target_v3.py — High-Accuracy Training Pipeline
=========================================================

Strategy:
  Phase 1: Pre-train on 6000 balanced synthetic samples (60 epochs)
           — Learns fundamental biological rules from a large dataset
  Phase 2: Fine-tune on all 81 real GUIDE-seq samples (25 epochs)
           — Adapts to real experimental biology
  Phase 3: Leave-One-gRNA-Out cross-validation
           — Honest generalization estimate
  Phase 4: Ensemble of 3 models (different seeds)
           — More reliable probability estimates
  Phase 5: Comprehensive evaluation & reporting
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import torch
import pytorch_lightning as pl
import numpy as np
from torch.utils.data import DataLoader, random_split
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    classification_report, confusion_matrix, roc_curve
)

from src.models.off_target_predictor_v3 import OffTargetPredictorV3, encode_grna_dna_pair
from src.data.off_target_dataset import OffTargetDataset, generate_synthetic_off_target_data

# ── Config ────────────────────────────────────────────────────────
REAL_CSV         = r"src\data\published_benchmark.csv"
CHECKPOINT_V3    = r"src\models\off_target_predictor_v3.ckpt"
ENSEMBLE_DIR     = r"src\models\v3_ensemble"

SYNTHETIC_N      = 6000
POSITIVE_RATE    = 0.45     # Match real benchmark distribution
PRETRAIN_EPOCHS  = 60
FINETUNE_EPOCHS  = 25
BATCH_SIZE       = 64
PRETRAIN_LR      = 8e-4
FINETUNE_LR      = 2e-4
ENSEMBLE_SEEDS   = [42, 123, 777]
os.makedirs(ENSEMBLE_DIR, exist_ok=True)


def make_model(lr: float = PRETRAIN_LR) -> OffTargetPredictorV3:
    return OffTargetPredictorV3(
        cnn_channels    = 32,
        bilstm_hidden   = 64,
        d_model         = 128,
        n_transformer   = 2,
        n_heads         = 4,
        dropout         = 0.2,
        focal_alpha     = 0.75,
        focal_gamma     = 2.0,
        label_smoothing = 0.05,
        lr              = lr,
    )


def optimal_threshold(probs, labels):
    fpr, tpr, thresholds = roc_curve(labels, probs)
    j_scores = tpr - fpr
    best_idx = int(np.argmax(j_scores))
    return float(thresholds[best_idx])


def evaluate_model(model, loader, desc=""):
    model.eval()
    all_probs, all_labels = [], []
    with torch.no_grad():
        for grna_t, dna_t, mm_t, bulge_t, label_t in loader:
            probs, _ = model(grna_t, dna_t, mm_t, bulge_t)
            all_probs.extend(probs.cpu().numpy())
            all_labels.extend(label_t.cpu().numpy())
    return np.array(all_probs), np.array(all_labels)


def print_metrics(probs, labels, threshold=None, title="Evaluation Results"):
    roc_auc = roc_auc_score(labels, probs)
    pr_auc  = average_precision_score(labels, probs)
    thresh  = threshold if threshold is not None else optimal_threshold(probs, labels)
    preds   = (probs >= thresh).astype(int)
    acc     = (preds == labels).mean()
    cm      = confusion_matrix(labels, preds)

    print(f"\n  {title}")
    print(f"  {'─'*50}")
    print(f"  ROC-AUC    : {roc_auc:.4f}   PR-AUC: {pr_auc:.4f}")
    print(f"  Accuracy   : {acc:.4f}  (threshold={thresh:.3f})")
    print(f"\n  Classification Report:")
    print(classification_report(labels, preds, target_names=["No Cut", "Cut"]))
    print(f"  Confusion Matrix:")
    print(f"              Pred No-Cut   Pred Cut")
    print(f"  True No-Cut     {cm[0,0]:>6}       {cm[0,1]:>6}")
    print(f"  True Cut        {cm[1,0]:>6}       {cm[1,1]:>6}")
    return roc_auc, thresh


def pretrain(model, seed):
    """Pre-train on balanced synthetic data."""
    grnas, dnas, labels = generate_synthetic_off_target_data(
        n_samples=SYNTHETIC_N, seed=seed, positive_rate=POSITIVE_RATE
    )
    full_ds   = OffTargetDataset(grnas=grnas, dnas=dnas, labels=labels, augment=True)
    t_size    = int(0.9 * len(full_ds))
    t_ds, v_ds = random_split(full_ds, [t_size, len(full_ds) - t_size])

    trainer = pl.Trainer(
        max_epochs         = PRETRAIN_EPOCHS,
        enable_progress_bar= True,
        log_every_n_steps  = 15,
        accelerator        = "auto",
        enable_checkpointing = False,
        logger             = False,
        gradient_clip_val  = 1.0,
    )
    trainer.fit(
        model,
        DataLoader(t_ds, batch_size=BATCH_SIZE, shuffle=True,  num_workers=0),
        DataLoader(v_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0),
    )
    return model


def finetune(model, real_ds, n_epochs, lr):
    """Fine-tune on real data."""
    model.lr = lr
    # Reinitialize optimizer with new lr
    for pg in model.optimizers().param_groups if hasattr(model, 'optimizers') and callable(model.optimizers) else []:
        pg['lr'] = lr

    ft_model = OffTargetPredictorV3(**{k: v for k, v in model.hparams.items() if k != 'lr'}, lr=lr)
    ft_model.load_state_dict(model.state_dict(), strict=False)

    loader = DataLoader(real_ds, batch_size=16, shuffle=True, num_workers=0)
    trainer = pl.Trainer(
        max_epochs         = n_epochs,
        enable_progress_bar= True,
        log_every_n_steps  = 5,
        accelerator        = "auto",
        enable_checkpointing = False,
        logger             = False,
        gradient_clip_val  = 0.5,
    )
    trainer.fit(ft_model, loader)
    return ft_model


# ══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  OffTargetPredictor v3 — High-Accuracy Training Pipeline")
print("="*60)

# ── Model stats ──────────────────────────────────────────────────
_tmp = make_model()
total_params = sum(p.numel() for p in _tmp.parameters() if p.requires_grad)
print(f"\n  Architecture: CNN(3,5,7) + BiLSTM(2L,64h) + Transformer(2L,4H)")
print(f"  Feature channels: {_tmp.N_POS_FEATURES} per-position + {_tmp.N_GLOBAL_SCALARS} global scalars")
print(f"  Trainable parameters: {total_params:,}")
del _tmp

# ── Load real data ────────────────────────────────────────────────
real_ds     = OffTargetDataset(csv_path=REAL_CSV)
test_loader = DataLoader(real_ds, batch_size=32, shuffle=False, num_workers=0)
gRNA_ids    = list(dict.fromkeys(real_ds.grnas))
print(f"\n  Real benchmark: {len(real_ds)} samples | {len(gRNA_ids)} gRNAs")

# ══════════════════════════════════════════════════════════════════
# PHASE 1 & 2: Ensemble of 3 (pre-train + fine-tune per seed)
# ══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  Phase 1+2: Ensemble Pre-training + Fine-tuning")
print("="*60)

ensemble_models = []
ensemble_probs_list = []

for i, seed in enumerate(ENSEMBLE_SEEDS):
    print(f"\n  --- Ensemble Member {i+1}/{len(ENSEMBLE_SEEDS)} (seed={seed}) ---")
    pl.seed_everything(seed)

    # Pre-train
    print(f"  Pre-training {PRETRAIN_EPOCHS} epochs on {SYNTHETIC_N} synthetic samples...")
    m = make_model(lr=PRETRAIN_LR)
    m = pretrain(m, seed=seed)

    # Fine-tune on all real data
    print(f"  Fine-tuning {FINETUNE_EPOCHS} epochs on {len(real_ds)} real samples...")
    m = finetune(m, real_ds, FINETUNE_EPOCHS, FINETUNE_LR)

    # Save individual checkpoint
    ckpt_path = os.path.join(ENSEMBLE_DIR, f"member_{i+1}_seed{seed}.ckpt")
    torch.save(m.state_dict(), ckpt_path)

    # Evaluate member
    probs, labels = evaluate_model(m, test_loader)
    auc = roc_auc_score(labels, probs)
    print(f"  Member {i+1} ROC-AUC: {auc:.4f}")
    ensemble_models.append(m)
    ensemble_probs_list.append(probs)

# ══════════════════════════════════════════════════════════════════
# PHASE 3: Leave-One-gRNA-Out Cross-Validation (honest estimate)
# ══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  Phase 3: Leave-One-gRNA-Out Cross-Validation")
print("="*60)

pl.seed_everything(42)
logo_aucs = {}

for held_out in gRNA_ids:
    train_idx = [i for i, g in enumerate(real_ds.grnas) if g != held_out]
    test_idx  = [i for i, g in enumerate(real_ds.grnas) if g == held_out]

    if len(set(real_ds.labels[i] for i in test_idx)) < 2:
        continue

    train_grnas  = [real_ds.grnas[i]  for i in train_idx]
    train_dnas   = [real_ds.dnas[i]   for i in train_idx]
    train_labels = [real_ds.labels[i] for i in train_idx]
    test_grnas   = [real_ds.grnas[i]  for i in test_idx]
    test_dnas    = [real_ds.dnas[i]   for i in test_idx]
    test_labels  = [real_ds.labels[i] for i in test_idx]

    fold_train_ds = OffTargetDataset(grnas=train_grnas, dnas=train_dnas, labels=train_labels)
    fold_test_ds  = OffTargetDataset(grnas=test_grnas,  dnas=test_dnas,  labels=test_labels)
    fold_test_loader = DataLoader(fold_test_ds, batch_size=16, shuffle=False, num_workers=0)

    # Pretrain fresh, finetune on fold training set
    fold_m = make_model(lr=PRETRAIN_LR)
    fold_m = pretrain(fold_m, seed=42)
    fold_m = finetune(fold_m, fold_train_ds, FINETUNE_EPOCHS, FINETUNE_LR)

    fold_probs, fold_labels = evaluate_model(fold_m, fold_test_loader)
    auc = roc_auc_score(fold_labels, fold_probs)
    logo_aucs[held_out] = auc
    gene_name = held_out[:22]
    print(f"  Held-out {gene_name:<22}  n={len(test_idx):2d}  AUC={auc:.3f}")
    del fold_m

mean_logo = np.mean(list(logo_aucs.values()))
print(f"\n  Mean LOGO-CV ROC-AUC: {mean_logo:.4f}  (<<< honest generalization estimate)")

# ══════════════════════════════════════════════════════════════════
# PHASE 4: Ensemble Evaluation
# ══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  Phase 4: Ensemble Evaluation (3-model average)")
print("="*60)

ensemble_probs = np.mean(ensemble_probs_list, axis=0)  # Average across 3 models
_, all_labels  = evaluate_model(ensemble_models[0], test_loader)

print("\n  Individual model AUCs:")
for i, probs in enumerate(ensemble_probs_list):
    auc = roc_auc_score(all_labels, probs)
    print(f"    Member {i+1}: {auc:.4f}")

ensemble_auc, best_thresh = print_metrics(
    ensemble_probs, all_labels,
    title="Ensemble (3-model average) — on fine-tuned training set"
)

# ── Per-gRNA breakdown ────────────────────────────────────────────
print(f"\n  Per-gRNA ROC-AUC breakdown:")
for grna in gRNA_ids:
    idx = [i for i, g in enumerate(real_ds.grnas) if g == grna]
    g_probs  = ensemble_probs[idx]
    g_labels = np.array([all_labels[i] for i in idx])
    if len(set(g_labels)) < 2:
        continue
    g_auc = roc_auc_score(g_labels, g_probs)
    print(f"    {grna}  n={len(idx):2d}  AUC={g_auc:.3f}")

# ══════════════════════════════════════════════════════════════════
# PHASE 5: Save best model + summary
# ══════════════════════════════════════════════════════════════════
# Save the best individual model as the primary checkpoint
best_member_idx = int(np.argmax([roc_auc_score(all_labels, p) for p in ensemble_probs_list]))
best_model = ensemble_models[best_member_idx]

trainer_save = pl.Trainer(enable_checkpointing=False, logger=False, accelerator="auto")
trainer_save.strategy.connect(best_model)
torch.save(best_model.state_dict(), CHECKPOINT_V3.replace(".ckpt", "_weights.pt"))

import pickle
with open(os.path.join(ENSEMBLE_DIR, "ensemble_config.pkl"), "wb") as f:
    pickle.dump({
        "seeds": ENSEMBLE_SEEDS,
        "optimal_threshold": best_thresh,
        "mean_logo_auc": mean_logo,
        "ensemble_auc": ensemble_auc,
    }, f)

print("\n" + "="*60)
print("  SUMMARY")
print("="*60)
print(f"  Architecture        : CNN(3,5,7) + BiLSTM + Transformer")
print(f"  Parameters          : {total_params:,}")
print(f"  Pre-train data      : {SYNTHETIC_N} synthetic samples (seed-based, {int(POSITIVE_RATE*100)}% pos)")
print(f"  Fine-tune data      : {len(real_ds)} real GUIDE-seq samples")
print(f"  Ensemble members    : {len(ENSEMBLE_SEEDS)}")
print(f"  Optimal threshold   : {best_thresh:.3f}")
print()
print(f"  LOGO-CV AUC (honest): {mean_logo:.4f}")
print(f"  Ensemble AUC (train): {ensemble_auc:.4f}")
print()
print(f"  Checkpoints: {ENSEMBLE_DIR}/")
print("="*60 + "\n")
