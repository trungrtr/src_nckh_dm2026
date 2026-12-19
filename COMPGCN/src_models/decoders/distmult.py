import torch
import torch.nn as nn

class DistMultDecoder(nn.Module):
    def __init__(self):
        super().__init__()

    def forward(self, source_emb, rel_emb, target_emb):
        """
        Compute DistMult score for the given triplets.
        Formula: sum(source_emb * rel_emb * target_emb) along the feature dimension.
        
        Args:
            source_emb (Tensor): Embeddings of source nodes [batch_size, hidden_dim]
            rel_emb (Tensor): Embeddings of relations [batch_size, hidden_dim] or [1, hidden_dim]
            target_emb (Tensor): Embeddings of target nodes [batch_size, hidden_dim]
            
        Returns:
            scores (Tensor): Predicted scores [batch_size]
        """
        # Element-wise multiplication followed by sum over the hidden dimension
        scores = torch.sum(source_emb * rel_emb * target_emb, dim=-1)
        return scores
