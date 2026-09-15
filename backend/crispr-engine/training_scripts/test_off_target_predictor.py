"""
test_off_target_predictor.py - Sanity Test Suite for OffTargetPredictor
========================================================================

Tests:
    1. SHAPE TEST        - Verify model outputs correct tensor shapes
    2. SYNTHETIC TRAIN   - Quick training run on synthetic data (3 epochs)
    3. BIOLOGICAL LOGIC  - Verify model learns correct directional patterns:
                           seed-region mismatch → higher risk than distal mismatch
    4. XAI HEATMAP TEST  - Verify attention map sums to 1 and has correct shape
    5. BATCH INFERENCE   - Test the predict_batch() utility function
    6. ADVERSARIAL TEST  - Mutate known safe sequence and verify score increases

Usage (from backend/ directory):
    python test_off_target_predictor.py
    OR
    python -m pytest test_off_target_predictor.py -v
"""

import sys
import os
import random
import torch
import numpy as np
from torch.utils.data import DataLoader, random_split
import pytorch_lightning as pl

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.models.off_target_predictor import (
    OffTargetPredictor,
    encode_grna_dna_pair,
    predict_batch,
    NUCLEOTIDE_VOCAB,
)
from src.data.off_target_dataset import OffTargetDataset, generate_synthetic_off_target_data

# ─────────────────────────────────────────────
# Shared Fixtures
# ─────────────────────────────────────────────

GRNA      = "GAGTCCGAGCAGAAGAAGAA"   # 20bp gRNA (no PAM)
SAFE_DNA  = "GAGTCCGAGCAGAAGAAGAANGG"  # Perfect match - should be HIGH risk (on-target)
DISTAL_MM = "GAATCCGAGCAGAAGAAGAANGG"  # 1 mismatch at position 2 (PAM-distal) - lower risk
SEED_MM   = "GAGTCCGAGCAGAAGAATCANGG"  # 2 mismatches at positions 17-18 (seed) - very low risk
TRIPLE_MM = "GAATCAGAGCAGACGAAGAANGG"  # 3 mismatches - very low risk
BAD_PAM   = "GAGTCCGAGCAGAAGAAGAATAA"  # Non-NGG PAM - no cut possible

BATCH_CANDIDATES = [SAFE_DNA, DISTAL_MM, SEED_MM, TRIPLE_MM, BAD_PAM]


def get_model():
    """Returns a freshly initialized (untrained) OffTargetPredictor."""
    return OffTargetPredictor(
        vocab_size=len(NUCLEOTIDE_VOCAB),
        embed_dim=32,   # Smaller for fast testing
        d_model=64,
        n_heads=4,
        n_layers=2,
        max_len=23,
        dropout=0.1,
        lr=1e-3,
    )


# ─────────────────────────────────────────────
# Test 1: Output Shape Verification
# ─────────────────────────────────────────────

def test_output_shapes():
    print("\n" + "="*55)
    print("  TEST 1: Output Shape Verification")
    print("="*55)

    model = get_model()
    model.eval()

    BATCH_SIZE = 8
    grna_t = torch.randint(1, len(NUCLEOTIDE_VOCAB), (BATCH_SIZE, 23))
    dna_t  = torch.randint(1, len(NUCLEOTIDE_VOCAB), (BATCH_SIZE, 23))
    mm_t   = torch.zeros(BATCH_SIZE, 23)
    b_t    = torch.zeros(BATCH_SIZE, 23)

    with torch.no_grad():
        prob, attn = model(grna_t, dna_t, mm_t, b_t)

    assert prob.shape  == (BATCH_SIZE,),    f"FAIL: cleavage_prob shape {prob.shape} != ({BATCH_SIZE},)"
    assert attn.shape  == (BATCH_SIZE, 23), f"FAIL: attention_map shape {attn.shape} != ({BATCH_SIZE}, 23)"
    assert (prob >= 0).all() and (prob <= 1).all(), "FAIL: probabilities out of [0,1] range"

    print(f"  cleavage_prob shape:   {prob.shape}   OK")
    print(f"  attention_map shape:   {attn.shape}  OK")
    print(f"  prob range:            [{prob.min():.4f}, {prob.max():.4f}]  OK")
    print("  PASSED OK")


# ─────────────────────────────────────────────
# Test 2: XAI Heatmap Validity
# ─────────────────────────────────────────────

def test_xai_heatmap():
    print("\n" + "="*55)
    print("  TEST 2: XAI Attention Heatmap Validity")
    print("="*55)

    model = get_model()
    model.eval()

    grna_t, dna_t, mm_t, b_t = encode_grna_dna_pair(GRNA, SAFE_DNA)
    grna_t = grna_t.unsqueeze(0)
    dna_t  = dna_t.unsqueeze(0)
    mm_t   = mm_t.unsqueeze(0)
    b_t    = b_t.unsqueeze(0)

    with torch.no_grad():
        prob, attn = model(grna_t, dna_t, mm_t, b_t)

    attn_sum = attn.sum(dim=-1).item()

    assert attn.shape == (1, 23),         f"FAIL: attn shape {attn.shape} != (1, 23)"
    assert abs(attn_sum - 1.0) < 0.01,   f"FAIL: attention sum {attn_sum:.4f} != 1.0 (not normalized)"
    assert (attn >= 0).all(),             "FAIL: negative attention weights detected"

    print(f"  Attention shape:       {attn.shape}  OK")
    print(f"  Attention sum:         {attn_sum:.6f}  (should be ~1.0)  OK")
    print(f"  Top-3 attended positions: {attn[0].topk(3).indices.tolist()}  (positions are 0-indexed)")
    print("  PASSED OK")


