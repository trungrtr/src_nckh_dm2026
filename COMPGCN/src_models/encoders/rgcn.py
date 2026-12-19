"""
R-GCN Encoder — Relational Graph Convolutional Network.

Re-implements the R-GCN architecture from:
    Schlichtkrull et al., "Modeling Relational Data with Graph
    Convolutional Networks" (ESWS 2018).

Uses ``torch_geometric.nn.RGCNConv`` with basis decomposition
(``num_bases``) for parameter efficiency.

Key architectural details faithful to the original paper:
    - **Basis decomposition**: W_r = Σ_b a_{rb} · V_b  (handled internally
      by RGCNConv via the ``num_bases`` argument).
    - **Forward / backward W riêng**: Each edge type (including reverse
      edges from ``T.ToUndirected()``) gets its own relation index, so
      forward and backward relations learn independent weight
      contributions through their own basis coefficients a_{rb}.
    - **Explicit self-loop**: A dedicated ``W_self`` linear transform per
      layer adds the node's own representation, separate from the
      neighbor aggregation.  RGCNConv's built-in ``root_weight`` is
      disabled to avoid double self-loops.

Differences from the TF 1.x reference implementation:
    - **Input features**: Uses shared feature-based input (SBERT +
      categorical + numeric → Linear projection) instead of the original
      one-hot / lookup-table entity embeddings.  This keeps the
      comparison fair: the only variable across encoders is the message-
      passing formula, not the initialisation scheme.
    - **Relation embeddings for decoder**: RGCNEncoder does NOT produce
      relation embeddings during message passing (unlike CompGCN).
      Relation embeddings for the DistMult decoder are created as
      separate learnable parameters in the model wrapper, identical to
      the ``hetero_sage`` branch.

Reference architecture analysis:
    COMPGCN/reference_repos/R_GCN_original/architecture_report.md
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import RGCNConv


class RGCNEncoder(nn.Module):
    """
    R-GCN Encoder with basis decomposition and explicit self-loop.

    Converts PyG HeteroData (per-type node features + per-type edge
    indices) into a flat homogeneous representation, runs L layers of
    RGCNConv, then unflattens back to per-type node embeddings.

    Args:
        in_channels_dict (dict): {node_type: int} — input feature dims.
        hidden_dim (int): Hidden dimension for all embeddings.
        num_layers (int): Number of R-GCN convolution layers.
        edge_types (list of tuple): All edge types incl. reverse edges.
        num_bases (int): Number of basis matrices for decomposition.
            Defaults to 4 (suitable for ≤ 20 relation types).
    """

    def __init__(self, in_channels_dict, hidden_dim, num_layers,
                 edge_types, num_bases=4):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # Deterministic, sorted ordering of node types for flatten / unflatten
        self.node_types = sorted(in_channels_dict.keys())

        # 1. Input Projection: project each node type to hidden_dim
        #    (identical to HeteroGraphSAGEEncoder and CompGCNEncoder)
        self.lin_dict = nn.ModuleDict()
        for node_type, in_channels in in_channels_dict.items():
            self.lin_dict[node_type] = nn.Linear(in_channels, hidden_dim)

        # 2. Edge-type → relation-index mapping
        #    Each heterogeneous edge type gets a unique integer index.
        #    Forward and reverse edges automatically get different indices
        #    because they are distinct tuples in ``edge_types``.
        self.edge_type_to_idx = {}
        for idx, et in enumerate(edge_types):
            self.edge_type_to_idx[et] = idx
        num_relations = len(edge_types)

        # Clamp num_bases to not exceed num_relations
        num_bases = min(num_bases, num_relations)

        # 3. R-GCN Convolution Layers
        #    root_weight=False because we add an explicit W_self below.
        self.convs = nn.ModuleList()
        for _ in range(num_layers):
            self.convs.append(
                RGCNConv(
                    in_channels=hidden_dim,
                    out_channels=hidden_dim,
                    num_relations=num_relations,
                    num_bases=num_bases,
                    aggr='mean',
                    root_weight=False,   # We handle self-loop explicitly
                    bias=False,          # Bias handled in W_self
                )
            )

        # 4. Explicit Self-Loop transform — one per layer
        #    h_out = W_self(h_prev) + RGCNConv_neighbor(h_prev)
        self.self_loops = nn.ModuleList()
        for _ in range(num_layers):
            self.self_loops.append(
                nn.Linear(hidden_dim, hidden_dim, bias=True)
            )

        # 5. Regularization
        self.dropout = nn.Dropout(p=0.3)

    # ------------------------------------------------------------------
    # Flatten / Unflatten helpers
    # ------------------------------------------------------------------

    def _flatten(self, h_dict):
        """Concatenate per-type node tensors into a single tensor.

        Returns:
            x_flat (Tensor): [total_nodes, hidden_dim]
            slices (dict): {node_type: (start, end)} index ranges
        """
        tensors = []
        slices = {}
        offset = 0
        for ntype in self.node_types:
            t = h_dict[ntype]
            n = t.size(0)
            slices[ntype] = (offset, offset + n)
            tensors.append(t)
            offset += n
        return torch.cat(tensors, dim=0), slices

    def _unflatten(self, x_flat, slices):
        """Split flat tensor back into per-type dict."""
        return {
            ntype: x_flat[s:e]
            for ntype, (s, e) in slices.items()
        }

    def _build_homo_edge_index(self, edge_index_dict, slices, device):
        """Convert heterogeneous edge indices to homogeneous format.

        Applies node-type offsets so that all node indices live in the
        same flat namespace, and creates the accompanying edge_type
        tensor (one int per edge).

        Returns:
            edge_index (Tensor): [2, total_edges]
            edge_type  (Tensor): [total_edges]
        """
        edge_indices = []
        edge_types = []

        for et, ei in edge_index_dict.items():
            if et not in self.edge_type_to_idx:
                continue

            src_type, _, dst_type = et
            src_offset = slices[src_type][0]
            dst_offset = slices[dst_type][0]

            shifted = ei.clone()
            shifted[0] += src_offset
            shifted[1] += dst_offset
            edge_indices.append(shifted)

            rel_idx = self.edge_type_to_idx[et]
            edge_types.append(
                torch.full((ei.size(1),), rel_idx, dtype=torch.long,
                           device=device)
            )

        edge_index = torch.cat(edge_indices, dim=1)
        edge_type = torch.cat(edge_types, dim=0)
        return edge_index, edge_type

    # ------------------------------------------------------------------
    # Forward
    # ------------------------------------------------------------------

    def forward(self, x_dict, edge_index_dict):
        """
        Args:
            x_dict (dict): {node_type: Tensor [num_nodes, in_features]}
            edge_index_dict (dict): {(src, rel, dst): Tensor [2, num_edges]}

        Returns:
            dict: {node_type: Tensor [num_nodes, hidden_dim]}
        """
        device = next(iter(x_dict.values())).device

        # Step 1: Project all node types to hidden_dim
        h_dict = {}
        for ntype, x in x_dict.items():
            h_dict[ntype] = F.relu(self.lin_dict[ntype](x))
            h_dict[ntype] = self.dropout(h_dict[ntype])

        # Step 2: Flatten to homogeneous graph
        h_flat, slices = self._flatten(h_dict)

        # Step 3: Build homogeneous edge_index + edge_type (once)
        edge_index, edge_type = self._build_homo_edge_index(
            edge_index_dict, slices, device
        )

        # Step 4: L layers of R-GCN convolution + self-loop
        for conv, self_loop in zip(self.convs, self.self_loops):
            # Neighbor aggregation via RGCNConv (no root_weight)
            h_neigh = conv(h_flat, edge_index, edge_type)

            # Explicit self-loop
            h_self = self_loop(h_flat)

            # Combine
            h_flat = h_self + h_neigh
            h_flat = F.relu(h_flat)
            h_flat = self.dropout(h_flat)

        # Step 5: Unflatten back to per-type dict
        out_dict = self._unflatten(h_flat, slices)
        return out_dict
