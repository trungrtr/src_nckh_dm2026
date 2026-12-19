import torch
import torch.nn as nn

class RotatEDecoder(nn.Module):
    def __init__(self, gamma=9.0):
        """
        RotatE Decoder.
        Scores triplets using the formula: gamma - ||h \circ r - t||_1
        where h, r, t are complex vectors, and r is a phase vector e^{i\theta}.
        
        Args:
            gamma (float): Margin/bias term to shift the scores so that 
                           positive edges > 0 and negative edges < 0.
        """
        super().__init__()
        self.gamma = nn.Parameter(torch.tensor(gamma))

    def forward(self, source_emb, rel_emb, target_emb):
        """
        Compute RotatE score for the given triplets.
        Since the embeddings are real vectors of size D, we treat them as 
        complex vectors of size D/2 by splitting them in half.
        
        Args:
            source_emb (Tensor): Embeddings of source nodes [..., hidden_dim]
            rel_emb (Tensor): Embeddings of relations [..., hidden_dim]
            target_emb (Tensor): Embeddings of target nodes [..., hidden_dim]
            
        Returns:
            scores (Tensor): Predicted scores
        """
        # Split source and target into real and imaginary parts
        re_s, im_s = torch.chunk(source_emb, 2, dim=-1)
        re_t, im_t = torch.chunk(target_emb, 2, dim=-1)
        
        # For relations, we only need D/2 phases. We take the first half.
        half_dim = rel_emb.size(-1) // 2
        theta = rel_emb[..., :half_dim]
        
        re_r = torch.cos(theta)
        im_r = torch.sin(theta)
        
        # Complex multiplication: h * r
        # (re_s + i im_s) * (re_r + i im_r) = (re_s*re_r - im_s*im_r) + i (re_s*im_r + im_s*re_r)
        re_hr = re_s * re_r - im_s * im_r
        im_hr = re_s * im_r + im_s * re_r
        
        # Distance: ||h*r - t||
        re_diff = re_hr - re_t
        im_diff = im_hr - im_t
        
        # L1 norm of the complex difference (sum of abs of real and imag parts)
        # We sum over the feature dimension.
        distance = torch.sum(torch.abs(re_diff), dim=-1) + torch.sum(torch.abs(im_diff), dim=-1)
        
        scores = self.gamma - distance
        return scores
