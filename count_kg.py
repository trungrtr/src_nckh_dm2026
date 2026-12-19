import pandas as pd
import glob
import os
import torch
import torch_geometric
from torch_geometric.data import HeteroData

# 1. Count RAW nodes and edges from final_kg_export_data
path = 'd:/NCKH_2026/src/final_kg_export_data'
raw_nodes = 0
for f in glob.glob(path + '/*.csv'):
    if 'rel_' not in os.path.basename(f):
        df = pd.read_csv(f)
        raw_nodes += len(df)
        print(f'Raw Nodes from {os.path.basename(f)}: {len(df)}')

raw_edges = 0
for f in glob.glob(path + '/rel_*.csv'):
    df = pd.read_csv(f)
    raw_edges += len(df)
    print(f'Raw Edges from {os.path.basename(f)}: {len(df)}')

print(f'\nTOTAL RAW NODES: {raw_nodes}')
print(f'TOTAL RAW EDGES (TRIPLES): {raw_edges}')

# 2. Count Processed nodes and edges from COMPGCN PyG object
torch.serialization.add_safe_globals([HeteroData])
d = torch.load('d:/NCKH_2026/src/COMPGCN/data_processed/04_graph/hetero_graph.pt', weights_only=False)
pyg_nodes = sum(d[n].num_nodes for n in d.node_types)
pyg_edges = sum(d[e].num_edges for e in d.edge_types)
print(f'\nTOTAL PYG NODES: {pyg_nodes}')
print(f'TOTAL PYG EDGES: {pyg_edges}')
