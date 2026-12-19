"""EmbedScorer — đề xuất (R5): v_j = cos(z_j, z_c) trên embedding Module 2 (Mục 5.6).

* Embedding tính offline, chỉ đọc (D7). Center trước khi cosine (giảm anisotropy, S2).
* Điểm đưa về [0,1] bằng (cos + 1) / 2.
* Nếu thư mục embedding có `embedding_meta.json` với `kg_version` khác snapshot -> từ chối chạy.
  Không có meta -> cảnh báo (hoặc từ chối nếu `embedding.strict_version = true`).
"""
from __future__ import annotations

import json
import os
from typing import Dict, Iterable, Optional

import numpy as np

from ..kg_client import KGSnapshot
from ..state import StudentState
from .base import Scorer, cosine_matrix

DEFAULT_EMB_DIR = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "..", "embedding_module", "data", "embeddings"))


class EmbeddingVersionError(RuntimeError):
    pass


class EmbedScorer(Scorer):
    name = "embed"

    def __init__(self, snap: KGSnapshot, config: dict):
        super().__init__(snap, config)
        ecfg = config.get("embedding", {}) or {}
        emb_dir = ecfg.get("dir") or DEFAULT_EMB_DIR
        self.meta = self._check_version(emb_dir, bool(ecfg.get("strict_version", False)))

        hp = np.load(os.path.join(emb_dir, "hocphan_embeddings.npy"))
        nn = np.load(os.path.join(emb_dir, "nghenghiepesco_embeddings.npy"))
        with open(os.path.join(emb_dir, "node_id_map.json"), "r", encoding="utf-8") as f:
            id_map = json.load(f)
        self.hp_idx = {str(k): int(v) for k, v in id_map["HocPhan"].items()}
        self.nn_idx = {str(k): int(v) for k, v in id_map["NgheNghiepESCO"].items()}

        center = bool(ecfg.get("center", True))
        mean = np.vstack([hp, nn]).mean(axis=0, keepdims=True) if center else None
        self.hp = cosine_matrix(hp, center, mean)
        self.nn = cosine_matrix(nn, center, mean)

        missing = sorted(set(snap.courses) - set(self.hp_idx))
        if missing:
            self.warnings.append(f"{len(missing)} học phần không có embedding (unscored với embed).")

    def _check_version(self, emb_dir: str, strict: bool) -> dict:
        path = os.path.join(emb_dir, "embedding_meta.json")
        if not os.path.exists(path):
            msg = "Embedding chưa gắn kg_version/run_id (thiếu embedding_meta.json)."
            if strict:
                raise EmbeddingVersionError(msg)
            self.warnings.append(msg)
            return {}
        with open(path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        if meta.get("kg_version") and meta["kg_version"] != self.snap.kg_version:
            raise EmbeddingVersionError(
                f"kg_version của embedding ({meta['kg_version']}) khác snapshot ({self.snap.kg_version}).")
        return meta

    @property
    def run_id(self) -> str:
        return self.meta.get("run_id", "")

    def score(self, state: StudentState, career: str, courses: Iterable[str]) -> Dict[str, float]:
        if career not in self.nn_idx:
            raise KeyError(f"Nghề {career} không có embedding.")
        zc = self.nn[self.nn_idx[career]]
        out = {}
        for c in courses:
            i = self.hp_idx.get(c)
            if i is not None:
                out[c] = round(float((self.hp[i] @ zc + 1) / 2), 6)
        return out

    def similarity(self, a: str, b: str) -> Optional[float]:
        ia, ib = self.hp_idx.get(a), self.hp_idx.get(b)
        if ia is None or ib is None:
            return None
        return float(self.hp[ia] @ self.hp[ib])
