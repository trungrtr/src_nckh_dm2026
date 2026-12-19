import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn.conv import MessagePassing
from torch_geometric.utils import softmax

class CompGATLayer(MessagePassing):
    def __init__(self, in_channels, out_channels, num_relations, attention_lambda=0.3):
        # We use 'add' aggregation because we apply attention weights inside message()
        super().__init__(aggr='add')
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.num_relations = num_relations
        self.attention_lambda = attention_lambda
        
        # Shared weight matrix for all relations
        self.lin = nn.Linear(in_channels, out_channels)
        self.lin_loop = nn.Linear(in_channels, out_channels)
        
        # Relation embeddings
        self.rel_emb = nn.Embedding(num_relations, in_channels)
        
        # Attention vector
        self.att = nn.Parameter(torch.Tensor(1, 2 * out_channels))
        
        self.reset_parameters()
        
    def reset_parameters(self):
        nn.init.xavier_uniform_(self.lin.weight)
        nn.init.xavier_uniform_(self.lin_loop.weight)
        nn.init.xavier_uniform_(self.rel_emb.weight)
        nn.init.xavier_uniform_(self.att)

    def forward(self, x, edge_index, edge_type, edge_weight=None):
        # Self-loop component
        out = self.lin_loop(x)
        
        # Message passing over neighbors
        msg = self.propagate(edge_index, x=x, edge_type=edge_type, edge_weight=edge_weight)
        
        out = out + msg
        return out

    def message(self, x_i, x_j, edge_type, edge_weight, index, ptr, size_i):
        # 1. Composition (Subtraction op)
        r = self.rel_emb(edge_type) # [E, in_channels]
        comp = x_j - r # [E, in_channels]
        
        # 2. Linear transform
        msg = self.lin(comp) # [E, out_channels]
        
        # Transform x_i for attention calculation
        h_i = self.lin(x_i) # [E, out_channels]
        
        # 3. Attention score
        alpha = torch.cat([h_i, msg], dim=-1) # [E, 2 * out_channels]
        alpha = (alpha * self.att).sum(dim=-1) # [E]
        alpha = F.leaky_relu(alpha, 0.2)
        
        # Add prior edge_weight if provided
        if edge_weight is not None:
            alpha = alpha + self.attention_lambda * edge_weight
            
        alpha = softmax(alpha, index, ptr, size_i)
        
        # 4. Apply attention
        return msg * alpha.view(-1, 1)


class CompGATEncoder(nn.Module):
    """
    CompGAT Encoder với Per-Type Linear Projection.
    
    Nâng cấp từ kiến trúc COMPGCN: mỗi loại node có chiều feature khác nhau 
    (do Multimodal Feature Extraction), nên cần projection riêng biệt cho từng loại
    thay vì shared projection.
    
    Args:
        node_feature_dims: dict {ntype: int} - chiều feature thực tế của mỗi loại node
        hidden_dim: int - chiều ẩn chung sau projection
        out_dim: int - chiều output cuối cùng
        num_relations: int - tổng số loại cạnh
        dropout: float
        attention_lambda: float
    """
    def __init__(self, node_feature_dims, hidden_dim, out_dim, num_relations, 
                 dropout=0.2, attention_lambda=0.3):
        super().__init__()
        self.dropout = dropout
        self.hidden_dim = hidden_dim
        
        # Per-Type Linear Projection: Chiếu mỗi loại node về hidden_dim chung
        # Thay vì self.proj = nn.Linear(in_dim, hidden_dim) dùng chung cho tất cả
        self.projections = nn.ModuleDict()
        for ntype, feat_dim in node_feature_dims.items():
            self.projections[ntype] = nn.Sequential(
                nn.Linear(feat_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout)
            )
        
        # Fallback projection cho các node type không khai báo trước
        self.default_proj = nn.Sequential(
            nn.Linear(384, hidden_dim),  # SBERT dim mặc định
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.layer1 = CompGATLayer(hidden_dim, hidden_dim, num_relations, attention_lambda)
        self.layer2 = CompGATLayer(hidden_dim, out_dim, num_relations, attention_lambda)
        
    def forward(self, x_dict, edge_index_dict, edge_weight_dict=None):
        device = next(self.parameters()).device
        
        # Per-Type Projection: mỗi loại node dùng projection riêng
        h0_dict = {}
        for ntype, x in x_dict.items():
            x = x.to(device)
            if ntype in self.projections:
                h0_dict[ntype] = self.projections[ntype](x)
            else:
                # Nếu node type không có projection riêng, dùng default
                h0_dict[ntype] = self.default_proj(x)
        
        # Flatten graph for homogeneous message passing
        offset = 0
        node_offsets = {}
        for ntype, x in h0_dict.items():
            node_offsets[ntype] = offset
            offset += x.size(0)
            
        num_nodes = offset
        x_all = torch.zeros(num_nodes, self.hidden_dim, device=device)
        for ntype, x in h0_dict.items():
            start = node_offsets[ntype]
            x_all[start:start+x.size(0)] = x
            
        edge_index_all = []
        edge_type_all = []
        edge_weight_all = []
        
        rel_type_to_idx = {k: i for i, k in enumerate(sorted(edge_index_dict.keys()))}
        
        for edge_type_tuple, edge_index in edge_index_dict.items():
            src_type, rel_name, dst_type = edge_type_tuple
            src_offset = node_offsets[src_type]
            dst_offset = node_offsets[dst_type]
            
            global_edge_index = edge_index.to(device).clone()
            global_edge_index[0] += src_offset
            global_edge_index[1] += dst_offset
            
            edge_index_all.append(global_edge_index)
            
            num_edges = edge_index.size(1)
            rel_idx = rel_type_to_idx[edge_type_tuple]
            edge_type_all.append(torch.full((num_edges,), rel_idx, dtype=torch.long, device=device))
            
            if edge_weight_dict is not None and edge_type_tuple in edge_weight_dict:
                edge_weight_all.append(edge_weight_dict[edge_type_tuple].to(device))
            else:
                edge_weight_all.append(torch.ones(num_edges, dtype=torch.float, device=device))
                
        if len(edge_index_all) > 0:
            edge_index_all = torch.cat(edge_index_all, dim=1)
            edge_type_all = torch.cat(edge_type_all, dim=0)
            edge_weight_all = torch.cat(edge_weight_all, dim=0)
        else:
            edge_index_all = torch.empty((2,0), dtype=torch.long, device=device)
            edge_type_all = torch.empty(0, dtype=torch.long, device=device)
            edge_weight_all = torch.empty(0, dtype=torch.float, device=device)
            
        # Layer 1
        h1 = self.layer1(x_all, edge_index_all, edge_type_all, edge_weight_all)
        h1 = F.elu(h1)
        h1 = F.dropout(h1, p=self.dropout, training=self.training)
        
        # Layer 2 with residual
        h2 = self.layer2(h1, edge_index_all, edge_type_all, edge_weight_all)
        h2 = h2 + 0.5 * x_all[:, :h2.size(1)] # Residual connection from h0
        
        # Split back to dict
        out_dict = {}
        for ntype, x in h0_dict.items():
            start = node_offsets[ntype]
            out_dict[ntype] = h2[start:start+x.size(0)]
            
        return out_dict
