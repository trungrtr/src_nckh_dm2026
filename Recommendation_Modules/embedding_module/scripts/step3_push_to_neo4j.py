import os
import json
import torch
import yaml
from neo4j import GraphDatabase

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

class Neo4jPusher:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def push_embeddings(self, node_type, data_batch):
        """
        Updates the nodes of a specific type with their embeddings in batches.
        data_batch is a list of dicts: [{'id': 'node_id', 'vector': [...]}, ...]
        """
        # Determine the id field based on node type
        id_field_map = {
            "HocPhan": "ma_hoc_phan",
            "KyNangESCO": "skill_uri",
            "NgheNghiepESCO": "occupation_uri",
            "CLO": "clo_id",
            "MucTieuHocPhan": "mucTieu_id",
            "Bai": "lesson_id",
            "ConceptTag": "normalized"
        }
        
        id_field = id_field_map.get(node_type, "id")
        
        query = f"""
        UNWIND $batch AS row
        MATCH (n:{node_type} {{{id_field}: row.id}})
        SET n.compgat_embedding = row.vector
        """
        
        with self.driver.session() as session:
            session.execute_write(self._execute_batch, query, data_batch)
            
    @staticmethod
    def _execute_batch(tx, query, batch):
        tx.run(query, batch=batch)

def main():
    config = load_config()
    embeddings_dir = config['data']['embeddings_dir']
    
    # Check if Neo4j config exists, otherwise use defaults
    neo4j_conf = config.get('neo4j', {
        'uri': 'bolt://localhost:7687',
        'user': 'neo4j',
        'password': 'password'
    })
    
    mapping_path = os.path.join(embeddings_dir, "node_id_map.json")
    emb_path = os.path.join(embeddings_dir, "final_node_embeddings.pt")
    
    if not os.path.exists(mapping_path) or not os.path.exists(emb_path):
        print("Missing node mappings or embeddings. Please run step1 and step2 first.")
        return
        
    print("Loading embeddings and mappings...")
    id_mappings = json.load(open(mapping_path, "r", encoding="utf-8"))
    embeddings_dict = torch.load(emb_path, map_location="cpu", weights_only=False)
    
    print(f"Connecting to Neo4j at {neo4j_conf['uri']}...")
    pusher = Neo4jPusher(neo4j_conf['uri'], neo4j_conf['user'], neo4j_conf['password'])
    
    batch_size = 500
    
    try:
        for node_type, mapping in id_mappings.items():
            if node_type not in embeddings_dict:
                continue
                
            print(f"\nPushing embeddings for {node_type}...")
            # embedding matrix
            emb_tensor = embeddings_dict[node_type]
            
            # create reverse mapping: index -> original_id
            inv_map = {idx: orig_id for orig_id, idx in mapping.items()}
            
            data_batch = []
            total = len(mapping)
            
            for idx in range(total):
                orig_id = inv_map.get(idx)
                if orig_id is None:
                    continue
                
                # convert tensor to python list of floats
                vector = emb_tensor[idx].tolist()
                
                data_batch.append({
                    "id": orig_id,
                    "vector": vector
                })
                
                if len(data_batch) >= batch_size:
                    pusher.push_embeddings(node_type, data_batch)
                    data_batch = []
                    
            if data_batch:
                pusher.push_embeddings(node_type, data_batch)
                
            print(f"Successfully updated {total} {node_type} nodes with compgat_embedding.")
            
    finally:
        pusher.close()
        print("\nFinished pushing embeddings to Neo4j!")

if __name__ == "__main__":
    main()
