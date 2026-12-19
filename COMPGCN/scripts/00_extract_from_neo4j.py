import os
import sys
import json
import csv
import yaml
from datetime import datetime
from dotenv import load_dotenv

# Add parent dir to path to import src_io
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src_io.neo4j_client import Neo4jClient

def get_node_id_coalesce(alias):
    """Returns a Cypher string to safely extract the business ID from a node."""
    id_props = ["ma_hoc_phan", "skill_uri", "clo_id", "lesson_id", "normalized", "mucTieu_id", "id"]
    props_str = ", ".join([f"{alias}.{p}" for p in id_props])
    return f"COALESCE({props_str})"

def main():
    # Load .env file
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    load_dotenv(env_path)
    
    URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    USER = os.getenv("NEO4J_USER", "neo4j")
    PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
    DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")
    
    print(f"Connecting to Neo4j at {URI}...")
    client = Neo4jClient(URI, USER, PASSWORD, DATABASE)
    
    # Load mapping
    mapping_file = os.path.join(os.path.dirname(__file__), "..", "config", "neo4j_mapping.yaml")
    with open(mapping_file, 'r', encoding='utf-8') as f:
        mapping = yaml.safe_load(f)
        
    # Create snapshot directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    snapshot_dir = os.path.join(os.path.dirname(__file__), "..", "dataset_neo4j", timestamp)
    os.makedirs(snapshot_dir, exist_ok=True)
    
    manifest = {
        "timestamp": timestamp,
        "neo4j_uri": URI,
        "nodes": {},
        "edges": {}
    }
    
    print(f"Extracting data to {snapshot_dir}...\n")
    
    # Extract Nodes
    for label, config in mapping.get('nodes', {}).items():
        filename = config['filename']
        columns = config['columns']
        filepath = os.path.join(snapshot_dir, filename)
        
        print(f"Extracting nodes [{label}] -> {filename}")
        query = f"MATCH (n:{label}) RETURN " + ", ".join([f"n.{c} AS {c}" for c in columns])
        records = client.query(query)
        
        with open(filepath, 'w', encoding='utf-8', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            for row in records:
                clean_row = {k: (v if v is not None else "") for k, v in row.items()}
                writer.writerow(clean_row)
                
        manifest['nodes'][label] = len(records)
        print(f"  -> Extracted {len(records)} {label} nodes.")

    print("\n")
    
    # Extract Edges
    for rel_type, config in mapping.get('edges', {}).items():
        filename = config['filename']
        columns = config['columns']
        filepath = os.path.join(snapshot_dir, filename)
        
        print(f"Extracting edges [{rel_type}] -> {filename}")
        
        cypher_cols = []
        for c in columns:
            if c == 'source_id':
                cypher_cols.append(f"{get_node_id_coalesce('a')} AS source_id")
            elif c == 'target_id':
                cypher_cols.append(f"{get_node_id_coalesce('b')} AS target_id")
            elif c == 'type':
                cypher_cols.append(f"type(r) AS type")
            else:
                cypher_cols.append(f"r.{c} AS {c}")
                
        query = f"MATCH (a)-[r:{rel_type}]->(b) RETURN " + ", ".join(cypher_cols)
        records = client.query(query)
        
        with open(filepath, 'w', encoding='utf-8', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            for row in records:
                clean_row = {k: (v if v is not None else "") for k, v in row.items()}
                writer.writerow(clean_row)
                
        manifest['edges'][rel_type] = len(records)
        print(f"  -> Extracted {len(records)} {rel_type} edges.")

    # Save manifest
    manifest_path = os.path.join(snapshot_dir, "manifest.json")
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
        
    print(f"\nExtraction complete. Snapshot saved to: {snapshot_dir}")
    
    client.close()

if __name__ == "__main__":
    main()
