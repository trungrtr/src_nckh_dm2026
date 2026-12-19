"""
Bước 0: Dịch bất đồng bộ toàn bộ dữ liệu ESCO (KyNangESCO, NgheNghiepESCO) & ConceptTag
sang Tiếng Việt chuyên ngành CNTT/HTTT bằng Gemini API (xoay vòng đa khóa, lưu cache đĩa),
đồng thời xuất toàn bộ bộ dữ liệu `dataset_vi/` và cấu hình `config/neo4j_mapping_vi.yaml`
với 100% thực thể, quan hệ, thuộc tính và giá trị phân loại bằng Tiếng Việt.
"""

import ast
import asyncio
import json
import os
import re
import sys
import time
import unicodedata
from typing import Dict, List, Any

import httpx
import pandas as pd

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COMPGCN_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SCRIPT_DIR)

from schema_vi import (
    ENTITY_EN_TO_VI,
    RELATION_EN_TO_VI,
    LOAI_HOC_PHAN_MAP,
    LOAI_MUC_TIEU_MAP,
    LOAI_KHAI_NIEM_TAG_MAP,
    ESCO_CONCEPT_TYPE_MAP,
    ESCO_SKILL_TYPE_MAP,
    ESCO_REUSE_LEVEL_MAP,
    ESCO_STATUS_MAP,
    ESCO_DOMAIN_MAP,
    VAI_TRO_KHAI_NIEM_MAP,
    NGUON_QUY_TRINH_MAP,
    MUC_DO_THIET_YEU_MAP,
    MUC_DO_CDR_MAP,
    localize_pi_so,
)

DATASET_EN_DIR = os.path.join(COMPGCN_DIR, "dataset")
RAW_DATA_EN_DIR = os.path.join(COMPGCN_DIR, "raw_data")
DATASET_VI_DIR = os.path.join(COMPGCN_DIR, "dataset_vi")
CACHE_DIR = os.path.join(COMPGCN_DIR, "cache_translation_vi")
CONFIG_VI_PATH = os.path.join(COMPGCN_DIR, "config", "neo4j_mapping_vi.yaml")

GEMINI_MODEL = "gemini-3.1-flash-lite"


