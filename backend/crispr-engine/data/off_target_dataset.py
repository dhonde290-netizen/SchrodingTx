"""
off_target_dataset.py — Dataset Loader for OffTargetPredictor
==============================================================

Supports two modes:
    1. REAL DATA:      Load from a CSV file (Elevation, GUIDE-seq, DeepCRISPR format)
    2. SYNTHETIC DATA: Generate biologically-grounded synthetic pairs for quick testing
                       before real data is downloaded.

Synthetic data bakes in known biological rules:
    - 1-mismatch in the seed region (positions 17-20) → HIGH cleavage risk
    - 1-mismatch in PAM-distal region (positions 1-5) → LOW cleavage risk
    - 3+ mismatches anywhere → very LOW cleavage risk
    - Bulges (gap tokens) → moderate risk
    - NGG PAM → required for canonical SpCas9 cleavage
"""

import random
import torch
import numpy as np
import pandas as pd
from torch.utils.data import Dataset
from typing import Optional

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from src.models.off_target_predictor import encode_grna_dna_pair, NUCLEOTIDE_VOCAB

BASES = ["A", "C", "G", "T"]
COMPLEMENTS = {"A": "T", "T": "A", "C": "G", "G": "C"}


# ─────────────────────────────────────────────
# Synthetic Data Generator
# ─────────────────────────────────────────────

def generate_synthetic_off_target_data(
    n_samples: int = 3000,
    seed: int = 42,
    positive_rate: float = 0.10,
) -> tuple[list[str], list[str], list[int]]:
    """
    Generates synthetic (gRNA, candidate_DNA, label) triplets
    with biologically realistic patterns baked in.

    Class imbalance is also simulated: ~10% positive (cut) examples,
    90% negative — mirrors real GUIDE-seq data distribution.

    Returns:
        grnas:  list of 20bp gRNA strings
        dnas:   list of 23bp DNA strings (20bp target + 3bp PAM)
        labels: list of 0/1 integers (1 = predicted off-target cut)
    """
    random.seed(seed)
    np.random.seed(seed)

    grnas, dnas, labels = [], [], []

    for _ in range(n_samples):
        # Generate a random 20bp gRNA
        grna = "".join(random.choices(BASES, k=20))

        # Roll for whether this is a positive (cut) or negative (no cut) example
        is_positive = random.random() < positive_rate

        if is_positive:
            label = 1
            # Positive examples: introduce 0–2 mismatches, preferably PAM-distal
            dna_bases = list(grna)
            n_mismatches = random.choices([0, 1, 2], weights=[0.2, 0.5, 0.3])[0]
            if n_mismatches > 0:
                # Prefer PAM-distal positions (1–10) for mismatches
                mismatch_positions = random.sample(range(0, 12), min(n_mismatches, 5))
                for pos in mismatch_positions:
                    orig = dna_bases[pos]
                    alts = [b for b in BASES if b != orig]
                    dna_bases[pos] = random.choice(alts)
            pam = random.choice(BASES) + "GG"  # Canonical NGG PAM (required for cuts)
            dna = "".join(dna_bases) + pam

        else:
            label = 0
            dna_bases = list(grna)
            # Negative examples: many mismatches OR seed-region disruption OR no NGG PAM
            neg_type = random.random()
            if neg_type < 0.40:
                # Many mismatches (3–6) anywhere
                n_mismatches = random.randint(3, 6)
                positions = random.sample(range(20), min(n_mismatches, 20))
                for pos in positions:
                    orig = dna_bases[pos]
                    alts = [b for b in BASES if b != orig]
                    dna_bases[pos] = random.choice(alts)
                pam = random.choice(BASES) + "GG"
            elif neg_type < 0.70:
                # Seed region mismatch (positions 16-20, near PAM) — strongly inhibitory
                seed_pos = random.randint(15, 19)
                orig = dna_bases[seed_pos]
                alts = [b for b in BASES if b != orig]
                dna_bases[seed_pos] = random.choice(alts)
                # Additional mismatch for extra confidence
                extra_pos = random.choice([p for p in range(10, 15)])
                orig2 = dna_bases[extra_pos]
                alts2 = [b for b in BASES if b != orig2]
                dna_bases[extra_pos] = random.choice(alts2)
                pam = random.choice(BASES) + "GG"
            else:
                # Non-canonical PAM (NAA, NCC, NAC etc.) — Cas9 cannot cut
                pam = random.choice(BASES) + random.choice(["AA", "CC", "AC", "CA", "TA", "CT"])
                # Only 1-2 mismatches so the sequence "looks" like a match
                mismatch_pos = random.sample(range(20), random.randint(0, 2))
                for pos in mismatch_pos:
                    orig = dna_bases[pos]
                    alts = [b for b in BASES if b != orig]
                    dna_bases[pos] = random.choice(alts)

            dna = "".join(dna_bases) + pam

        grnas.append(grna)
        dnas.append(dna)
        labels.append(label)

    pos_count = sum(labels)
    print(f"[Synthetic Data] Generated {n_samples} samples: "
          f"{pos_count} positive ({pos_count/n_samples*100:.1f}%), "
          f"{n_samples - pos_count} negative ({(n_samples-pos_count)/n_samples*100:.1f}%)")
    return grnas, dnas, labels


