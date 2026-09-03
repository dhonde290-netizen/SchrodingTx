"""
off_target_predictor_v3.py — High-Accuracy Off-Target Predictor
================================================================

Major improvements over v2:
    1. 14-channel biological feature encoding per position
       (one-hot for ACGT, match/transition/transversion/bulge, PAM zone, seed zone)
    2. 9 global biological scalar features injected at the MLP head
       (GC content, PAM strength, mismatch type ratio, seed region stats)
    3. Hybrid CNN → BiLSTM → Transformer architecture
       - Multi-scale CNN (kernels 3,5,7) captures local sequence motifs
       - BiLSTM adds sequential position context
       - Transformer adds global cross-position dependencies
    4. Attention-weighted pooling (not mean pooling)
       — model learns WHICH positions matter most per prediction
    5. Temperature scaling layer for calibrated, reliable probability outputs
    6. Label smoothing (0.05) for better generalization
    7. Backwards compatible with predict_batch() API

Architecture:
    Input (gRNA, DNA, mismatch_flags, bulge_flags)
        ↓
    14-channel per-position features  +  9 global scalars
        ↓
    Multi-scale CNN [3 kernels] → 96 channels
        ↓
    BiLSTM (2-layer, hidden=64, bidirectional) → 128 channels
        ↓
    Transformer (2 layers, 4 heads, d_model=128)
        ↓
    Attention-weighted pooling → [B, 128]
        ↓
    Concat with global scalars → [B, 137]
        ↓
    MLP (137→128→64→1) + Temperature Scaling + Sigmoid
        ↓
    cleavage_probability [B],  attention_map [B, 23]
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import pytorch_lightning as pl
from typing import Tuple

# ── Vocabulary (same as v2 for compatibility) ───────────────────
NUCLEOTIDE_VOCAB = {
    "PAD": 0,
    "A":   1,
    "C":   2,
    "G":   3,
    "T":   4,
    "-":   5,   # Gap / Bulge
    "N":   6,   # Unknown
}
VOCAB_SIZE = len(NUCLEOTIDE_VOCAB)  # 7

# Transition pairs (same chemical class — more tolerated by Cas9)
# A(1)↔G(3): purine↔purine  |  C(2)↔T(4): pyrimidine↔pyrimidine
TRANSITION_PAIRS = {(1, 3), (3, 1), (2, 4), (4, 2)}


# ── Sequence Encoding Utility (same API as v2) ──────────────────
def encode_grna_dna_pair(
    grna: str,
    dna:  str,
    max_len: int = 23
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    """Encodes a (gRNA, DNA) alignment pair into 4 tensors. (API-compatible with v2)"""
    grna_enc, dna_enc, mismatches, bulges = [], [], [], []
    for i in range(max_len):
        g = grna[i].upper() if i < len(grna) else "PAD"
        d = dna[i].upper()  if i < len(dna)  else "PAD"
        g_idx = NUCLEOTIDE_VOCAB.get(g, NUCLEOTIDE_VOCAB["N"])
        d_idx = NUCLEOTIDE_VOCAB.get(d, NUCLEOTIDE_VOCAB["N"])
        grna_enc.append(g_idx)
        dna_enc.append(d_idx)
        is_bulge = 1.0 if (g == "-" or d == "-") else 0.0
        is_mismatch = 1.0 if (g != d and is_bulge == 0.0 and g != "PAD" and d != "PAD") else 0.0
        bulges.append(is_bulge)
        mismatches.append(is_mismatch)
    return (
        torch.tensor(grna_enc,   dtype=torch.long),
        torch.tensor(dna_enc,    dtype=torch.long),
        torch.tensor(mismatches, dtype=torch.float),
        torch.tensor(bulges,     dtype=torch.float),
    )


# ── Focal Loss with Label Smoothing ─────────────────────────────
class FocalLossWithSmoothing(nn.Module):
    """
    Focal Loss (Lin et al. 2017) + Label Smoothing (Szegedy et al. 2016).
    
    Label smoothing prevents overconfident predictions — critical for
    small real-data fine-tuning where the model can memorize training labels.
    Smoothing 0.05 means: positive label → 0.95, negative label → 0.05.
    """
    def __init__(self, alpha: float = 0.75, gamma: float = 2.0, smoothing: float = 0.05):
        super().__init__()
        self.alpha     = alpha
        self.gamma     = gamma
        self.smoothing = smoothing

    def forward(self, preds: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        # Apply label smoothing
        targets_smooth = targets * (1 - self.smoothing) + 0.5 * self.smoothing

        bce     = F.binary_cross_entropy(preds, targets_smooth, reduction="none")
        p_t     = preds * targets + (1 - preds) * (1 - targets)
        alpha_t = self.alpha * targets + (1 - self.alpha) * (1 - targets)
        focal_w = alpha_t * (1 - p_t) ** self.gamma
        return (focal_w * bce).mean()


# ── Temperature Scaling ──────────────────────────────────────────
class TemperatureScaler(nn.Module):
    """
    Learnable temperature scaling for calibrated probability outputs.
    Platt scaling variant: logit / T where T is learned.
    Prevents the model from being overconfident (T > 1) or
    underconfident (T < 1).
    """
    def __init__(self):
        super().__init__()
        self.temperature = nn.Parameter(torch.ones(1))

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        return logits / self.temperature.clamp(min=0.1)


# ── Main Model ────────────────────────────────────────────────────
class OffTargetPredictorV3(pl.LightningModule):
    """
    Hybrid CNN-BiLSTM-Transformer off-target cleavage predictor.
    See module docstring for full architecture description.
    """

    N_POS_FEATURES = 14   # per-position biological channels
    N_GLOBAL_SCALARS = 9  # global biological scalars

    def __init__(
        self,
        cnn_channels:    int   = 32,    # filters per CNN kernel
        bilstm_hidden:   int   = 64,    # hidden size per BiLSTM direction
        d_model:         int   = 128,   # must == 2 * bilstm_hidden
        n_transformer:   int   = 2,     # transformer layers
        n_heads:         int   = 4,
        dropout:         float = 0.2,
        focal_alpha:     float = 0.75,
        focal_gamma:     float = 2.0,
        label_smoothing: float = 0.05,
        lr:              float = 1e-3,
    ):
        super().__init__()
        self.save_hyperparameters()
        self.lr = lr

        # ── Multi-scale CNN ─────────────────────────────────────
        # 3 parallel Conv1d with kernel sizes 3, 5, 7
        # Input: [B, 14, 23]  →  Each: [B, cnn_channels, 23]  →  Concat: [B, 3*cnn_channels, 23]
        self.conv3 = nn.Conv1d(self.N_POS_FEATURES, cnn_channels, kernel_size=3, padding=1)
        self.conv5 = nn.Conv1d(self.N_POS_FEATURES, cnn_channels, kernel_size=5, padding=2)
        self.conv7 = nn.Conv1d(self.N_POS_FEATURES, cnn_channels, kernel_size=7, padding=3)
        cnn_out    = 3 * cnn_channels  # 96
        self.bn_cnn = nn.BatchNorm1d(cnn_out)

        # ── BiLSTM ──────────────────────────────────────────────
        # Input: [B, 23, 96]  →  Output: [B, 23, 2*bilstm_hidden = 128]
        self.bilstm = nn.LSTM(
            input_size    = cnn_out,
            hidden_size   = bilstm_hidden,
            num_layers    = 2,
            batch_first   = True,
            bidirectional = True,
            dropout       = dropout if n_transformer > 1 else 0,
        )
        lstm_out = 2 * bilstm_hidden  # 128

        # ── Projection to d_model (if lstm_out != d_model) ──────
        self.lstm_proj = nn.Linear(lstm_out, d_model) if lstm_out != d_model else nn.Identity()

        # ── Transformer ─────────────────────────────────────────
        # Input: [B, 23, d_model]  →  Output: [B, 23, d_model]
        enc_layer = nn.TransformerEncoderLayer(
            d_model        = d_model,
            nhead          = n_heads,
            dim_feedforward= d_model * 4,
            dropout        = dropout,
            batch_first    = True,
            norm_first     = True,   # Pre-norm for training stability
        )
        self.transformer = nn.TransformerEncoder(
            enc_layer,
            num_layers           = n_transformer,
            enable_nested_tensor = False,
        )

        # ── Attention-Weighted Pooling ───────────────────────────
        # Learn which of the 23 positions matters most per prediction
        self.attn_query = nn.Linear(d_model, 1, bias=False)

        # ── MLP Classification Head ──────────────────────────────
        # Takes pooled transformer output + global scalars
        head_in = d_model + self.N_GLOBAL_SCALARS
        self.fc1      = nn.Linear(head_in, 128)
        self.fc2      = nn.Linear(128, 64)
        self.fc3      = nn.Linear(64, 1)
        self.dropout  = nn.Dropout(dropout)
        self.ln1      = nn.LayerNorm(128)
        self.ln2      = nn.LayerNorm(64)

        # ── Temperature Scaling ──────────────────────────────────
        self.temp_scaler = TemperatureScaler()

        # ── Loss ─────────────────────────────────────────────────
        self.loss_fn = FocalLossWithSmoothing(
            alpha=focal_alpha, gamma=focal_gamma, smoothing=label_smoothing
        )

        self._init_weights()

    def _init_weights(self):
        """Xavier initialization for linear layers."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Conv1d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")

    # ── Biological Feature Construction ─────────────────────────

    @staticmethod
    def _nucleotide_onehot(tokens: torch.Tensor) -> torch.Tensor:
        """
        tokens: [B, L] LongTensor, values 0-6
        Returns: [B, L, 4] FloatTensor (channels: A, C, G, T)
        PAD/GAP/N → all-zeros row
        """
        clipped = tokens.clamp(0, 4)                          # [B, L]
        oh = F.one_hot(clipped, num_classes=5).float()        # [B, L, 5]
        oh = oh[:, :, 1:]                                     # Remove PAD channel → [B, L, 4]
        valid = ((tokens >= 1) & (tokens <= 4)).float().unsqueeze(-1)
        return oh * valid                                      # [B, L, 4]

    def _build_positional_features(
        self,
        grna: torch.Tensor,   # [B, 23]
        dna:  torch.Tensor,   # [B, 23]
        mm:   torch.Tensor,   # [B, 23] float mismatch flags
        bulge: torch.Tensor,  # [B, 23] float bulge flags
    ) -> torch.Tensor:
        """Build the 14-channel per-position biological feature matrix. [B, 23, 14]"""
        dev = grna.device

        # One-hot for each strand
        grna_oh = self._nucleotide_onehot(grna)   # [B, 23, 4]
        dna_oh  = self._nucleotide_onehot(dna)    # [B, 23, 4]

        # Match flag
        match = ((grna == dna) & (grna >= 1) & (grna <= 4)).float().unsqueeze(-1)  # [B, 23, 1]

        # Transition mismatch: A(1)↔G(3) or C(2)↔T(4)
        trans = (
            ((grna == 1) & (dna == 3)) | ((grna == 3) & (dna == 1)) |
            ((grna == 2) & (dna == 4)) | ((grna == 4) & (dna == 2))
        ).float().unsqueeze(-1)                                                     # [B, 23, 1]

        # Transversion: mismatch but not transition
        transv = (mm.unsqueeze(-1) - trans).clamp(0.0, 1.0)                        # [B, 23, 1]

        # Bulge
        bulge_ = bulge.unsqueeze(-1)                                                # [B, 23, 1]

        # PAM zone (positions 20-22) and seed zone (positions 12-19)
        pam_mask  = torch.zeros(grna.size(0), 23, 1, device=dev)
        seed_mask = torch.zeros(grna.size(0), 23, 1, device=dev)
        pam_mask[:, 20:, :]   = 1.0
        seed_mask[:, 12:20, :] = 1.0

        return torch.cat([grna_oh, dna_oh, match, trans, transv, bulge_, pam_mask, seed_mask], dim=-1)
        # Total: 4+4+1+1+1+1+1+1 = 14

    def _compute_global_scalars(
        self,
        grna:  torch.Tensor,   # [B, 23]
        dna:   torch.Tensor,   # [B, 23]
        mm:    torch.Tensor,   # [B, 23]
        bulge: torch.Tensor,   # [B, 23]
    ) -> torch.Tensor:
        """Compute 9 global biological scalars. [B, 9]"""
        # GC content (protospacer only, positions 0-19)
        gc_g = ((grna[:, :20] == 3) | (grna[:, :20] == 2)).float().mean(dim=1, keepdim=True)
        gc_d = ((dna[:, :20]  == 3) | (dna[:, :20]  == 2)).float().mean(dim=1, keepdim=True)

        # Mismatch counts
        n_mm      = mm.sum(dim=1, keepdim=True) / 20.0
        n_seed_mm = mm[:, 12:20].sum(dim=1, keepdim=True) / 8.0
        n_bulge   = bulge.sum(dim=1, keepdim=True) / 23.0

        # PAM strength: positions 21, 22 in DNA (the GG of NGG)
        if dna.shape[1] > 22:
            d21, d22 = dna[:, 21], dna[:, 22]
        else:
            d21 = d22 = dna[:, -1]

        is_ngg = ((d21 == 3) & (d22 == 3)).float()   # NGG — full strength
        is_nag = ((d21 == 1) & (d22 == 3)).float()   # NAG — reduced (~60%)
        pam_str = (is_ngg * 1.0 + is_nag * 0.6 + (1 - is_ngg - is_nag).clamp(0) * 0.2).unsqueeze(-1)

        # Transition / (mismatch + eps)
        n_trans = (
            ((grna == 1) & (dna == 3)) | ((grna == 3) & (dna == 1)) |
            ((grna == 2) & (dna == 4)) | ((grna == 4) & (dna == 2))
        ).float().sum(dim=1, keepdim=True)
        trans_ratio = n_trans / (mm.sum(dim=1, keepdim=True) + 1e-8)

        # GC in seed region
        gc_seed = ((grna[:, 12:20] == 3) | (grna[:, 12:20] == 2)).float().mean(dim=1, keepdim=True)

        # Has canonical GG PAM
        has_gg = ((d21 == 3) & (d22 == 3)).float().unsqueeze(-1)

        return torch.cat([gc_g, gc_d, n_mm, n_seed_mm, n_bulge, pam_str, trans_ratio, gc_seed, has_gg], dim=-1)
        # Total: 9

    # ── Forward Pass ────────────────────────────────────────────

    def forward(
        self,
        grna_tokens:    torch.Tensor,  # [B, 23] LongTensor
        dna_tokens:     torch.Tensor,  # [B, 23] LongTensor
        mismatch_flags: torch.Tensor,  # [B, 23] FloatTensor
        bulge_flags:    torch.Tensor,  # [B, 23] FloatTensor
    ) -> Tuple[torch.Tensor, torch.Tensor]:

        # ── 1. Build biological feature matrix ──────────────────
        feat = self._build_positional_features(
            grna_tokens, dna_tokens, mismatch_flags, bulge_flags
        )                                                           # [B, 23, 14]

        # ── 2. Global scalars ────────────────────────────────────
        scalars = self._compute_global_scalars(
            grna_tokens, dna_tokens, mismatch_flags, bulge_flags
        )                                                           # [B, 9]

        # ── 3. Multi-scale CNN ───────────────────────────────────
        x = feat.transpose(1, 2)                                    # [B, 14, 23]
        x = torch.cat([
            self.conv3(x),
            self.conv5(x),
            self.conv7(x),
        ], dim=1)                                                   # [B, 96, 23]
        x = F.gelu(self.bn_cnn(x))
        x = x.transpose(1, 2)                                      # [B, 23, 96]

        # ── 4. BiLSTM ────────────────────────────────────────────
        x, _ = self.bilstm(x)                                      # [B, 23, 128]

        # ── 5. Project to d_model ────────────────────────────────
        x = self.lstm_proj(x)                                      # [B, 23, d_model]

        # ── 6. Transformer ───────────────────────────────────────
        x = self.transformer(x)                                    # [B, 23, d_model]

        # ── 7. Attention-weighted pooling ────────────────────────
        # The attention scores directly tell us which positions
        # matter most — this IS the XAI heatmap.
        attn_logits  = self.attn_query(x).squeeze(-1)              # [B, 23]
        attn_weights = F.softmax(attn_logits, dim=-1)              # [B, 23]
        pooled = (x * attn_weights.unsqueeze(-1)).sum(dim=1)       # [B, d_model]

        # ── 8. Feature injection ─────────────────────────────────
        combined = torch.cat([pooled, scalars], dim=-1)            # [B, d_model+9]

        # ── 9. MLP head ──────────────────────────────────────────
        out = self.dropout(F.gelu(self.ln1(self.fc1(combined))))   # [B, 128]
        out = self.dropout(F.gelu(self.ln2(self.fc2(out))))        # [B, 64]
        logit = self.fc3(out)                                      # [B, 1]

        # ── 10. Temperature scaling + Sigmoid ────────────────────
        logit_cal     = self.temp_scaler(logit)
        cleavage_prob = torch.sigmoid(logit_cal).squeeze(-1)       # [B]

        return cleavage_prob, attn_weights   # attn_weights = XAI heatmap

    # ── Training / Validation Steps (Lightning) ─────────────────

    def training_step(self, batch, _):
        grna, dna, mm, bulge, labels = batch
        preds, _ = self(grna, dna, mm, bulge)
        loss = self.loss_fn(preds, labels.float())
        self.log("train_loss", loss, prog_bar=True, on_step=True, on_epoch=True)
        return loss

    def validation_step(self, batch, _):
        grna, dna, mm, bulge, labels = batch
        preds, _ = self(grna, dna, mm, bulge)
        loss = self.loss_fn(preds, labels.float())

        pred_bin = (preds > 0.5).long()
        tp = ((pred_bin == 1) & (labels == 1)).sum().float()
        fp = ((pred_bin == 1) & (labels == 0)).sum().float()
        fn = ((pred_bin == 0) & (labels == 1)).sum().float()
        precision = tp / (tp + fp + 1e-8)
        recall    = tp / (tp + fn + 1e-8)
        f1        = 2 * precision * recall / (precision + recall + 1e-8)

        self.log("val_loss",      loss,      prog_bar=True)
        self.log("val_f1",        f1,        prog_bar=True)
        self.log("val_precision", precision, prog_bar=False)
        self.log("val_recall",    recall,    prog_bar=False)
        return loss

    def configure_optimizers(self):
        optimizer = torch.optim.AdamW(self.parameters(), lr=self.lr, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.OneCycleLR(
            optimizer,
            max_lr       = self.lr,
            total_steps  = self.trainer.estimated_stepping_batches,
            pct_start    = 0.15,    # 15% warm-up
            anneal_strategy = "cos",
        )
        return {
            "optimizer": optimizer,
            "lr_scheduler": {"scheduler": scheduler, "interval": "step"},
        }


# ── Inference API (backwards compatible with v2 predict_batch) ──

@torch.no_grad()
def predict_batch(
    model:          OffTargetPredictorV3,
    grna_sequence:  str,
    candidate_dnas: list[str],
    device:         str = "cpu",
    threshold:      float = 0.5,
) -> list[dict]:
    """
    Batch inference for the SafetyAgent.
    Returns structured results with calibrated probabilities and XAI heatmaps.
    """
    model.eval()
    model.to(device)

    grna_batch, dna_batch, mm_batch, bulge_batch = [], [], [], []
    mm_counts, bulge_counts = [], []

    for dna in candidate_dnas:
        g_t, d_t, mm_t, b_t = encode_grna_dna_pair(grna_sequence, dna)
        grna_batch.append(g_t)
        dna_batch.append(d_t)
        mm_batch.append(mm_t)
        bulge_batch.append(b_t)
        mm_counts.append(int(mm_t.sum().item()))
        bulge_counts.append(int(b_t.sum().item()))

    probs, attn = model(
        torch.stack(grna_batch).to(device),
        torch.stack(dna_batch).to(device),
        torch.stack(mm_batch).to(device),
        torch.stack(bulge_batch).to(device),
    )

    results = []
    for i, dna in enumerate(candidate_dnas):
        p = round(probs[i].item(), 6)
        results.append({
            "dna_sequence":             dna,
            "cleavage_probability":     p,
            "cleavage_predicted":       p >= threshold,
            "risk_level":               "HIGH" if p >= 0.7 else "MEDIUM" if p >= 0.4 else "LOW",
            "attention_heatmap":        attn[i].cpu().tolist(),
            "n_mismatches":             mm_counts[i],
            "n_bulges":                 bulge_counts[i],
            "seed_region_attention":    round(float(attn[i, 12:20].sum().item()), 4),
            "pam_proximal_attention":   round(float(attn[i, 17:23].sum().item()), 4),
        })

    # Sort by risk (highest first)
    results.sort(key=lambda r: r["cleavage_probability"], reverse=True)
    return results
