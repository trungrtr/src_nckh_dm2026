"""
CompGCN Encoder — True Compositional Graph Convolutional Network.

Implements the CompGCN architecture from:
    Vashishth et al., "Composition-Based Multi-Relational Graph Convolutional
    Networks" (ICLR 2020).

Key difference from Heterogeneous GraphSAGE:
    Instead of learning a separate weight matrix per relation, CompGCN learns
    a single shared weight matrix W and a learnable embedding vector per
    relation. During message passing, entity embeddings are COMPOSED with
    relation embeddings via a composition operator φ before aggregation.

Composition operator defaults to SUBTRACTION and can be selected from
subtraction, addition, multiplication, or circular correlation.

Residual connection: GCNII-style initial residual
    h_final = h0_projected + α · h_after_gcn_layers

    where α is a learnable scalar (per node type), initialized to 0.2.
    h0_projected is the output of the input projection layer (frozen SBERT
    features → hidden_dim), NOT random embeddings.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.utils import scatter

COMPOSITION_OPERATORS = (
    "subtraction",
    "addition",
    "multiplication",
    "circular_correlation",
)


def _edge_type_to_key(edge_type_tuple):
    """Convert a PyG edge type tuple to a valid nn.ParameterDict key.
    
    Example: ("HocPhan", "TEACHES_SKILL", "KyNangESCO") → "HocPhan__TEACHES_SKILL__KyNangESCO"
    """
    return "__".join(edge_type_tuple)


class CompGCNLayer(nn.Module):
    """
    A single CompGCN convolution layer.
    
    Message passing formula:
        h_v^(l+1) = σ( W_self · h_v^(l)  +  W · AGG_{(u,r)∈N(v)} φ(h_u^(l), r_emb)  )
    
    where:
        - W_self: Linear transform for self-loop (identity/skip connection within the layer)
        - W: Shared linear transform for neighbor messages (all relations share this)
        - φ(h_u, r) is selected by composition_op
        - AGG = mean aggregation over all neighbors across all relation types
    """
    
    def __init__(self, hidden_dim, composition_op="subtraction"):
        super().__init__()
        if composition_op not in COMPOSITION_OPERATORS:
            raise ValueError(
                f"Unknown composition operator: {composition_op!r}. "
                f"Choose one of {COMPOSITION_OPERATORS}."
            )
        self.composition_op = composition_op
        self.W = nn.Linear(hidden_dim, hidden_dim, bias=False)
        self.W_self = nn.Linear(hidden_dim, hidden_dim, bias=True)

    def _compose(self, h_src, relation):
        if self.composition_op == "subtraction":
            return h_src - relation
        if self.composition_op == "addition":
            return h_src + relation
        if self.composition_op == "multiplication":
            return h_src * relation
        return torch.fft.irfft(
            torch.conj(torch.fft.rfft(h_src, dim=-1))
            * torch.fft.rfft(relation, dim=-1),
            n=h_src.size(-1),
            dim=-1,
        )
    
    def forward(self, h_dict, edge_index_dict, rel_emb_dict):
        """
        Args:
            h_dict (dict): {node_type: Tensor [num_nodes, hidden_dim]}
            edge_index_dict (dict): {(src_type, rel, dst_type): Tensor [2, num_edges]}
            rel_emb_dict (dict): {edge_type_key: Tensor [hidden_dim]}
        
        Returns:
            dict: Updated node embeddings {node_type: Tensor [num_nodes, hidden_dim]}
        """
        # Accumulate messages per destination node type
        # For each dst node type, collect (composed_messages, dst_indices) from all edge types
        msg_accum = {}   # dst_type → list of (messages, dst_indices)
        
        for edge_type, edge_index in edge_index_dict.items():
            src_type, rel_name, dst_type = edge_type
            key = _edge_type_to_key(edge_type)
            
            if src_type not in h_dict or key not in rel_emb_dict:
                continue
            
            src_indices = edge_index[0]
            dst_indices = edge_index[1]
            
            # 1. Gather source node embeddings
            h_src = h_dict[src_type][src_indices]  # [num_edges, hidden_dim]
            
            # 2. Compose the source embedding with its relation embedding.
            r = rel_emb_dict[key]  # [hidden_dim]
            composed = self._compose(h_src, r.unsqueeze(0))
            
            # 3. Apply shared weight W
            transformed = self.W(composed)  # [num_edges, hidden_dim]
            
            if dst_type not in msg_accum:
                msg_accum[dst_type] = []
            msg_accum[dst_type].append((transformed, dst_indices))
        
        # Aggregate messages and combine with self-loop
        out_dict = {}
        for node_type, h in h_dict.items():
            # Self-loop transform
            h_self = self.W_self(h)  # [num_nodes, hidden_dim]
            
            if node_type in msg_accum:
                num_nodes = h.size(0)
                
                # Concatenate all messages targeting this node type
                all_messages = torch.cat([msg for msg, _ in msg_accum[node_type]], dim=0)
                all_indices = torch.cat([idx for _, idx in msg_accum[node_type]], dim=0)
                
                # Mean aggregation across all relations and neighbors
                agg = scatter(all_messages, all_indices, dim=0, dim_size=num_nodes, reduce='mean')
                
                out_dict[node_type] = h_self + agg
            else:
                # No incoming messages — use self-loop only
                out_dict[node_type] = h_self
        
        return out_dict


class CompGCNEncoder(nn.Module):
    """
    CompGCN Encoder with configurable composition and GCNII-style initial residual.
    
    Architecture overview:
        1. Input projection: Linear(in_features, hidden_dim) per node type
        2. L layers of CompGCN convolution with the selected composition operator
        3. Initial residual: h_final = h0 + α · h_L
    
    The encoder jointly learns:
        - Node embeddings (through message passing)
        - Relation embeddings (used in composition AND available for the decoder)
    
    Args:
        in_channels_dict (dict): {node_type: int} — input feature dimensions.
        hidden_dim (int): Hidden dimension for all embeddings.
        num_layers (int): Number of CompGCN convolution layers.
        edge_types (list of tuple): All edge types including reverse edges.
        composition_op (str): Composition operator used in message passing.
    """
    
    def __init__(
        self,
        in_channels_dict,
        hidden_dim,
        num_layers,
        edge_types,
        composition_op="subtraction",
    ):
        super().__init__()
        if composition_op not in COMPOSITION_OPERATORS:
            raise ValueError(
                f"Unknown composition operator: {composition_op!r}. "
                f"Choose one of {COMPOSITION_OPERATORS}."
            )
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.composition_op = composition_op
        
        # 1. Input Projection: project each node type to hidden_dim
        self.lin_dict = nn.ModuleDict()
        for node_type, in_channels in in_channels_dict.items():
            self.lin_dict[node_type] = nn.Linear(in_channels, hidden_dim)
        
        # 2. Relation Embeddings: one independent embedding per edge type
        #    (includes both forward and reverse relations — NO weight sharing)
        self.rel_embeddings = nn.ParameterDict()
        for edge_type in edge_types:
            key = _edge_type_to_key(edge_type)
            self.rel_embeddings[key] = nn.Parameter(torch.empty(hidden_dim))
        
        # Initialize relation embeddings
        for key in self.rel_embeddings:
            nn.init.xavier_uniform_(self.rel_embeddings[key].unsqueeze(0))
        
        # 3. CompGCN Convolution Layers
        self.convs = nn.ModuleList([
            CompGCNLayer(hidden_dim, composition_op) for _ in range(num_layers)
        ])
        
        # 4. GCNII-style Initial Residual: learnable α per node type
        #    h_final = h0_projected + α · h_after_gcn_layers
        #    α initialized to 0.2 (model learns to adjust)
        node_types = list(in_channels_dict.keys())
        self.alpha = nn.ParameterDict({
            ntype: nn.Parameter(torch.tensor(0.2))
            for ntype in node_types
        })
        
        # 5. Regularization
        self.dropout = nn.Dropout(p=0.3)
    
    def forward(self, x_dict, edge_index_dict):
        """
        Args:
            x_dict (dict): {node_type: Tensor [num_nodes, in_features]}
            edge_index_dict (dict): {(src, rel, dst): Tensor [2, num_edges]}
        
        Returns:
            dict: {node_type: Tensor [num_nodes, hidden_dim]} — learned node embeddings.
        """
        # Step 1: Project all node types to hidden_dim and save as h0
        h0_dict = {}
        h_dict = {}
        for node_type, x in x_dict.items():
            projected = F.relu(self.lin_dict[node_type](x))
            projected = self.dropout(projected)
            h0_dict[node_type] = projected   # Save for residual
            h_dict[node_type] = projected
        
        # Step 2: L layers of CompGCN convolution
        for i, conv in enumerate(self.convs):
            h_dict = conv(h_dict, edge_index_dict, self.rel_embeddings)
            if i < len(self.convs) - 1:
                h_dict = {k: F.relu(v) for k, v in h_dict.items()}
                h_dict = {k: self.dropout(v) for k, v in h_dict.items()}
        
        # Step 3: GCNII-style initial residual
        #   h_final = h0 + α · h_L
        out_dict = {}
        for node_type in h_dict:
            alpha = torch.sigmoid(self.alpha[node_type])  # Constrain α to (0, 1)
            out_dict[node_type] = h0_dict[node_type] + alpha * h_dict[node_type]
        
        return out_dict
    
    def get_alpha_values(self):
        """Return learned α values (after sigmoid) for logging/analysis.
        
        Returns:
            dict: {node_type: float} — learned residual weight per node type.
        """
        return {
            ntype: torch.sigmoid(self.alpha[ntype]).item()
            for ntype in self.alpha
        }
    
    def get_relation_embedding(self, rel_name):
        """Get the learned relation embedding for a specific relation name.
        
        Searches through all edge type keys to find the one matching the
        given relation name (forward direction only, not rev_*).
        
        Args:
            rel_name (str): Relation name, e.g. "TEACHES_SKILL".
        
        Returns:
            Tensor [1, hidden_dim]: The relation embedding vector.
        """
        for key, emb in self.rel_embeddings.items():
            parts = key.split("__")
            if len(parts) == 3 and parts[1] == rel_name:
                return emb.unsqueeze(0)  # [1, hidden_dim]
        raise KeyError(f"Relation '{rel_name}' not found in encoder embeddings.")
