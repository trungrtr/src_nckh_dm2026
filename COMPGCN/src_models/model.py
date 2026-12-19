import torch
import torch.nn as nn
from .encoders.hetero_sage import HeteroGraphSAGEEncoder
from .encoders.compgcn import CompGCNEncoder
from .encoders.rgcn import RGCNEncoder
from .decoders.rotate import RotatEDecoder


class CompGCNLinkPredictor(nn.Module):
    def __init__(self, in_channels_dict, hidden_dim, num_layers, edge_types,
                 target_relations, encoder_type="hetero_sage",
                 composition_op="subtraction"):
        """
        End-to-end model for Heterogeneous Link Prediction.
        
        Supports three encoder backends:
            - "hetero_sage": Heterogeneous GraphSAGE (per-relation SAGEConv).
                             Relation embeddings for decoding are separate learnable
                             parameters in this model.
            - "compgcn":     True CompGCN with subtraction composition.
                             Relation embeddings for decoding come from the encoder
                             (jointly learned through composition during message passing).
            - "rgcn":        R-GCN with basis decomposition and explicit
                             self-loop.  Relation embeddings for decoding are
                             separate learnable parameters (like hetero_sage).
        
        Args:
            in_channels_dict (dict): Feature dimensions for each node type.
            hidden_dim (int): Hidden dimension size.
            num_layers (int): Number of GNN layers.
            edge_types (list of tuple): All edge types in the graph for message passing.
            target_relations (list of str): The specific relation names to predict
                                            (e.g., 'TEACHES_SKILL').
            encoder_type (str): "hetero_sage", "compgcn", or "rgcn".
        """
        super().__init__()
        self.encoder_type = encoder_type
        self.target_relations = target_relations
        
        # 1. Encoder
        if encoder_type == "hetero_sage":
            self.encoder = HeteroGraphSAGEEncoder(
                in_channels_dict, hidden_dim, num_layers, edge_types
            )
        elif encoder_type == "compgcn":
            self.encoder = CompGCNEncoder(
                in_channels_dict, hidden_dim, num_layers, edge_types,
                composition_op=composition_op,
            )
        elif encoder_type == "rgcn":
            self.encoder = RGCNEncoder(
                in_channels_dict, hidden_dim, num_layers, edge_types
            )
        else:
            raise ValueError(f"Unknown encoder_type: '{encoder_type}'. "
                             f"Choose 'hetero_sage', 'compgcn', or 'rgcn'.")
        
        # 2. Decoder
        self.decoder = RotatEDecoder(gamma=9.0)
        
        # 3. Relation Embeddings for Decoding
        if encoder_type in ("hetero_sage", "rgcn"):
            # HeteroGraphSAGE and R-GCN have no relation embeddings in
            # the encoder, so we create separate learnable parameters
            # for the decoder.
            self.rel_embeddings = nn.ParameterDict({
                rel_name: nn.Parameter(torch.Tensor(1, hidden_dim))
                for rel_name in target_relations
            })
            for rel_name in target_relations:
                nn.init.xavier_uniform_(self.rel_embeddings[rel_name])
        # For CompGCN, relation embeddings come from encoder.rel_embeddings
        # accessed via encoder.get_relation_embedding(rel_name)
            
    def forward(self, x_dict, edge_index_dict, target_edge_label_index_dict):
        """
        Args:
            x_dict (dict): Node features.
            edge_index_dict (dict): Edge indices for message passing.
            target_edge_label_index_dict (dict): Dictionary mapping target relation triplet 
                                                 to its edge_label_index [2, num_edges]
                                                 
        Returns:
            dict: Dictionary mapping target relation triplet to predicted scores.
        """
        # 1. Encode to get node embeddings
        node_embs = self.encoder(x_dict, edge_index_dict)
        
        # 2. Decode for each target relation
        predictions = {}
        for edge_type, edge_label_index in target_edge_label_index_dict.items():
            src_type, rel_name, dst_type = edge_type
            
            # Extract source and target node embeddings based on edge_label_index
            src_indices = edge_label_index[0]
            dst_indices = edge_label_index[1]
            
            src_emb = node_embs[src_type][src_indices]
            dst_emb = node_embs[dst_type][dst_indices]
            
            # Get relation embedding (source depends on encoder type)
            if self.encoder_type in ("hetero_sage", "rgcn"):
                rel_emb = self.rel_embeddings[rel_name]
            else:  # compgcn
                rel_emb = self.encoder.get_relation_embedding(rel_name)
            
            # Compute RotatE score
            score = self.decoder(src_emb, rel_emb, dst_emb)
            predictions[edge_type] = score
            
        return predictions