# ─────────────────────────────────────────────
# Dataset Class
# ─────────────────────────────────────────────

class OffTargetDataset(Dataset):
    """
    PyTorch Dataset for the OffTargetPredictor model.

    Accepts either:
      - A CSV/TSV file path (real experimental data)
      - Pre-loaded lists of (grna, dna, label) triplets (synthetic or pre-processed)

    CSV File Format expected:
        grna_sequence, dna_sequence, label
        GAGTCCGAGCAGAAGAAGAA, GAGTCCGAGCAGAAGAAGAANGG, 1
        GAGTCCGAGCAGAAGAAGAA, GAGTCCGAGCAGAAGAATEANGG, 0

    Each sample is encoded into 4 tensors via encode_grna_dna_pair():
        - grna_tokens     [23]  LongTensor
        - dna_tokens      [23]  LongTensor
        - mismatch_flags  [23]  FloatTensor
        - bulge_flags     [23]  FloatTensor
    Plus:
        - label           scalar FloatTensor (0.0 or 1.0)
    """

    def __init__(
        self,
        csv_path:  Optional[str]       = None,
        grnas:     Optional[list[str]] = None,
        dnas:      Optional[list[str]] = None,
        labels:    Optional[list[int]] = None,
        max_len:   int                 = 23,
        augment:   bool                = False,
    ):
        """
        Args:
            csv_path: Path to CSV file with columns [grna_sequence, dna_sequence, label]
            grnas:    List of gRNA strings (used if csv_path is None)
            dnas:     List of DNA strings  (used if csv_path is None)
            labels:   List of 0/1 integers (used if csv_path is None)
            max_len:  Fixed tensor length (default 23 = 20bp + 3bp PAM)
            augment:  If True, randomly masks 1 position to improve generalization
        """
        self.max_len = max_len
        self.augment = augment

        if csv_path is not None:
            df = pd.read_csv(csv_path)
            # Normalize column names (handle different naming conventions)
            df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
            grna_col = next(c for c in df.columns if "grna" in c or "guide" in c or "sgrna" in c)
            dna_col  = next(c for c in df.columns if "dna" in c or "target" in c or "offtarget" in c or "off_target" in c)
            lbl_col  = next(c for c in df.columns if "label" in c or "cut" in c or "cleavage" in c or "score" in c)

            self.grnas  = df[grna_col].astype(str).tolist()
            self.dnas   = df[dna_col].astype(str).tolist()
            # Binarize labels: if score-based (float), threshold at > 0
            raw_labels  = df[lbl_col].tolist()
            self.labels = [1 if float(l) > 0 else 0 for l in raw_labels]
            print(f"[OffTargetDataset] Loaded {len(self.grnas)} samples from {csv_path}")

        elif grnas is not None:
            assert dnas is not None and labels is not None, \
                "Must provide grnas, dnas, and labels together."
            self.grnas  = grnas
            self.dnas   = dnas
            self.labels = labels
        else:
            raise ValueError("Provide either csv_path or (grnas, dnas, labels).")

    def __len__(self) -> int:
        return len(self.grnas)

    def __getitem__(self, idx: int):
        grna  = self.grnas[idx]
        dna   = self.dnas[idx]
        label = self.labels[idx]

        # Encode the (gRNA, DNA) alignment pair into 4 tensors
        grna_t, dna_t, mm_t, bulge_t = encode_grna_dna_pair(grna, dna, self.max_len)

        # Data augmentation: randomly mask 1 PAM-distal position (positions 0-5)
        # Forces the model to not over-rely on any single position
        if self.augment and random.random() > 0.6:
            mask_pos = random.randint(0, 5)
            grna_t[mask_pos] = NUCLEOTIDE_VOCAB["N"]
            dna_t[mask_pos]  = NUCLEOTIDE_VOCAB["N"]

        label_t = torch.tensor(float(label), dtype=torch.float32)
        return grna_t, dna_t, mm_t, bulge_t, label_t
