import torch
import torch.nn as nn
import pytorch_lightning as pl

class CRISPRActivityModel(pl.LightningModule):
    """
    Cleavage Predictor Model (On-Target Efficiency)
    
    Architecture:
    1. Embedding Layer: Converts nucleotide indices to dense vectors.
    2. 1D CNN: Detects local motifs like the PAM sequence and structural landing pads.
    3. Transformer Encoder: Uses self-attention to capture long-range dependencies across the RNA guide.
    4. Regression Head: Outputs a float between 0.0 and 1.0 (Cleavage probability).
    """
    def __init__(self, vocab_size=5, embed_dim=64, num_heads=4, cnn_filters=128, max_len=23, lr=1e-3):
        super().__init__()
        self.save_hyperparameters()
        
        # 1. Embedding Layer (Vocab size 5: N, A, C, G, T)
        self.embedding = nn.Embedding(num_embeddings=vocab_size, embedding_dim=embed_dim, padding_idx=0)
        
        # Positional Encoding (learnable)
        self.pos_embedding = nn.Parameter(torch.randn(1, max_len, embed_dim))
        
        # 2. 1D CNN for local motif detection (kernel size 3 looks at 3-mers)
        self.cnn = nn.Conv1d(in_channels=embed_dim, out_channels=cnn_filters, kernel_size=3, padding=1)
        self.relu = nn.ReLU()
        
        # 3. Transformer Encoder for long range dependencies
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=cnn_filters, 
            nhead=num_heads, 
            dim_feedforward=256, 
            dropout=0.1, 
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=2)
        
        # 4. Output Head (Regression 0.0 to 1.0)
        self.fc1 = nn.Linear(cnn_filters * max_len, 64)
        self.fc2 = nn.Linear(64, 1)
        self.sigmoid = nn.Sigmoid()
        
        # Loss function
        # Using MSE Loss for regression. (Alternatively, BCEWithLogitsLoss if treating as binary high/low activity)
        self.criterion = nn.MSELoss()
        self.lr = lr

    def forward(self, x):
        # x shape: [batch_size, sequence_length]
        
        # Embeddings + Positional info
        x = self.embedding(x) # [batch, seq_len, embed_dim]
        x = x + self.pos_embedding # Broadcasting over batch
        
        # CNN (Requires channel dimension first)
        x = x.transpose(1, 2) # [batch, embed_dim, seq_len]
        x = self.cnn(x)       # [batch, cnn_filters, seq_len]
        x = self.relu(x)
        
        # Transformer (Requires sequence dimension first if batch_first=False, but we use True)
        x = x.transpose(1, 2) # [batch, seq_len, cnn_filters]
        x = self.transformer(x)
        
        # Flatten and predict
        x = x.reshape(x.size(0), -1) # Flatten
        x = self.relu(self.fc1(x))
        x = self.fc2(x)
        
        # Output cleavage probability [0.0, 1.0]
        return self.sigmoid(x).squeeze(-1)

    def training_step(self, batch, batch_idx):
        sequences, scores = batch
        predictions = self(sequences)
        loss = self.criterion(predictions, scores)
        
        self.log('train_loss', loss, prog_bar=True)
        return loss

    def validation_step(self, batch, batch_idx):
        sequences, scores = batch
        predictions = self(sequences)
        loss = self.criterion(predictions, scores)
        
        self.log('val_loss', loss, prog_bar=True)
        return loss

    def configure_optimizers(self):
        # AdamW adds weight decay for regularization
        optimizer = torch.optim.AdamW(self.parameters(), lr=self.lr, weight_decay=1e-4)
        
        # Learning rate scheduler (reduces LR when validation loss plateaus)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=3)
        return {
            "optimizer": optimizer,
            "lr_scheduler": {
                "scheduler": scheduler,
                "monitor": "val_loss",
            },
        }
