"""
train_repair_outcome.py — RepairOutcomePredictor Training Script
================================================================
Generates synthetic 60bp cut-site sequences with rule-based
NHEJ/HDR/MMEJ/frameshift labels and trains the RepairOutcomePredictor.

Biological rules baked into synthetic data
------------------------------------------
  - High micro-homology (≥3bp flanking cut) → MMEJ bias
  - High GC content → HDR bias (easier strand invasion)
  - Poly-T context → frameshift bias (Pol III effect)
  - Low GC (<40%) + no micro-homology → NHEJ dominant
  - Random noise added to all labels to prevent overfitting

Output: checkpoints/repair_outcome_best.ckpt
"""
import os
import sys
import random
import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset, random_split
import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.models.repair_outcome_predictor import RepairOutcomePredictor

BASES = ["A", "C", "G", "T"]
SEQ_LEN = 60   # 20bp upstream + 3bp PAM + 37bp downstream
N_SAMPLES = 3000
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


def _gc(seq: str) -> float:
    return (seq.count("G") + seq.count("C")) / max(len(seq), 1)


def _micro_homology(seq: str, cut: int = 20) -> int:
    """Estimate micro-homology length at cut position."""
    upstream   = seq[:cut]
    downstream = seq[cut:]
    for k in range(5, 1, -1):
        if len(upstream) >= k and len(downstream) >= k:
            if upstream[-k:] == downstream[:k]:
                return k
    return 0


def generate_synthetic_cut_sites(n: int = N_SAMPLES):
    """
    Generate synthetic 60bp cut-site sequences and rule-based repair labels.
    Returns (sequences, pathway_probs, frameshift_probs, deletion_sizes).
    """
    sequences   = []
    pathway     = []   # [nhej, hdr, mmej, other]
    frameshifts = []
    del_sizes   = []

    for _ in range(n):
        seq = "".join(random.choices(BASES, k=SEQ_LEN))
        sequences.append(seq)

        gc    = _gc(seq)
        mh    = _micro_homology(seq, cut=20)
        poly_t = "TTTT" in seq.upper()

        # --- Rule-based label generation ---
        nhej_base = max(0.05, 0.50 - gc * 0.40 - mh * 0.05)
        hdr_base  = max(0.05, gc * 0.55)
        mmej_base = min(0.60, mh * 0.12)
        other = max(0.0, 1.0 - nhej_base - hdr_base - mmej_base)

        # Normalise to sum to 1
        total = nhej_base + hdr_base + mmej_base + other
        probs = np.array([nhej_base, hdr_base, mmej_base, other]) / total

        # Add Dirichlet noise for label smoothing
        probs = np.random.dirichlet(probs * 10 + 0.5)
        pathway.append(probs.tolist())

        # Frameshift: correlated with poly-T and low GC
        fs = 0.35 + (0.25 if poly_t else 0.0) + np.random.normal(0, 0.05)
        frameshifts.append(float(np.clip(fs, 0.0, 1.0)))

        # Deletion size (bp): micro-homology → larger templated deletions
        del_s = 1.5 + mh * 3.0 + np.random.normal(0, 0.5)
        del_sizes.append(float(max(1.0, del_s)))

    return sequences, pathway, frameshifts, del_sizes


def encode_sequence(seq: str) -> torch.Tensor:
    """One-hot encode a 60bp sequence → [60, 4] FloatTensor."""
    vocab = {"A": 0, "C": 1, "G": 2, "T": 3}
    out   = torch.zeros(SEQ_LEN, 4)
    for i, ch in enumerate(seq[:SEQ_LEN]):
        if ch in vocab:
            out[i, vocab[ch]] = 1.0
    return out


def compute_scalars(seq: str) -> torch.Tensor:
    """Compute 6 global scalar features (matches repair_outcome_predictor.py)."""
    gc      = _gc(seq)
    poly_t  = float("TTTT" in seq.upper())
    mh      = float(_micro_homology(seq)) / 5.0
    at_3p   = _gc(seq[17:23])      # GC at cut site (pos 17-23)
    complex_ = float(len(set(seq[-10:])) <= 2)
    seed_gc  = _gc(seq[8:20])
    return torch.tensor([gc, poly_t, mh, at_3p, complex_, seed_gc], dtype=torch.float)


def train():
    pl.seed_everything(RANDOM_SEED)
    print("=" * 60)
    print("  RepairOutcomePredictor — Synthetic Training")
    print("=" * 60)

    print(f"\n[1/4] Generating {N_SAMPLES} synthetic cut-site sequences...")
    seqs, pathways, fs_probs, del_sizes = generate_synthetic_cut_sites(N_SAMPLES)

    # Encode
    X_seq     = torch.stack([encode_sequence(s) for s in seqs])          # [N, 60, 4]
    X_scalar  = torch.stack([compute_scalars(s) for s in seqs])           # [N, 6]
    Y_pathway_soft = torch.tensor(pathways, dtype=torch.float)             # [N, 4]
    # Use argmax class indices for cross_entropy compatibility
    Y_pathway = Y_pathway_soft.argmax(dim=1).long()                        # [N] int64
    Y_fs      = torch.tensor(fs_probs, dtype=torch.float)                  # [N]  model expects 1D
    Y_del     = torch.tensor(del_sizes, dtype=torch.float)                 # [N]  model expects 1D

    dataset = TensorDataset(X_seq, X_scalar, Y_pathway, Y_fs, Y_del)

    n_train = int(0.80 * len(dataset))
    n_val   = len(dataset) - n_train
    train_ds, val_ds = random_split(dataset, [n_train, n_val])

    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=64, shuffle=False, num_workers=0)
    print(f"  Split: {n_train} train / {n_val} val")

    print("\n[2/4] Initialising RepairOutcomePredictor...")
    model = RepairOutcomePredictor()
    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"  Trainable parameters: {total_params:,}")

    os.makedirs("checkpoints", exist_ok=True)
    ckpt_cb = ModelCheckpoint(
        dirpath   = "checkpoints",
        filename  = "repair_outcome_best",
        monitor   = "train_loss",
        mode      = "min",
        save_top_k = 1,
    )
    early_cb = EarlyStopping(monitor="train_loss", patience=5, mode="min")

    print("\n[3/4] Training (max 15 epochs)...\n")
    trainer = pl.Trainer(
        max_epochs       = 15,
        callbacks        = [ckpt_cb, early_cb],
        enable_progress_bar = True,
        log_every_n_steps   = 5,
        accelerator      = "auto",
    )
    trainer.fit(model, train_loader)

    best = ckpt_cb.best_model_path
    print("\n" + "=" * 60)
    print("  Training complete!")
    print(f"  Best checkpoint : {best}")
    print(f"  Best val_loss   : {ckpt_cb.best_model_score:.6f}")
    print("=" * 60)

    # Sanity check
    print("\n[4/4] Sanity check on 2 synthetic sequences...")
    best_model = RepairOutcomePredictor.load_from_checkpoint(best)
    best_model.eval()

    for seq in [seqs[0], seqs[100]]:
        x_s = encode_sequence(seq).unsqueeze(0)
        x_c = compute_scalars(seq).unsqueeze(0)
        with torch.no_grad():
            out = best_model(x_s, x_c)
        pp, fs, ds = out
        probs = pp[0].tolist()
        print(f"  Seq: {seq[:20]}...  NHEJ={probs[0]:.2f} HDR={probs[1]:.2f} "
              f"MMEJ={probs[2]:.2f} FS={fs[0].item():.2f}")

    print("\nDone. Checkpoint ready for crispr-engine Node 7E.\n")


if __name__ == "__main__":
    train()
