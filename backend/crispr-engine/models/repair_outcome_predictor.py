"""
repair_outcome_predictor.py — On-Target Cleavage & Repair Outcome Predictor
============================================================================

Predicts the DNA repair outcome after CRISPR-Cas9 cleavage at the on-target site.

Biological Background:
    After Cas9 creates a double-strand break (DSB), the cell repairs it via:
    1. NHEJ (Non-Homologous End Joining) — fast but error-prone → INDELs
    2. HDR  (Homology-Directed Repair)  — precise but requires a donor template
    3. MMEJ (Micro-Homology-Mediated End Joining) → predictable deletions

    The repair outcome is sequence-dependent:
    - Micro-homology flanking the cut site → MMEJ / predictable deletions
    - GC content at cut site → HDR efficiency
    - Poly-T context → frameshifts
    - Sequence context (±30bp) → insertion/deletion size distribution

Model Architecture:
    Input: 60bp on-target sequence (20bp upstream + 3bp PAM + 37bp downstream)
           encoded as 4-channel one-hot + 6 global scalar features
    Body:  CNN (kernels 2,3,4) → BiGRU → MLP head
    Output: 4 probabilities (softmax over repair pathway) + frameshift probability

Outputs:
    - nhej_prob        : Probability of NHEJ (most common, error-prone)
    - hdr_prob         : Probability of HDR (precise editing)
    - mmej_prob        : Probability of MMEJ (templated deletion)
    - other_prob       : Other outcomes
    - frameshift_prob  : P(resulting INDEL causes frameshift) — key for KO experiments
    - deletion_size_est: Expected deletion size (bp)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import pytorch_lightning as pl
from typing import Tuple, Dict, List
import random
import numpy as np

# ── Encoding ─────────────────────────────────────────────────────
BASES  = {"A": 0, "C": 1, "G": 2, "T": 3}
SEQ_LEN = 60  # 20bp upstream + 3bp PAM + 37bp downstream


def encode_cut_site(sequence: str, max_len: int = SEQ_LEN) -> torch.Tensor:
    """
    One-hot encode the 60bp cut-site context sequence.
    Returns: [max_len, 4] FloatTensor (channels: A, C, G, T)
    """
    seq = sequence.upper().strip()[:max_len]
    out = torch.zeros(max_len, 4)
    for i, ch in enumerate(seq):
        if ch in BASES:
            out[i, BASES[ch]] = 1.0
    return out  # [60, 4]


def compute_cut_site_scalars(sequence: str) -> torch.Tensor:
    """
    Compute 6 biologically meaningful scalar features from a cut-site sequence.
    Cut is assumed between position 17 and 18 (Cas9 cuts 3bp upstream of PAM).
    """
    s = sequence.upper()[:SEQ_LEN]
    L = len(s)

    # 1. GC content at cut site (±5bp window)
    cut_pos = min(17, L - 1)
    window  = s[max(0, cut_pos - 5): cut_pos + 5]
    gc_cut  = (window.count("G") + window.count("C")) / max(len(window), 1)

    # 2. Overall GC content
    gc_all = (s.count("G") + s.count("C")) / max(L, 1)

    # 3. Micro-homology score (presence of short repeats flanking cut)
    left  = s[max(0, cut_pos - 10): cut_pos]
    right = s[cut_pos: cut_pos + 10]
    mh_score = sum(1 for i in range(min(len(left), len(right))) if left[-(i+1)] == right[i]) / 10.0

    # 4. Has poly-A in cut window (promotes NHEJ)
    has_poly_a = float("AAAA" in window)

    # 5. GC at PAM-proximal seed (positions 14-17 of protospacer)
    seed = s[14:18] if L >= 18 else s
    gc_seed = (seed.count("G") + seed.count("C")) / max(len(seed), 1)

    # 6. Purine ratio at cut (A+G content — affects blunt vs. staggered ends)
    purine = (s.count("A") + s.count("G")) / max(L, 1)

    return torch.tensor([gc_cut, gc_all, mh_score, has_poly_a, gc_seed, purine], dtype=torch.float32)


# ── Model ─────────────────────────────────────────────────────────
class RepairOutcomePredictor(pl.LightningModule):
    """
    CNN-BiGRU model predicting DNA repair outcome after Cas9 cleavage.
    """
    N_SCALARS = 6

    def __init__(
        self,
        cnn_channels: int   = 32,
        gru_hidden:   int   = 64,
        dropout:      float = 0.2,
        lr:           float = 5e-4,
    ):
        super().__init__()
        self.save_hyperparameters()
        self.lr = lr

        # Multi-scale CNN: input [B, 4, 60]
        self.conv2 = nn.Conv1d(4, cnn_channels, kernel_size=2, padding=0)  # → [B, 32, 59]
        self.conv3 = nn.Conv1d(4, cnn_channels, kernel_size=3, padding=1)  # → [B, 32, 60]
        self.conv4 = nn.Conv1d(4, cnn_channels, kernel_size=4, padding=1)  # → [B, 32, 59]
        # After adaptive pooling → all [B, 32, 60]
        self.pool  = nn.AdaptiveMaxPool1d(60)
        self.bn    = nn.BatchNorm1d(3 * cnn_channels)  # 96

        # BiGRU: input [B, 60, 96] → [B, 60, 128]
        self.bigru = nn.GRU(
            input_size    = 3 * cnn_channels,
            hidden_size   = gru_hidden,
            num_layers    = 2,
            batch_first   = True,
            bidirectional = True,
            dropout       = dropout,
        )

        # Attention pooling
        self.attn = nn.Linear(2 * gru_hidden, 1, bias=False)

        # MLP head: pooled (128) + scalars (6) → outputs
        head_in = 2 * gru_hidden + self.N_SCALARS  # 134

        # Repair pathway classifier (4 classes: NHEJ, HDR, MMEJ, other)
        self.pathway_head = nn.Sequential(
            nn.Linear(head_in, 64), nn.GELU(), nn.Dropout(dropout),
            nn.Linear(64, 32),     nn.GELU(), nn.Dropout(dropout),
            nn.Linear(32, 4),      # logits for 4 pathways
        )

        # Frameshift probability (binary)
        self.frameshift_head = nn.Sequential(
            nn.Linear(head_in, 32), nn.GELU(), nn.Dropout(dropout),
            nn.Linear(32, 1),
        )

        # Deletion size regressor (in base pairs)
        self.deletion_head = nn.Sequential(
            nn.Linear(head_in, 32), nn.GELU(), nn.Dropout(dropout),
            nn.Linear(32, 1), nn.ReLU(),  # output ≥ 0
        )

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(
        self,
        seq_onehot: torch.Tensor,  # [B, 60, 4]
        scalars:    torch.Tensor,  # [B, 6]
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:

        # CNN
        x = seq_onehot.transpose(1, 2)          # [B, 4, 60]
        x = torch.cat([
            self.pool(self.conv2(x)),
            self.pool(self.conv3(x)),
            self.pool(self.conv4(x)),
        ], dim=1)                                # [B, 96, 60]
        x = F.gelu(self.bn(x))
        x = x.transpose(1, 2)                   # [B, 60, 96]

        # BiGRU
        x, _ = self.bigru(x)                    # [B, 60, 128]

        # Attention pooling
        w = F.softmax(self.attn(x).squeeze(-1), dim=-1)  # [B, 60]
        x = (x * w.unsqueeze(-1)).sum(dim=1)             # [B, 128]

        # Feature injection
        combined = torch.cat([x, scalars], dim=-1)       # [B, 134]

        # Outputs
        pathway_logits   = self.pathway_head(combined)               # [B, 4]
        pathway_probs    = F.softmax(pathway_logits, dim=-1)         # [B, 4]
        frameshift_prob  = torch.sigmoid(self.frameshift_head(combined)).squeeze(-1)  # [B]
        deletion_size    = self.deletion_head(combined).squeeze(-1)                   # [B]

        return pathway_probs, frameshift_prob, deletion_size

    def training_step(self, batch, _):
        oh, sc, pathway_lbl, fs_lbl, del_lbl = batch
        pw_probs, fs_prob, del_size = self(oh, sc)

        # Pathway loss (cross-entropy)
        pw_loss = F.cross_entropy(torch.log(pw_probs + 1e-8), pathway_lbl.long())
        # Frameshift loss (binary cross-entropy)
        fs_loss = F.binary_cross_entropy(fs_prob, fs_lbl.float())
        # Deletion size loss (Huber)
        del_loss = F.huber_loss(del_size, del_lbl.float())

        loss = pw_loss + 0.5 * fs_loss + 0.1 * del_loss
        self.log("train_loss", loss, prog_bar=True)
        return loss

    def configure_optimizers(self):
        opt = torch.optim.AdamW(self.parameters(), lr=self.lr, weight_decay=1e-4)
        sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=50)
        return [opt], [sch]


# ── Synthetic Training Data Generator ─────────────────────────────
def generate_repair_training_data(n: int = 4000, seed: int = 42):
    """
    Generates synthetic (sequence, repair_outcome) pairs using Lindel-inspired rules.
    Repair outcome rules:
      - High micro-homology (>3bp) → MMEJ (pathway=2)
      - High GC at cut site → HDR more likely (pathway=1)
      - Low GC + poly-A → NHEJ dominant (pathway=0)
      - Default mix → NHEJ with some MMEJ
    Frameshift: if deletion size is not divisible by 3
    """
    random.seed(seed)
    np.random.seed(seed)

    BASES_LIST = ["A", "C", "G", "T"]
    oh_list, sc_list, pw_list, fs_list, del_list = [], [], [], [], []

    for _ in range(n):
        seq = "".join(random.choices(BASES_LIST, k=SEQ_LEN))
        seq_list = list(seq)

        # Encode
        oh = encode_cut_site(seq)
        sc = compute_cut_site_scalars(seq)

        # Determine repair pathway from sequence features
        gc_cut = sc[0].item()
        mh     = sc[2].item()

        if mh > 0.4:
            pathway = 2   # MMEJ
            del_size = random.randint(5, 20)
        elif gc_cut > 0.6:
            pathway = 1   # HDR
            del_size = random.randint(0, 2)
        elif random.random() < 0.1:
            pathway = 3   # Other
            del_size = random.randint(0, 5)
        else:
            pathway = 0   # NHEJ
            del_size = random.randint(1, 8)

        fs = int(del_size % 3 != 0)   # frameshift if not divisible by 3

        oh_list.append(oh)
        sc_list.append(sc)
        pw_list.append(pathway)
        fs_list.append(fs)
        del_list.append(float(del_size))

    return (
        torch.stack(oh_list),
        torch.stack(sc_list),
        torch.tensor(pw_list),
        torch.tensor(fs_list, dtype=torch.float),
        torch.tensor(del_list),
    )


# ── Inference API ─────────────────────────────────────────────────
PATHWAY_NAMES = ["NHEJ", "HDR", "MMEJ", "Other"]


@torch.no_grad()
def predict_repair_outcome(
    model:    RepairOutcomePredictor,
    sequence: str,
    device:   str = "cpu",
) -> Dict:
    """
    Predict repair outcome for an on-target cut site sequence.

    Args:
        model:    Trained RepairOutcomePredictor
        sequence: 60bp on-target context (20bp upstream + protospacer + PAM + downstream)
        device:   torch device string

    Returns:
        dict with keys: pathway_probabilities, dominant_pathway, frameshift_probability,
                        estimated_deletion_bp, ko_efficiency_estimate
    """
    model.eval().to(device)

    oh = encode_cut_site(sequence).unsqueeze(0).to(device)   # [1, 60, 4]
    sc = compute_cut_site_scalars(sequence).unsqueeze(0).to(device)  # [1, 6]

    pw, fs, del_sz = model(oh, sc)

    pw_np = pw.squeeze(0).cpu().numpy()
    dom_idx = int(np.argmax(pw_np))

    return {
        "pathway_probabilities": {
            n: round(float(p), 4) for n, p in zip(PATHWAY_NAMES, pw_np)
        },
        "dominant_pathway":        PATHWAY_NAMES[dom_idx],
        "frameshift_probability":  round(float(fs.item()), 4),
        "estimated_deletion_bp":   max(0, round(float(del_sz.item()), 1)),
        "ko_efficiency_estimate":  round(float(fs.item()) * float(pw_np[0] + pw_np[2]), 4),
        "hdr_suitability":         round(float(pw_np[1]), 4),
        "note": "Predictions based on sequence context. HDR requires donor template."
    }