def load_gemini_keys() -> List[str]:
    """Đọc danh sách khóa Gemini API từ các tệp .env trong dự án (không in giá trị khóa)."""
    env_candidates = [
        os.path.join(COMPGCN_DIR, ".env"),
        os.path.abspath(os.path.join(COMPGCN_DIR, "..", "httt_specialized_mapping", ".env")),
        os.path.abspath(os.path.join(COMPGCN_DIR, "..", "extract_and_mapping_skill", ".env")),
        os.path.abspath(os.path.join(COMPGCN_DIR, "..", "pipeline-data-v2", ".env")),
        os.path.abspath(os.path.join(COMPGCN_DIR, "..", "Recommendation_Modules", ".env")),
    ]
    keys: List[str] = []
    for ep in env_candidates:
        if os.path.exists(ep):
            with open(ep, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if ("GEMINI_API_KEY" in k or k == "GOOGLE_API_KEY") and len(v) > 20 and v not in keys:
                        keys.append(v)
    if not keys:
        raise RuntimeError("Không tìm thấy khóa GEMINI_API_KEY hợp lệ trong các tệp .env!")
    return keys


def parse_label_field(val: Any) -> List[str]:
    """Tách trường alternative_labels / hidden_labels (có thể là list string, ';'-separated, hoặc đơn lẻ)."""
    if val is None or pd.isna(val):
        return []
    s = str(val).strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        try:
            parsed = ast.literal_eval(s)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except Exception:
            pass
    if ";" in s:
        return [x.strip() for x in s.split(";") if x.strip()]
    return [s]


def format_labels_vi(items: List[str]) -> str:
    """Chuẩn hóa danh sách nhãn tiếng Việt thành chuỗi phân tách rõ ràng bằng '; '."""
    cleaned = [unicodedata.normalize("NFC", str(x).strip()) for x in items if str(x).strip()]
    return "; ".join(cleaned)


def load_json_cache(path: str) -> Dict[str, Any]:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json_cache(path: str, data: Dict[str, Any]) -> None:
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


async def call_gemini_json(
    client: httpx.AsyncClient,
    prompt: str,
    api_keys: List[str],
    key_cursor: List[int],
    max_retries: int = 6,
) -> Any:
    """Gọi Gemini REST API với xoay vòng khóa tự động và retry backoff."""
    last_err = None
    for attempt in range(max_retries):
        key_idx = key_cursor[0] % len(api_keys)
        key_cursor[0] += 1
        key = api_keys[key_idx]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = await client.post(url, json=payload, timeout=90.0)
            if resp.status_code == 200:
                body = resp.json()
                text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                # Xử lý trường hợp bọc markdown fence nếu có
                if text.startswith("```"):
                    text = re.sub(r"^```(?:json)?\s*", "", text)
                    text = re.sub(r"\s*```$", "", text)
                return json.loads(text)
            elif resp.status_code in (429, 500, 502, 503, 504):
                last_err = f"HTTP {resp.status_code}: {resp.text[:180]}"
                await asyncio.sleep(1.5 * (attempt + 1))
            else:
                last_err = f"HTTP {resp.status_code}: {resp.text[:180]}"
                await asyncio.sleep(1.0)
        except Exception as e:
            last_err = str(e)
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Gemini call failed after {max_retries} attempts. Last error: {last_err}")


async def translate_esco_skills(df_esco: pd.DataFrame, api_keys: List[str]) -> Dict[str, Dict[str, Any]]:
    """Dịch toàn bộ 692 thực thể KyNangESCO sang tiếng Việt học thuật ngành CNTT/HTTT."""
    cache_path = os.path.join(CACHE_DIR, "esco_skills_vi_cache.json")
    cache = load_json_cache(cache_path)
    cache_lock = asyncio.Lock()

    pending_rows = []
    for _, row in df_esco.iterrows():
        uri = str(row["skill_uri"]).strip()
        if uri not in cache or not cache[uri].get("ten_ky_nang") or not cache[uri].get("mo_ta"):
            pending_rows.append({
                "uri": uri,
                "preferred_label": str(row["preferred_label"]) if not pd.isna(row["preferred_label"]) else "",
                "description": str(row["description"]) if not pd.isna(row["description"]) else "",
                "alternative_labels": parse_label_field(row.get("alternative_labels")),
                "hidden_labels": parse_label_field(row.get("hidden_labels")),
            })

    print(f"[KyNangESCO] Đã có trong cache: {len(cache)}/{len(df_esco)} | Cần dịch mới: {len(pending_rows)}")
    if not pending_rows:
        return cache

    batch_size = 10
    batches = [pending_rows[i:i + batch_size] for i in range(0, len(pending_rows), batch_size)]
    sem = asyncio.Semaphore(min(len(api_keys), 7))
    key_cursor = [0]
    completed_batches = [0]
    t0 = time.time()

    async with httpx.AsyncClient() as client:
        async def process_batch(batch_idx: int, batch_items: List[Dict[str, Any]]):
            async with sem:
                input_payload = [
                    {
                        "id": idx,
                        "preferred_label": item["preferred_label"],
                        "description": item["description"],
                        "alternative_labels": item["alternative_labels"],
                        "hidden_labels": item["hidden_labels"],
                    }
                    for idx, item in enumerate(batch_items)
                ]
                prompt = (
                    "Bạn là chuyên gia xây dựng chương trình đào tạo đại học ngành Công nghệ Thông tin và Hệ thống Thông tin tại Việt Nam.\n"
                    "Nhiệm vụ: Dịch chính xác danh sách kỹ năng/kiến thức chuẩn châu Âu ESCO sau từ tiếng Anh sang tiếng Việt học thuật chuẩn ngành CNTT/HTTT.\n"
                    "Quy tắc bắt buộc:\n"
                    "1. Dịch đầy đủ, chính xác, tự nhiên theo đúng thuật ngữ chuyên ngành CNTT/HTTT trong đề cương đại học Việt Nam.\n"
                    "2. Giữ nguyên tên riêng công nghệ, ngôn ngữ lập trình, công cụ, giao thức, từ viết tắt chuẩn quốc tế (ví dụ: Python, Haskell, SQL, .NET, REST API, UML, ERP, KDevelop, Maltego, Erlang, TCP/IP), nhưng PHẢI dịch toàn bộ phần danh từ chung, động từ và câu mô tả xung quanh sang tiếng Việt.\n"
                    "3. Nếu tên kỹ năng chỉ là một tên riêng công cụ/ngôn ngữ (ví dụ: 'Haskell', 'Erlang', 'KDevelop'), hãy giữ tên riêng đó hoặc bổ sung rõ nghĩa tiếng Việt nếu cần, đồng thời dịch toàn bộ description, alternative_labels và hidden_labels sang tiếng Việt.\n"
                    "4. Trả về JSON dạng mảng các object với cấu trúc CHÍNH XÁC:\n"
                    '[{"id": 0, "ten_ky_nang": "...", "mo_ta": "...", "ten_thay_the": ["..."], "ten_an": ["..."]}]\n'
                    "Không bỏ sót bất kỳ phần tử nào. Nếu alternative_labels hoặc hidden_labels rỗng thì trả về mảng rỗng [].\n\n"
                    f"Dữ liệu đầu vào:\n{json.dumps(input_payload, ensure_ascii=False)}"
                )
                by_id = {}
                for b_try in range(4):
                    result = await call_gemini_json(client, prompt, api_keys, key_cursor)
                    if isinstance(result, dict):
                        for v in result.values():
                            if isinstance(v, list):
                                result = v
                                break
                    if isinstance(result, list):
                        cand = {int(obj["id"]): obj for obj in result if isinstance(obj, dict) and "id" in obj}
                        if all(
                            i in cand
                            and str(cand[i].get("ten_ky_nang", "")).strip()
                            and str(cand[i].get("mo_ta", "")).strip()
                            for i in range(len(batch_items))
                        ):
                            by_id = cand
                            break
                    await asyncio.sleep(1.5 * (b_try + 1))
                if not by_id:
                    raise ValueError(f"Batch {batch_idx}: Không thu được đủ bản dịch ESCO sau 4 lần thử")

                async with cache_lock:
                    for idx, item in enumerate(batch_items):
                        tr = by_id.get(idx)
                        if not tr or not str(tr.get("ten_ky_nang", "")).strip() or not str(tr.get("mo_ta", "")).strip():
                            raise ValueError(f"Batch {batch_idx}: Thiếu bản dịch hợp lệ cho phần tử id={idx}")
                        cache[item["uri"]] = {
                            "ten_ky_nang": unicodedata.normalize("NFC", str(tr["ten_ky_nang"]).strip()),
                            "mo_ta": unicodedata.normalize("NFC", str(tr["mo_ta"]).strip()),
                            "ten_thay_the": [
                                unicodedata.normalize("NFC", str(x).strip())
                                for x in (tr.get("ten_thay_the") or [])
                                if str(x).strip()
                            ],
                            "ten_an": [
                                unicodedata.normalize("NFC", str(x).strip())
                                for x in (tr.get("ten_an") or [])
                                if str(x).strip()
                            ],
                        }
                    save_json_cache(cache_path, cache)
                    completed_batches[0] += 1
                    if completed_batches[0] % 5 == 0 or completed_batches[0] == len(batches):
                        elapsed = time.time() - t0
                        print(f"  [KyNangESCO] Hoàn thành {completed_batches[0]}/{len(batches)} batches ({len(cache)}/{len(df_esco)} kỹ năng) - {elapsed:.1f}s")

        await asyncio.gather(*(process_batch(i, b) for i, b in enumerate(batches)))

    return cache


async def translate_esco_occupations(df_occ: pd.DataFrame, api_keys: List[str]) -> Dict[str, Dict[str, Any]]:
    """Dịch toàn bộ 30 nghề nghiệp NgheNghiepESCO sang tiếng Việt."""
    cache_path = os.path.join(CACHE_DIR, "esco_occupations_vi_cache.json")
    cache = load_json_cache(cache_path)
    cache_lock = asyncio.Lock()

    pending_rows = []
    for _, row in df_occ.iterrows():
        uri = str(row["occupation_uri"]).strip()
        if uri not in cache or not cache[uri].get("ten_nghe_nghiep") or not cache[uri].get("mo_ta"):
            pending_rows.append({
                "uri": uri,
                "preferred_label": str(row["preferred_label"]) if not pd.isna(row["preferred_label"]) else "",
                "job_title_vi": str(row["job_title_vi"]) if "job_title_vi" in row and not pd.isna(row["job_title_vi"]) else "",
                "description": str(row["description"]) if not pd.isna(row["description"]) else "",
                "alternative_labels": parse_label_field(row.get("alternative_labels")),
                "hidden_labels": parse_label_field(row.get("hidden_labels")),
            })

    print(f"[NgheNghiepESCO] Đã có trong cache: {len(cache)}/{len(df_occ)} | Cần dịch mới: {len(pending_rows)}")
    if not pending_rows:
        return cache

    batch_size = 10
    batches = [pending_rows[i:i + batch_size] for i in range(0, len(pending_rows), batch_size)]
    sem = asyncio.Semaphore(min(len(api_keys), 5))
    key_cursor = [0]

    async with httpx.AsyncClient() as client:
        async def process_batch(batch_idx: int, batch_items: List[Dict[str, Any]]):
            async with sem:
                input_payload = [
                    {
                        "id": idx,
                        "preferred_label": item["preferred_label"],
                        "job_title_vi_hint": item["job_title_vi"],
                        "description": item["description"],
                        "alternative_labels": item["alternative_labels"],
                        "hidden_labels": item["hidden_labels"],
                    }
                    for idx, item in enumerate(batch_items)
                ]
                prompt = (
                    "Dịch danh sách nghề nghiệp ESCO ngành CNTT sau từ tiếng Anh sang tiếng Việt chuẩn.\n"
                    "Trả về JSON dạng mảng: "
                    '[{"id": 0, "ten_nghe_nghiep": "...", "mo_ta": "...", "ten_thay_the": ["..."], "ten_an": ["..."]}]\n\n'
                    f"Dữ liệu:\n{json.dumps(input_payload, ensure_ascii=False)}"
                )
                result = await call_gemini_json(client, prompt, api_keys, key_cursor)
                if isinstance(result, dict):
                    for v in result.values():
                        if isinstance(v, list):
                            result = v
                            break
                by_id = {int(obj["id"]): obj for obj in result if isinstance(obj, dict) and "id" in obj}
                async with cache_lock:
                    for idx, item in enumerate(batch_items):
                        tr = by_id[idx]
                        cache[item["uri"]] = {
                            "ten_nghe_nghiep": unicodedata.normalize("NFC", str(tr["ten_nghe_nghiep"]).strip()),
                            "mo_ta": unicodedata.normalize("NFC", str(tr["mo_ta"]).strip()),
                            "ten_thay_the": [
                                unicodedata.normalize("NFC", str(x).strip())
                                for x in (tr.get("ten_thay_the") or [])
                                if str(x).strip()
                            ],
                            "ten_an": [
                                unicodedata.normalize("NFC", str(x).strip())
                                for x in (tr.get("ten_an") or [])
                                if str(x).strip()
                            ],
                        }
                    save_json_cache(cache_path, cache)

        await asyncio.gather(*(process_batch(i, b) for i, b in enumerate(batches)))
    print(f"  [NgheNghiepESCO] Hoàn thành {len(cache)}/{len(df_occ)} nghề nghiệp.")
    return cache


async def translate_concept_tags(all_concepts: List[Dict[str, str]], api_keys: List[str]) -> Dict[str, str]:
    """Dịch toàn bộ cụm khái niệm kỹ thuật ConceptTag sang tiếng Việt học thuật ngành CNTT/HTTT."""
    cache_path = os.path.join(CACHE_DIR, "concept_tags_vi_cache.json")
    cache = load_json_cache(cache_path)
    cache_lock = asyncio.Lock()

    pending = [c for c in all_concepts if c["normalized"] not in cache or not str(cache[c["normalized"]]).strip()]
    print(f"[TheKhaiNiem] Đã có trong cache: {len(cache)}/{len(all_concepts)} | Cần dịch mới: {len(pending)}")
    if not pending:
        return cache

    batch_size = 45
    batches = [pending[i:i + batch_size] for i in range(0, len(pending), batch_size)]
    sem = asyncio.Semaphore(min(len(api_keys), 7))
    key_cursor = [0]
    completed_batches = [0]
    t0 = time.time()

    async with httpx.AsyncClient() as client:
        async def process_batch(batch_idx: int, batch_items: List[Dict[str, str]]):
            async with sem:
                input_payload = [
                    {"id": idx, "term": item["text"]}
                    for idx, item in enumerate(batch_items)
                ]
                prompt = (
                    "Bạn là giảng viên đại học ngành Công nghệ Thông tin và Hệ thống Thông tin tại Việt Nam.\n"
                    "Nhiệm vụ: Dịch danh sách thuật ngữ / khái niệm học phần dưới đây từ tiếng Anh sang cụm danh từ tiếng Việt chuyên ngành chuẩn xác, ngắn gọn, tự nhiên.\n"
                    "Quy tắc:\n"
                    "1. Giữ nguyên tên riêng công nghệ, giao thức, ngôn ngữ lập trình, phần cứng hoặc từ viết tắt quốc tế (ví dụ: .NET, LCD 16x2, SQL, Python, JUnit, REST API, TCP/IP, 3NF, ERP, UML), nhưng dịch đầy đủ các từ mô tả đi kèm sang tiếng Việt (ví dụ: '2D game programming' -> 'lập trình trò chơi 2D', 'access control management' -> 'quản lý kiểm soát truy cập', '.NET platform' -> 'nền tảng .NET', '3rd Normal Form' -> 'dạng chuẩn 3 (3NF)').\n"
                    "2. Không để nguyên tiếng Anh cho các từ/cụm từ thông dụng hoặc thuật ngữ đã có từ tiếng Việt chuẩn trong giáo trình đại học.\n"
                    "3. Trả về JSON dạng mảng CHÍNH XÁC: "
                    '[{"id": 0, "vi": "..."}]\n\n'
                    f"Danh sách thuật ngữ:\n{json.dumps(input_payload, ensure_ascii=False)}"
                )
                by_id = {}
                for b_try in range(4):
                    result = await call_gemini_json(client, prompt, api_keys, key_cursor)
                    if isinstance(result, dict):
                        for v in result.values():
                            if isinstance(v, list):
                                result = v
                                break
                    if isinstance(result, list):
                        cand = {int(obj["id"]): obj for obj in result if isinstance(obj, dict) and "id" in obj}
                        if all(i in cand and str(cand[i].get("vi", "")).strip() for i in range(len(batch_items))):
                            by_id = cand
                            break
                    await asyncio.sleep(1.5 * (b_try + 1))
                if not by_id:
                    raise ValueError(f"Concept batch {batch_idx}: Không thu được đủ bản dịch sau 4 lần thử")
                async with cache_lock:
                    for idx, item in enumerate(batch_items):
                        tr = by_id.get(idx)
                        if not tr or not str(tr.get("vi", "")).strip():
                            raise ValueError(f"Concept batch {batch_idx}: Thiếu bản dịch cho id={idx}")
                        cache[item["normalized"]] = unicodedata.normalize("NFC", str(tr["vi"]).strip())
                    save_json_cache(cache_path, cache)
                    completed_batches[0] += 1
                    if completed_batches[0] % 5 == 0 or completed_batches[0] == len(batches):
                        elapsed = time.time() - t0
                        print(f"  [TheKhaiNiem] Hoàn thành {completed_batches[0]}/{len(batches)} batches ({len(cache)}/{len(all_concepts)} khái niệm) - {elapsed:.1f}s")

        await asyncio.gather(*(process_batch(i, b) for i, b in enumerate(batches)))

    return cache


def export_vietnamese_dataset(
    esco_cache: Dict[str, Dict[str, Any]],
    occ_cache: Dict[str, Dict[str, Any]],
    concept_cache: Dict[str, str],
) -> None:
    """Xuất toàn bộ các tệp thực thể & quan hệ sang `dataset_vi/` với 100% schema Tiếng Việt."""
    os.makedirs(DATASET_VI_DIR, exist_ok=True)
    print("\n--- Xuất bộ dữ liệu 100% Tiếng Việt vào dataset_vi/ ---")

    # 1. HocPhan.csv
    df_hp = pd.read_csv(os.path.join(DATASET_EN_DIR, "HocPhan.csv"))
    df_hp_vi = pd.DataFrame({
        "ma_hoc_phan": df_hp["ma_hoc_phan"],
        "ten_hoc_phan": df_hp["ten_vi"].fillna(""),
        "so_tin_chi_tong": df_hp["so_tin_chi_tong"],
        "mo_ta_tom_tat": df_hp["mo_ta_tom_tat_vi"].fillna(""),
        "hoc_ky_goi_y": df_hp["hoc_ky_goi_y"],
        "loai_hoc_phan": df_hp["loai_hoc_phan"].astype(str).map(lambda x: LOAI_HOC_PHAN_MAP.get(x.strip(), "khong_xac_dinh")),
    })
    df_hp_vi.to_csv(os.path.join(DATASET_VI_DIR, "HocPhan.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất HocPhan.csv ({len(df_hp_vi)} dòng)")

    # 2. ChuanDauRa.csv (từ CLO.csv)
    df_clo = pd.read_csv(os.path.join(DATASET_EN_DIR, "CLO.csv"))
    df_clo_vi = pd.DataFrame({
        "ma_chuan_dau_ra": df_clo["clo_id"],
        "ma_cdr_goc": df_clo["ma_cdr_goc"],
        "noi_dung": df_clo["noi_dung_vi"].fillna(""),
        "chi_so_pi": df_clo["pi_so"].map(localize_pi_so),
        "muc_do_nang_luc": df_clo["muc_do"].fillna("UNKNOWN").astype(str).map(
            lambda x: MUC_DO_CDR_MAP.get(x.strip(), f"muc_{x.strip().lower()}")
        ),
    })
    df_clo_vi.to_csv(os.path.join(DATASET_VI_DIR, "ChuanDauRa.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất ChuanDauRa.csv ({len(df_clo_vi)} dòng)")

    # 3. MucTieuHocPhan.csv
    df_mt = pd.read_csv(os.path.join(DATASET_EN_DIR, "MucTieuHocPhan.csv"))
    df_mt_vi = pd.DataFrame({
        "ma_dinh_danh_muc_tieu": df_mt["mucTieu_id"],
        "loai_muc_tieu": df_mt["loai_muc_tieu"].astype(str).map(lambda x: LOAI_MUC_TIEU_MAP.get(x.strip(), "khong_xac_dinh")),
        "ma_muc_tieu": df_mt["ma_muc_tieu"],
        "noi_dung": df_mt["noi_dung_vi"].fillna(""),
    })
    df_mt_vi.to_csv(os.path.join(DATASET_VI_DIR, "MucTieuHocPhan.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất MucTieuHocPhan.csv ({len(df_mt_vi)} dòng)")

    # 4. BaiHoc.csv (từ Bai.csv)
    df_bai = pd.read_csv(os.path.join(DATASET_EN_DIR, "Bai.csv"))
    df_bai_vi = pd.DataFrame({
        "ma_bai_hoc": df_bai["lesson_id"],
        "so_thu_tu": df_bai["so_thu_tu"],
        "ten_bai_hoc": df_bai["ten_bai_vi"].fillna(""),
        "noi_dung_tom_tat": df_bai["noi_dung_tom_tat_vi"].fillna(""),
    })
    df_bai_vi.to_csv(os.path.join(DATASET_VI_DIR, "BaiHoc.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất BaiHoc.csv ({len(df_bai_vi)} dòng)")

    # 5. TheKhaiNiem.csv (từ ConceptTag.csv)
    df_ct = pd.read_csv(os.path.join(DATASET_EN_DIR, "ConceptTag.csv"))
    ten_kn_vi = df_ct["normalized"].astype(str).map(lambda k: concept_cache[k.strip()])
    df_ct_vi = pd.DataFrame({
        "ma_khai_niem": df_ct["normalized"],
        "khai_niem_chuan_hoa": ten_kn_vi.str.lower().str.strip(),
        "ten_khai_niem": ten_kn_vi,
        "loai_khai_niem": df_ct["loai"].astype(str).map(lambda x: LOAI_KHAI_NIEM_TAG_MAP.get(x.strip(), "khong_xac_dinh")),
    })
    df_ct_vi.to_csv(os.path.join(DATASET_VI_DIR, "TheKhaiNiem.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất TheKhaiNiem.csv ({len(df_ct_vi)} dòng)")

    # 6. KyNangESCO.csv
    df_esco = pd.read_csv(os.path.join(DATASET_EN_DIR, "KyNangESCO.csv"))
    df_esco_vi = pd.DataFrame({
        "ma_uri_ky_nang": df_esco["skill_uri"],
        "loai_khai_niem_esco": df_esco["concept_type"].astype(str).map(lambda x: ESCO_CONCEPT_TYPE_MAP.get(x.strip(), x)),
        "phan_loai_ky_nang": df_esco["skill_type"].astype(str).map(lambda x: ESCO_SKILL_TYPE_MAP.get(x.strip(), x)),
        "muc_do_tai_su_dung": df_esco["reuse_level"].astype(str).map(lambda x: ESCO_REUSE_LEVEL_MAP.get(x.strip(), x)),
        "ten_ky_nang": df_esco["skill_uri"].astype(str).map(lambda u: esco_cache[u.strip()]["ten_ky_nang"]),
        "ten_thay_the": df_esco["skill_uri"].astype(str).map(lambda u: format_labels_vi(esco_cache[u.strip()]["ten_thay_the"])),
        "ten_an": df_esco["skill_uri"].astype(str).map(lambda u: format_labels_vi(esco_cache[u.strip()]["ten_an"])),
        "trang_thai": df_esco["status"].astype(str).map(lambda x: ESCO_STATUS_MAP.get(x.strip(), x)),
        "ngay_cap_nhat": df_esco["modified_date"],
        "thuoc_he_thong": df_esco["in_scheme"],
        "mo_ta": df_esco["skill_uri"].astype(str).map(lambda u: esco_cache[u.strip()]["mo_ta"]),
        "mien_ung_dung": df_esco["uniskill_domain"].astype(str).map(lambda x: ESCO_DOMAIN_MAP.get(x.strip(), x)),
        "ly_do_thuoc_mien": "liên kết với các nghề nghiệp CNTT được chọn",
    })
    df_esco_vi.to_csv(os.path.join(DATASET_VI_DIR, "KyNangESCO.csv"), index=False, encoding="utf-8")
    print(f"  Đã xuất KyNangESCO.csv ({len(df_esco_vi)} dòng)")

    # 7. Các bảng thực thể mở rộng từ raw_data (ChuongTrinhDaoTao, NhomHocPhan, NgheNghiepESCO)
    ctdt_path = os.path.join(RAW_DATA_EN_DIR, "ChuongTrinhDaoTao.csv")
    if os.path.exists(ctdt_path):
        df_ctdt = pd.read_csv(ctdt_path)
        df_ctdt.to_csv(os.path.join(DATASET_VI_DIR, "ChuongTrinhDaoTao.csv"), index=False, encoding="utf-8")
        print(f"  Đã xuất ChuongTrinhDaoTao.csv ({len(df_ctdt)} dòng)")

    nhom_path = os.path.join(RAW_DATA_EN_DIR, "NhomHocPhan.csv")
    if os.path.exists(nhom_path):
        df_nhom = pd.read_csv(nhom_path)
        df_nhom_vi = pd.DataFrame({
            "ma_nhom": df_nhom["group_id"],
            "ten_nhom": df_nhom["ten_nhom_vi"].fillna(""),
            "loai_nhom": df_nhom["loai_nhom"].astype(str).map(
                lambda x: "bat_buoc" if x.strip().upper() == "BAT_BUOC" else ("tu_chon" if x.strip().upper() == "TU_CHON" else x.lower())
            ),
            "tin_chi_yeu_cau": df_nhom["tin_chi_yeu_cau"],
            "ma_nhom_cha": df_nhom["parent_group_id"],
            "ma_ctdt": df_nhom["ma_ctdt"],
        })
        df_nhom_vi.to_csv(os.path.join(DATASET_VI_DIR, "NhomHocPhan.csv"), index=False, encoding="utf-8")
        print(f"  Đã xuất NhomHocPhan.csv ({len(df_nhom_vi)} dòng)")

    occ_path = os.path.join(RAW_DATA_EN_DIR, "NgheNghiepESCO.csv")
    if os.path.exists(occ_path) and occ_cache:
        df_occ = pd.read_csv(occ_path)
        df_occ_vi = pd.DataFrame({
            "ma_uri_nghe_nghiep": df_occ["occupation_uri"],
            "loai_khai_niem_esco": df_occ["concept_type"].astype(str).map(lambda x: ESCO_CONCEPT_TYPE_MAP.get(x.strip(), x)),
            "nhom_isco": df_occ["isco_group"],
            "ten_nghe_nghiep": df_occ["occupation_uri"].astype(str).map(lambda u: occ_cache[u.strip()]["ten_nghe_nghiep"]),
            "chuc_danh_cong_viec": df_occ["job_title_vi"].fillna(""),
            "ten_thay_the": df_occ["occupation_uri"].astype(str).map(lambda u: format_labels_vi(occ_cache[u.strip()]["ten_thay_the"])),
            "ten_an": df_occ["occupation_uri"].astype(str).map(lambda u: format_labels_vi(occ_cache[u.strip()]["ten_an"])),
            "trang_thai": df_occ["status"].astype(str).map(lambda x: ESCO_STATUS_MAP.get(x.strip(), x)),
            "ngay_cap_nhat": df_occ["modified_date"],
            "ghi_chu_nghe_quan_ly": df_occ["regulated_profession_note"],
            "thuoc_he_thong": df_occ["in_scheme"],
            "mo_ta": df_occ["occupation_uri"].astype(str).map(lambda u: occ_cache[u.strip()]["mo_ta"]),
            "ma_nghe": df_occ["code"],
            "ma_nganh_nace": df_occ["nace_code"],
        })
        df_occ_vi.to_csv(os.path.join(DATASET_VI_DIR, "NgheNghiepESCO.csv"), index=False, encoding="utf-8")
        print(f"  Đã xuất NgheNghiepESCO.csv ({len(df_occ_vi)} dòng)")

    # 8. Xuất 9 bảng quan hệ GNN từ dataset/ sang qh_*.csv
    for en_rel, vi_rel in RELATION_EN_TO_VI.items():
        en_file = os.path.join(DATASET_EN_DIR, f"rel_{en_rel}.csv")
        src_dir = DATASET_EN_DIR if os.path.exists(en_file) else RAW_DATA_EN_DIR
        en_file = os.path.join(src_dir, f"rel_{en_rel}.csv")
        if not os.path.exists(en_file):
            continue

        df_rel = pd.read_csv(en_file)
        out_cols = {
            "id_nguon": df_rel["source_id"],
            "id_dich": df_rel["target_id"],
            "loai_quan_he": vi_rel,
        }
        if "role" in df_rel.columns:
            out_cols["vai_tro"] = df_rel["role"].fillna("").astype(str).map(lambda x: VAI_TRO_KHAI_NIEM_MAP.get(x.strip(), x))
        if "confidence" in df_rel.columns:
            out_cols["do_tin_cay"] = df_rel["confidence"]
        if "pipeline_source" in df_rel.columns:
            out_cols["nguon_quy_trinh"] = df_rel["pipeline_source"].fillna("").astype(str).map(
                lambda x: NGUON_QUY_TRINH_MAP.get(x.strip(), x)
            )
        if "retrieval_score" in df_rel.columns:
            out_cols["diem_truy_xuat"] = df_rel["retrieval_score"]
        if "validation_confidence" in df_rel.columns:
            out_cols["do_tin_cay_xac_thuc"] = df_rel["validation_confidence"]
        if "predicted" in df_rel.columns:
            out_cols["du_doan"] = df_rel["predicted"]
        if "prediction_score" in df_rel.columns:
            out_cols["diem_du_doan"] = df_rel["prediction_score"]
        if "relationType" in df_rel.columns:
            out_cols["muc_do_thiet_yeu"] = df_rel["relationType"].fillna("").astype(str).map(
                lambda x: MUC_DO_THIET_YEU_MAP.get(x.strip(), x) if x.strip() else "khong_xac_dinh"
            )
        if "skillType" in df_rel.columns:
            out_cols["phan_loai_ky_nang"] = df_rel["skillType"].fillna("").astype(str).map(
                lambda x: ESCO_SKILL_TYPE_MAP.get(x.strip(), x) if x.strip() else "khong_xac_dinh"
            )

        df_rel_vi = pd.DataFrame(out_cols)
        out_name = f"qh_{vi_rel}.csv"
        df_rel_vi.to_csv(os.path.join(DATASET_VI_DIR, out_name), index=False, encoding="utf-8")
        print(f"  Đã xuất {out_name} ({len(df_rel_vi)} cạnh, nguồn={os.path.basename(src_dir)})")

    # 9. Xuất cấu hình Neo4j Tiếng Việt
    yaml_content = """# Cấu hình ánh xạ Neo4j sang bộ dữ liệu Đồ thị Tri thức 100% Tiếng Việt
thuc_the:
  HocPhan:
    tep_xuat: "HocPhan.csv"
    nhan_neo4j: "HocPhan"
    khoa_chinh: "ma_hoc_phan"
    thuoc_tinh: ["ma_hoc_phan", "ten_hoc_phan", "so_tin_chi_tong", "mo_ta_tom_tat", "hoc_ky_goi_y", "loai_hoc_phan"]
  ChuanDauRa:
    tep_xuat: "ChuanDauRa.csv"
    nhan_neo4j: "ChuanDauRa"
    khoa_chinh: "ma_chuan_dau_ra"
    thuoc_tinh: ["ma_chuan_dau_ra", "ma_cdr_goc", "noi_dung", "chi_so_pi", "muc_do_nang_luc"]
  MucTieuHocPhan:
    tep_xuat: "MucTieuHocPhan.csv"
    nhan_neo4j: "MucTieuHocPhan"
    khoa_chinh: "ma_dinh_danh_muc_tieu"
    thuoc_tinh: ["ma_dinh_danh_muc_tieu", "loai_muc_tieu", "ma_muc_tieu", "noi_dung"]
  BaiHoc:
    tep_xuat: "BaiHoc.csv"
    nhan_neo4j: "BaiHoc"
    khoa_chinh: "ma_bai_hoc"
    thuoc_tinh: ["ma_bai_hoc", "so_thu_tu", "ten_bai_hoc", "noi_dung_tom_tat"]
  TheKhaiNiem:
    tep_xuat: "TheKhaiNiem.csv"
    nhan_neo4j: "TheKhaiNiem"
    khoa_chinh: "ma_khai_niem"
    thuoc_tinh: ["ma_khai_niem", "khai_niem_chuan_hoa", "ten_khai_niem", "loai_khai_niem"]
  KyNangESCO:
    tep_xuat: "KyNangESCO.csv"
    nhan_neo4j: "KyNangESCO"
    khoa_chinh: "ma_uri_ky_nang"
    thuoc_tinh: ["ma_uri_ky_nang", "loai_khai_niem_esco", "phan_loai_ky_nang", "muc_do_tai_su_dung", "ten_ky_nang", "ten_thay_the", "ten_an", "trang_thai", "ngay_cap_nhat", "thuoc_he_thong", "mo_ta", "mien_ung_dung", "ly_do_thuoc_mien"]
  NgheNghiepESCO:
    tep_xuat: "NgheNghiepESCO.csv"
    nhan_neo4j: "NgheNghiepESCO"
    khoa_chinh: "ma_uri_nghe_nghiep"
    thuoc_tinh: ["ma_uri_nghe_nghiep", "loai_khai_niem_esco", "nhom_isco", "ten_nghe_nghiep", "chuc_danh_cong_viec", "ten_thay_the", "ten_an", "trang_thai", "mo_ta", "ma_nghe", "ma_nganh_nace"]
  ChuongTrinhDaoTao:
    tep_xuat: "ChuongTrinhDaoTao.csv"
    nhan_neo4j: "ChuongTrinhDaoTao"
    khoa_chinh: "ma_ctdt"
    thuoc_tinh: ["ma_ctdt", "ten_ctdt", "bac_dao_tao", "phien_ban"]
  NhomHocPhan:
    tep_xuat: "NhomHocPhan.csv"
    nhan_neo4j: "NhomHocPhan"
    khoa_chinh: "ma_nhom"
    thuoc_tinh: ["ma_nhom", "ten_nhom", "loai_nhom", "tin_chi_yeu_cau", "ma_nhom_cha", "ma_ctdt"]

quan_he:
  CO_CHUAN_DAU_RA:
    tep_xuat: "qh_CO_CHUAN_DAU_RA.csv"
    nguon: "HocPhan"
    dich: "ChuanDauRa"
  CO_MUC_TIEU:
    tep_xuat: "qh_CO_MUC_TIEU.csv"
    nguon: "HocPhan"
    dich: "MucTieuHocPhan"
  CO_BAI_HOC:
    tep_xuat: "qh_CO_BAI_HOC.csv"
    nguon: "HocPhan"
    dich: "BaiHoc"
  CO_KHAI_NIEM:
    tep_xuat: "qh_CO_KHAI_NIEM.csv"
    nguon: "HocPhan"
    dich: "TheKhaiNiem"
    thuoc_tinh: ["vai_tro"]
  MINH_CHUNG_CHO:
    tep_xuat: "qh_MINH_CHUNG_CHO.csv"
    nguon: "TheKhaiNiem"
    dich: "KyNangESCO"
    thuoc_tinh: ["do_tin_cay", "nguon_quy_trinh"]
  DAY_KY_NANG:
    tep_xuat: "qh_DAY_KY_NANG.csv"
    nguon: "HocPhan"
    dich: "KyNangESCO"
  DAY_KIEN_THUC:
    tep_xuat: "qh_DAY_KIEN_THUC.csv"
    nguon: "HocPhan"
    dich: "KyNangESCO"
  BO_TRO_KY_NANG:
    tep_xuat: "qh_BO_TRO_KY_NANG.csv"
    nguon: "HocPhan"
    dich: "KyNangESCO"
  BO_TRO_KIEN_THUC:
    tep_xuat: "qh_BO_TRO_KIEN_THUC.csv"
    nguon: "HocPhan"
    dich: "KyNangESCO"
  THUOC_NHOM:
    tep_xuat: "qh_THUOC_NHOM.csv"
    nguon: "HocPhan"
    dich: "NhomHocPhan"
  CO_HOC_PHAN:
    tep_xuat: "qh_CO_HOC_PHAN.csv"
    nguon: "ChuongTrinhDaoTao"
    dich: "HocPhan"
  YEU_CAU_KY_NANG:
    tep_xuat: "qh_YEU_CAU_KY_NANG.csv"
    nguon: "NgheNghiepESCO"
    dich: "KyNangESCO"
    thuoc_tinh: ["muc_do_thiet_yeu", "phan_loai_ky_nang"]
"""
    with open(CONFIG_VI_PATH, "w", encoding="utf-8") as f:
        f.write(yaml_content)
    print(f"  Đã ghi cấu hình schema Tiếng Việt tại {CONFIG_VI_PATH}")


async def async_main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    api_keys = load_gemini_keys()
    print(f"=== KHỞI CHẠY LUỒNG DỊCH DỮ LIỆU ESCO & VIỆT HÓA SCHEMA (Model: {GEMINI_MODEL}, Keys: {len(api_keys)}) ===")

    df_esco = pd.read_csv(os.path.join(DATASET_EN_DIR, "KyNangESCO.csv"))
    esco_cache = await translate_esco_skills(df_esco, api_keys)

    occ_path = os.path.join(RAW_DATA_EN_DIR, "NgheNghiepESCO.csv")
    occ_cache = {}
    if os.path.exists(occ_path):
        df_occ = pd.read_csv(occ_path)
        occ_cache = await translate_esco_occupations(df_occ, api_keys)

    df_ct = pd.read_csv(os.path.join(DATASET_EN_DIR, "ConceptTag.csv"))
    concepts = [
        {"normalized": str(r["normalized"]).strip(), "text": str(r["text"]).strip()}
        for _, r in df_ct.iterrows()
    ]
    concept_cache = await translate_concept_tags(concepts, api_keys)

    export_vietnamese_dataset(esco_cache, occ_cache, concept_cache)
    print("\n=== HOÀN TẤT BƯỚC 0: DỊCH ESCO & XÂY DỰNG DATASET_VI THÀNH CÔNG! ===")


if __name__ == "__main__":
    asyncio.run(async_main())
