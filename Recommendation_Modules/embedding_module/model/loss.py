import torch
import torch.nn as nn
import torch.nn.functional as F

class EdgeWeightedInfoNCE(nn.Module):
    def __init__(self, temperature: float = 0.15):
        super().__init__()
        self.temperature = temperature

    def forward(self, course_emb, skill_emb, edge_weights=None):
        course_norm = F.normalize(course_emb, dim=-1)
        skill_norm  = F.normalize(skill_emb,  dim=-1)
        logits = torch.mm(course_norm, skill_norm.t()) / self.temperature
        labels = torch.arange(course_emb.size(0), device=course_emb.device)
        ce_loss = F.cross_entropy(logits, labels, reduction='none')
        if edge_weights is not None:
            return (ce_loss * edge_weights).mean()
        return ce_loss.mean()

class SemiHardTripletLoss(nn.Module):
    def __init__(self, margin: float = 0.8):
        super().__init__()
        self.margin = margin

    def forward(self, anchor, positive, all_negatives, edge_weights=None):
        d_ap = F.pairwise_distance(anchor, positive, p=2)
        d_an_all = torch.cdist(anchor, all_negatives, p=2)

        # Vùng semi-hard: d(a,p) < d(a,n) < d(a,p) + margin
        lower = d_ap.unsqueeze(1)
        upper = (d_ap + self.margin).unsqueeze(1)
        semi_hard_mask = (d_an_all > lower) & (d_an_all < upper)

        losses = []
        for i in range(anchor.size(0)):
            if semi_hard_mask[i].any():
                d_an = d_an_all[i][semi_hard_mask[i]].min()
            else:
                d_an = d_an_all[i].min()  # fallback: hardest negative
            w = edge_weights[i] if edge_weights is not None else 1.0
            losses.append(w * F.relu(d_ap[i] - d_an + self.margin))

        return torch.stack(losses).mean()
