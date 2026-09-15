"""
train.py - CRISPRActivityModel Training Script
------------------------------------------------
Uses synthetic training data to produce a real .ckpt weights file
that gateway.py can load for inference.

Usage (from gene_editing_backend/ directory):
    .venv/Scripts/python src/train.py

Output:
    checkpoints/best_model.ckpt
"""

import random
import sys
import os
import numpy as np
import torch
from torch.utils.data import DataLoader, random_split
import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping

# Make sure the project root is on the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.data.dna_dataset import DNADataset
from src.models.crispr_activity_model import CRISPRActivityModel


# ──────────────────────────────────────────────
# 1. Generate Synthetic Training Data
# ──────────────────────────────────────────────

def generate_synthetic_data(n_samples: int = 2000):
    """
    Generates synthetic 23bp CRISPR guide+PAM sequences with plausible
    activity scores. Mimics the structure of the Doench 2016 dataset.

    Biological rules baked in (so the model learns real patterns):
      - Sequences ending with NGG PAM have higher activity (canonical)
      - High GC content (>70%) is penalised — too sticky, poor unwinding
      - Poly-T stretches (TTTT) reduce activity (Pol3 termination signal)
    """
    bases = ['A', 'C', 'G', 'T']
    sequences = []
    scores = []

    for _ in range(n_samples):
        # 20bp guide sequence
        guide = ''.join(random.choices(bases, k=20))

        # 3bp PAM — 70% NGG (canonical), 15% NAG (reduced), 15% random
        pam_type = random.random()
        if pam_type < 0.70:
            pam = random.choice(bases) + 'GG'   # canonical NGG
        elif pam_type < 0.85:
            pam = random.choice(bases) + 'AG'   # NAG (reduced activity)
        else:
            pam = ''.join(random.choices(bases, k=3))  # non-canonical

        seq = guide + pam
        sequences.append(seq)

        # Start with a random base score
        score = random.uniform(0.1, 0.9)

        # Rule 1: Reward canonical NGG PAM
        if pam[1:] == 'GG':
            score = min(score + 0.15, 1.0)

        # Rule 2: Penalise very high GC content (>70%)
        gc_content = (seq.count('G') + seq.count('C')) / len(seq)
        if gc_content > 0.70:
            score = max(score - 0.20, 0.0)

        # Rule 3: Penalise poly-T runs (Pol3 termination signal)
        if 'TTTT' in seq:
            score = max(score - 0.25, 0.0)

        scores.append(round(score, 4))

    return sequences, scores


# ──────────────────────────────────────────────
# 2. Main Training Loop
# ──────────────────────────────────────────────

def train():
    print("=" * 55)
    print("  CRISPRActivityModel - Synthetic Training Run")
    print("=" * 55)

    # Reproducibility
    pl.seed_everything(42)

    # --- Generate data ---
    print("\n[1/4] Generating 2,000 synthetic guide RNA sequences...")
    sequences, scores = generate_synthetic_data(n_samples=2000)
    print(f"      Sample sequence : {sequences[0]}  score: {scores[0]}")
    print(f"      Score range     : {min(scores):.3f} to {max(scores):.3f}")

    # --- Build Dataset ---
    full_dataset = DNADataset(
        sequences=sequences,
        scores=scores,
        max_len=23,
        augment=True
    )

    # 80/20 train/val split
    train_size = int(0.8 * len(full_dataset))
    val_size   = len(full_dataset) - train_size
    train_ds, val_ds = random_split(full_dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=64, shuffle=False, num_workers=0)

    print(f"\n[2/4] Dataset split: {train_size} train / {val_size} val")

    # --- Model ---
    model = CRISPRActivityModel(
        vocab_size=5,
        embed_dim=64,
        num_heads=4,
        cnn_filters=128,
        max_len=23,
        lr=1e-3
    )
    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"\n[3/4] Model ready. Trainable parameters: {total_params:,}")

    # --- Callbacks ---
    os.makedirs("checkpoints", exist_ok=True)

    checkpoint_cb = ModelCheckpoint(
        dirpath="checkpoints",
        filename="best_model",
        monitor="val_loss",
        mode="min",
        save_top_k=1,
        verbose=True
    )
    early_stop_cb = EarlyStopping(
        monitor="val_loss",
        patience=5,
        mode="min",
        verbose=True
    )

    # --- Trainer ---
    print("\n[4/4] Starting training (max 10 epochs)...\n")
    trainer = pl.Trainer(
        max_epochs=10,
        callbacks=[checkpoint_cb, early_stop_cb],
        enable_progress_bar=True,
        log_every_n_steps=5,
        accelerator="auto",   # GPU if available, else CPU
    )

    trainer.fit(model, train_loader, val_loader)

    best_path = checkpoint_cb.best_model_path
    print("\n" + "=" * 55)
    print(f"  Training complete!")
    print(f"  Best checkpoint : {best_path}")
    print(f"  Best val_loss   : {checkpoint_cb.best_model_score:.6f}")
    print("=" * 55)

    # --- Sanity-check inference ---
    print("\n[Sanity Check] Running inference on 3 test sequences...")
    best_model = CRISPRActivityModel.load_from_checkpoint(best_path)
    best_model.eval()

    test_seqs = [
        "ATCGATCGATCGATCGATCGNGG",   # canonical PAM -> higher score expected
        "TTTTAAAATTTTAAAATTTTNGG",   # poly-T -> lower score expected
        "GCGCGCGCGCGCGCGCGCGCNGG",  # high GC -> lower score expected
    ]

    helper = DNADataset(sequences=test_seqs, max_len=23)
    encoded = [helper._encode_sequence(s) for s in test_seqs]
    batch   = torch.tensor(encoded, dtype=torch.long)

    with torch.no_grad():
        preds = best_model(batch)

    print(f"\n  {'Sequence':<26} {'Predicted Score':>16}")
    print(f"  {'-'*26} {'-'*16}")
    for seq, score in zip(test_seqs, preds.tolist()):
        flag = "<-- canonical NGG" if "NGG" in seq[-3:] and "TTTT" not in seq else ""
        print(f"  {seq:<26} {score:>15.4f}  {flag}")

    print(f"\nNext step: run test_gateway.py to test the HTTP endpoint.\n")


if __name__ == "__main__":
    train()
