import pandas as pd
import numpy as np
import json
import networkx as nx
import os

class DataBuilder:
    def __init__(self, kg_export_path):
        self.kg_export_path = kg_export_path
        self.p_c_k = {}
        self.d_t_k = {}
        self.skill_idf = {}
        self.prerequisite_graph = nx.DiGraph()
        
    def build_p_matrix(self):
        """
        Xây dựng ma trận p(c,k) - xác suất course c dạy/hỗ trợ skill k
        Trọng số: TEACHES > SUPPORTS
        """
        # Load teaches skill
        teaches_path = os.path.join(self.kg_export_path, 'rel_TEACHES_SKILL.csv')
        if os.path.exists(teaches_path):
            df_teaches = pd.read_csv(teaches_path)
            for _, row in df_teaches.iterrows():
                c = str(row['source_id'])
                k = str(row['target_id'])
                conf = float(row.get('validation_confidence', 1.0))
                self.p_c_k[(c, k)] = conf * 1.0  # weight for teaches
                
        # Load supports skill
        supports_path = os.path.join(self.kg_export_path, 'rel_SUPPORTS_SKILL.csv')
        if os.path.exists(supports_path):
            df_supports = pd.read_csv(supports_path)
            for _, row in df_supports.iterrows():
                c = str(row['source_id'])
                k = str(row['target_id'])
                conf = float(row.get('validation_confidence', 1.0))
                # If already exists from teaches, take max
                existing = self.p_c_k.get((c, k), 0.0)
                self.p_c_k[(c, k)] = max(existing, conf * 0.5) # weight for supports
                
        print(f"Built p(c,k) matrix with {len(self.p_c_k)} entries.")
        
    def build_d_matrix(self):
        """
        Xây dựng ma trận d(t,k) - nhu cầu skill k của nghề t
        Tính toán IDF để giảm trọng số các skill quá phổ biến.
        """
        req_path = os.path.join(self.kg_export_path, 'rel_REQUIRES_SKILL.csv')
        if not os.path.exists(req_path):
            print("Missing rel_REQUIRES_SKILL.csv")
            return
            
        df_req = pd.read_csv(req_path)
        
        # Calculate document frequency (DF) for skills
        skill_df = {}
        occupations = set()
        
        for _, row in df_req.iterrows():
            t = str(row['source_id'])
            k = str(row['target_id'])
            occupations.add(t)
            skill_df[k] = skill_df.get(k, set())
            skill_df[k].add(t)
            
        N = len(occupations)
        # Calculate IDF
        for k, occs in skill_df.items():
            df_k = len(occs)
            self.skill_idf[k] = np.log((N + 1) / (df_k + 1)) + 1 # Smoothing
            
        # Build d(t,k)
        for _, row in df_req.iterrows():
            t = str(row['source_id'])
            k = str(row['target_id'])
            rel_type = str(row.get('relationType', 'essential')).lower()
            
            base_weight = 1.0 if rel_type == 'essential' else 0.5
            idf_weight = self.skill_idf.get(k, 1.0)
            
            self.d_t_k[(t, k)] = base_weight * idf_weight
            
        print(f"Built d(t,k) matrix with {len(self.d_t_k)} entries for {N} occupations.")
        
    def build_prerequisite_graph(self):
        """
        Xây dựng đồ thị tiên quyết và phát hiện cycle
        """
        tien_quyet_path = os.path.join(self.kg_export_path, 'rel_TIEN_QUYET.csv')
        if not os.path.exists(tien_quyet_path):
            print("Missing rel_TIEN_QUYET.csv")
            return
            
        df_tq = pd.read_csv(tien_quyet_path)
        for _, row in df_tq.iterrows():
            source = str(row['source_id']) # Môn học trước
            target = str(row['target_id']) # Môn học sau
            self.prerequisite_graph.add_edge(source, target, type='TIEN_QUYET')
            
        # Also add HOC_TRUOC if needed, treat as soft prerequisite
        hoc_truoc_path = os.path.join(self.kg_export_path, 'rel_HOC_TRUOC.csv')
        if os.path.exists(hoc_truoc_path):
            df_ht = pd.read_csv(hoc_truoc_path)
            for _, row in df_ht.iterrows():
                source = str(row['source_id'])
                target = str(row['target_id'])
                self.prerequisite_graph.add_edge(source, target, type='HOC_TRUOC')
                
        # Detect cycles
        cycles = list(nx.simple_cycles(self.prerequisite_graph))
        print(f"Built prerequisite graph with {self.prerequisite_graph.number_of_nodes()} nodes and {self.prerequisite_graph.number_of_edges()} edges.")
        print(f"Detected {len(cycles)} cycles in prerequisite graph.")
        for cycle in cycles:
            print(f"  Cycle: {cycle}")
            
    def export_data(self, output_dir):
        """
        Lưu các ma trận và graph ra file phục vụ Tầng 1 và 2.
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Export p_c_k
        p_list = [{"course_id": c, "skill_uri": k, "p": p} for (c, k), p in self.p_c_k.items()]
        with open(os.path.join(output_dir, 'p_c_k.json'), 'w', encoding='utf-8') as f:
            json.dump(p_list, f, ensure_ascii=False, indent=2)
            
        # Export d_t_k
        d_list = [{"occupation_id": t, "skill_uri": k, "d": d} for (t, k), d in self.d_t_k.items()]
        with open(os.path.join(output_dir, 'd_t_k.json'), 'w', encoding='utf-8') as f:
            json.dump(d_list, f, ensure_ascii=False, indent=2)
            
        print(f"Exported matrices to {output_dir}")

if __name__ == "__main__":
    kg_path = r"d:\NCKH_2026\src\final_kg_export_data"
    out_path = r"d:\NCKH_2026\src\Recommendation_Modules\recommender_module_v3\data\processed"
    builder = DataBuilder(kg_path)
    builder.build_p_matrix()
    builder.build_d_matrix()
    builder.build_prerequisite_graph()
    builder.export_data(out_path)
