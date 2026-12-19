import sys
import logging
from typing import Dict, List, Any
import pandas as pd

from core.models import KyNangESCONode, NgheNghiepESCONode, Relationship
from .base import BaseExtractor
from core.config import ESCO_ZIP_PATH, ESCO_ROLES_CSV, BASE_DIR

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from esco_extractor import ESCOExtractor
except ImportError:
    ESCOExtractor = None

logger = logging.getLogger(__name__)

class GD2EscoExtractor(BaseExtractor):
    def __init__(self):
        self.nodes = {
            "KyNangESCO": [],
            "NgheNghiepESCO": []
        }
        self.relationships = {
            "REQUIRES_ESSENTIAL": [],
            "REQUIRES_OPTIONAL": []
        }
        
    def extract_nodes(self) -> Dict[str, List[Any]]:
        return self.nodes

    def extract_relationships(self) -> Dict[str, List[Relationship]]:
        return self.relationships

    def run(self):
        from core.config import ESCO_SKILLS_CSV, BASE_DIR
        import pandas as pd
        
        def parse_list(val):
            if not val:
                return []
            return [v.strip() for v in str(val).split('\n') if v.strip()]
            
        def parse_scheme(val):
            if not val:
                return []
            return [v.strip().rstrip(',') for v in str(val).split('\n') if v.strip()]

        if ESCO_SKILLS_CSV.exists():
            df_skills = pd.read_csv(ESCO_SKILLS_CSV, dtype=str).fillna("")
            for _, row in df_skills.iterrows():
                self.nodes["KyNangESCO"].append(
                    KyNangESCONode(
                        skill_uri=str(row.get("conceptUri", "")),
                        concept_type=str(row.get("conceptType", "")),
                        skill_type=str(row.get("skillType", "")),
                        reuse_level=str(row.get("reuseLevel", "")),
                        preferred_label=str(row.get("preferredLabel", "")),
                        alternative_labels=parse_list(row.get("altLabels", "")),
                        hidden_labels=parse_list(row.get("hiddenLabels", "")),
                        status=str(row.get("status", "")),
                        modified_date=str(row.get("modifiedDate", "")),
                        in_scheme=parse_scheme(row.get("inScheme", "")),
                        description=str(row.get("description", "")),
                        uniskill_domain=str(row.get("uniskill_domain", "")),
                        domain_reason=str(row.get("domain_reason", ""))
                    )
                )
            logger.info(f"Loaded {len(self.nodes['KyNangESCO'])} ESCO skills from CSV.")
        else:
            logger.error(f"ESCO skills CSV not found: {ESCO_SKILLS_CSV}")

        esco_occupations_csv = BASE_DIR / "data/intermediate/esco_data" / "occupations.csv"
        if esco_occupations_csv.exists():
            df_occ = pd.read_csv(esco_occupations_csv, dtype=str).fillna("")
            for _, row in df_occ.iterrows():
                self.nodes["NgheNghiepESCO"].append(
                    NgheNghiepESCONode(
                        occupation_uri=str(row.get("conceptUri", "")),
                        concept_type=str(row.get("conceptType", "")),
                        isco_group=str(row.get("iscoGroup", "")),
                        preferred_label=str(row.get("preferredLabel", "")),
                        job_title_vi=str(row.get("job_title_vi", "")),
                        alternative_labels=parse_list(row.get("altLabels", "")),
                        hidden_labels=parse_list(row.get("hiddenLabels", "")),
                        status=str(row.get("status", "")),
                        modified_date=str(row.get("modifiedDate", "")),
                        regulated_profession_note=str(row.get("regulatedProfessionNote", "")),
                        in_scheme=parse_scheme(row.get("inScheme", "")),
                        description=str(row.get("description", "")),
                        code=str(row.get("code", "")),
                        nace_code=str(row.get("naceCode", ""))
                    )
                )
            logger.info(f"Loaded {len(self.nodes['NgheNghiepESCO'])} ESCO occupations from CSV.")
            
        esco_relations_csv = BASE_DIR / "data/intermediate/esco_data" / "relations.csv"
        if esco_relations_csv.exists():
            df_rel = pd.read_csv(esco_relations_csv, dtype=str).fillna("")
            for _, row in df_rel.iterrows():
                rel_type_val = str(row.get("relationType", "")).strip().lower()
                if rel_type_val == "essential":
                    kg_rel_type = "REQUIRES_ESSENTIAL"
                elif rel_type_val == "optional":
                    kg_rel_type = "REQUIRES_OPTIONAL"
                else:
                    # Giá trị không xác định — bỏ qua và log cảnh báo
                    logger.warning(f"Unknown relationType={rel_type_val!r} for occupation={row.get('occupationUri','')!r}. Skipped.")
                    continue
                self.relationships[kg_rel_type].append(
                    Relationship(
                        source_id=str(row.get("occupationUri", "")),
                        target_id=str(row.get("skillUri", "")),
                        type=kg_rel_type,
                        properties={
                            "skillType": str(row.get("skillType", ""))
                        }
                    )
                )
            n_ess = len(self.relationships["REQUIRES_ESSENTIAL"])
            n_opt = len(self.relationships["REQUIRES_OPTIONAL"])
            logger.info(f"Loaded {n_ess} REQUIRES_ESSENTIAL + {n_opt} REQUIRES_OPTIONAL relationships.")
