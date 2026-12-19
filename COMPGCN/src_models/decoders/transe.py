import torch
import torch.nn as nn

class TransEDecoder(nn.Module):
    def __init__(self, gamma=9.0, p_norm=1):
        """
        TransE Decoder.
        Scores triplets using the formula: gamma - ||h + r - t||_p
        
        Args:
            gamma (float): Margin/bias term to shift the scores so that 
                           positive edges > 0 and negative edges < 0 (suitable for BCE loss).
            p_norm (int): The norm to use (1 for L1, 2 for L2). TransE typically uses L1.
        """
        super().__init__()
        self.gamma = nn.Parameter(torch.tensor(gamma))
        self.p_norm = p_norm

    def forward(self, source_emb, rel_emb, target_emb):
        """
        Compute TransE score for the given triplets.
        
        Args:
            source_emb (Tensor): Embeddings of source nodes [batch_size, hidden_dim]
            rel_emb (Tensor): Embeddings of relations [batch_size, hidden_dim] or [1, hidden_dim]
            target_emb (Tensor): Embeddings of target nodes [batch_size, hidden_dim]
            
        Returns:
            scores (Tensor): Predicted scores [batch_size]
        """
        # L1 or L2 distance
        distance = torch.norm(source_emb + rel_emb - target_emb, p=self.p_norm, dim=-1)
        
        # We want higher score for positive edges, so we negate the distance.
        # gamma acts as a margin.
        scores = self.gamma - distance
        return scores