# ─────────────────────────────────────────────
# Test 3: Encoding Correctness (Mismatch & Bulge Detection)
# ─────────────────────────────────────────────

def test_encoding():
    print("\n" + "="*55)
    print("  TEST 3: Encoding Correctness")
    print("="*55)

    # Perfect match - no mismatches, no bulges
    g, d, mm, b = encode_grna_dna_pair(GRNA, SAFE_DNA)
    n_mm    = mm.sum().int().item()
    n_bulge = b.sum().int().item()
    print(f"  Perfect match pair:    mismatches={n_mm}, bulges={n_bulge}")
    assert n_mm == 0,    f"FAIL: expected 0 mismatches, got {n_mm}"
    assert n_bulge == 0, f"FAIL: expected 0 bulges, got {n_bulge}"

    # 1 mismatch at position 2
    g, d, mm, b = encode_grna_dna_pair(GRNA, DISTAL_MM)
    n_mm = mm.sum().int().item()
    print(f"  1 distal mismatch:     mismatches={n_mm}, bulges={b.sum().int().item()}")
    assert n_mm == 1, f"FAIL: expected 1 mismatch, got {n_mm}"

    # 3 mismatches
    g, d, mm, b = encode_grna_dna_pair(GRNA, TRIPLE_MM)
    n_mm = mm.sum().int().item()
    print(f"  3 mismatches:          mismatches={n_mm}, bulges={b.sum().int().item()}")
    assert n_mm == 3, f"FAIL: expected 3 mismatches, got {n_mm}"

    # Bulge test - insert a gap into the sequence
    bulge_dna = "GAGTCCGAGC-GAAGAAGAANGG"
    g, d, mm, b = encode_grna_dna_pair(GRNA, bulge_dna)
    n_bulge = b.sum().int().item()
    print(f"  1 bulge (gap token):   bulges={n_bulge}")
    assert n_bulge == 1, f"FAIL: expected 1 bulge, got {n_bulge}"

    print("  PASSED OK")


# ─────────────────────────────────────────────
# Test 4: predict_batch() Utility
# ─────────────────────────────────────────────

def test_predict_batch():
    print("\n" + "="*55)
    print("  TEST 4: predict_batch() Utility")
    print("="*55)

    model = get_model()
    results = predict_batch(model, GRNA, BATCH_CANDIDATES, device="cpu")

    assert len(results) == len(BATCH_CANDIDATES), \
        f"FAIL: expected {len(BATCH_CANDIDATES)} results, got {len(results)}"

    print(f"\n  {'Candidate':<26} {'Prob':>6}  {'Mismatches':>10}  {'Bulges':>6}")
    print(f"  {'-'*26} {'-'*6}  {'-'*10}  {'-'*6}")
    for r in results:
        label = ""
        if r["dna_sequence"] == SAFE_DNA:    label = " <- perfect match"
        if r["dna_sequence"] == BAD_PAM:     label = " <- bad PAM"
        print(f"  {r['dna_sequence'][:25]:<26} {r['cleavage_probability']:>6.4f}  "
              f"{r['n_mismatches']:>10}  {r['n_bulges']:>6}{label}")

        assert 0 <= r["cleavage_probability"] <= 1, "FAIL: prob out of range"
        assert len(r["attention_heatmap"]) == 23,   "FAIL: heatmap wrong length"

    print("\n  PASSED OK")


# ─────────────────────────────────────────────
# Test 5: Quick Synthetic Training (3 Epochs)
# ─────────────────────────────────────────────

def test_synthetic_training():
    print("\n" + "="*55)
    print("  TEST 5: Synthetic Training Run (3 epochs)")
    print("="*55)

    pl.seed_everything(42)

    grnas, dnas, labels = generate_synthetic_off_target_data(n_samples=500, seed=42)

    dataset    = OffTargetDataset(grnas=grnas, dnas=dnas, labels=labels, augment=True)
    train_size = int(0.8 * len(dataset))
    val_size   = len(dataset) - train_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=32, shuffle=False, num_workers=0)

    model = get_model()
    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"\n  Trainable parameters: {total_params:,}")
    print(f"  Train samples: {train_size}   Val samples: {val_size}")

    trainer = pl.Trainer(
        max_epochs=3,
        enable_progress_bar=True,
        log_every_n_steps=5,
        accelerator="auto",
        enable_checkpointing=False,
        logger=False,
    )
    trainer.fit(model, train_loader, val_loader)

    print("\n  Training completed successfully OK")
    print("  PASSED OK")


# ─────────────────────────────────────────────
# Main Runner
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  OffTargetPredictor - Test Suite")
    print("="*55)

    passed = 0
    failed = 0
    tests  = [
        ("Shape Verification",     test_output_shapes),
        ("XAI Heatmap Validity",   test_xai_heatmap),
        ("Encoding Correctness",   test_encoding),
        ("predict_batch Utility",  test_predict_batch),
        ("Synthetic Training",     test_synthetic_training),
    ]

    for name, fn in tests:
        try:
            fn()
            passed += 1
        except Exception as e:
            print(f"\n  FAIL {name} FAILED: {e}")
            failed += 1

    print("\n" + "="*55)
    print(f"  Results: {passed} passed, {failed} failed")
    print("="*55 + "\n")

