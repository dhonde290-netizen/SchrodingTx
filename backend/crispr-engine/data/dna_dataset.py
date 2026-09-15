import torch
from torch.utils.data import Dataset
import numpy as np

class DNADataset(Dataset):
    """
    A PyTorch Dataset for loading and encoding DNA sequences and their corresponding
    cleavage activity scores.
    """
    def __init__(self, sequences, scores=None, max_len=23, augment=False):
        """
        Args:
            sequences (list of str): List of DNA sequences (e.g., 20bp guide + 3bp PAM).
            scores (list of float, optional): Cleavage efficiency scores between 0.0 and 1.0.
            max_len (int): Maximum sequence length to pad/truncate to.
            augment (bool): If True, applies random masking during __getitem__ for regularization.
        """
        self.sequences = sequences
        self.scores = scores
        self.max_len = max_len
        self.augment = augment
        
        # Mapping nucleotides to indices for embedding layer (0 is for padding/masking)
        self.char2int = {'A': 1, 'C': 2, 'G': 3, 'T': 4, 'N': 0}

    def __len__(self):
        return len(self.sequences)

    def _encode_sequence(self, seq):
        """Converts a string of DNA into an integer array for the Embedding layer."""
        seq = seq.upper()
        # Truncate or pad
        if len(seq) > self.max_len:
            seq = seq[:self.max_len]
        
        encoded = [self.char2int.get(nuc, 0) for nuc in seq]
        
        # Pad with 0s if shorter than max_len
        if len(encoded) < self.max_len:
            encoded += [0] * (self.max_len - len(encoded))
            
        return np.array(encoded, dtype=np.int64)

    def __getitem__(self, idx):
        seq = self.sequences[idx]
        encoded_seq = self._encode_sequence(seq)
        
        # Data Augmentation: Randomly mask 1-2 bases to force the model to learn broader context
        if self.augment and np.random.rand() > 0.5:
            num_mask = np.random.randint(1, 3)
            mask_indices = np.random.choice(self.max_len, num_mask, replace=False)
            encoded_seq[mask_indices] = 0 # 0 represents the 'N' / unknown token

        seq_tensor = torch.tensor(encoded_seq, dtype=torch.long)
        
        if self.scores is not None:
            score_tensor = torch.tensor(self.scores[idx], dtype=torch.float32)
            return seq_tensor, score_tensor
        
        return seq_tensor
