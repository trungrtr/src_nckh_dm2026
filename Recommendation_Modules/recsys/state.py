"""state.py — B1: Parse trạng thái sinh viên từ JSON hoặc dict.

Hỗ trợ hai cách tạo StudentState:
  1. `StudentState.from_dict(d)`   : từ dict Python (API/test)
  2. `StudentState.from_json(path)`: từ file JSON

Format JSON:
{
  "student_id": "SV001",
  "program_id": "7480104",
  "current_semester": 5,
  "completed": {"SC6206": 8.5, "SC6208": 7.0, ...},
  "in_progress": ["IT6204"],
  "failed": {"SC6200": 3.5},
  "earned_credits": 90.0,
  "gpa": 3.2,
  "pinned": [],
  "banned": []
}

Checksum: tổng số môn completed + failed phải khớp với
  (len(completed) + len(failed)) nếu `total_taken` được cung cấp.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Set

from .contracts import StudentState


class StudentStateError(ValueError):
    """Lỗi parse hoặc lệch checksum."""


def _parse_markdown_student(path: str) -> dict:
    """Parse hồ sơ sinh viên từ file markdown."""
    with open(path, "r", encoding="utf-8-sig") as f:
        text = f.read()

    sid_m = re.search(r"#\s*Lộ trình học tập\s*[—–-]\s*(\S+)", text)
    sid = sid_m.group(1).strip() if sid_m else os.path.splitext(os.path.basename(path))[0]

    pid_m = re.search(r"Chương trình:.*?\((\d+)\)", text)
    pid = pid_m.group(1).strip() if pid_m else ""

    sem_m = re.search(r"Học kỳ hiện tại suy ra:\s*(\d+)", text)
    sem = int(sem_m.group(1)) if sem_m else 1

    completed: Dict[str, Optional[float]] = {}
    in_progress: List[str] = []
    failed: Dict[str, Optional[float]] = {}
    earned_credits = 0.0

    row_pat = re.compile(
        r"\|\s*([A-Za-z0-9_]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*([\d.]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|"
    )
    for m in row_pat.finditer(text):
        cid, _name, _ctype, cred_str, status_str, score_str = [x.strip() for x in m.groups()]
        try:
            cred = float(cred_str)
        except ValueError:
            cred = 0.0

        try:
            score = float(score_str)
        except ValueError:
            score = None

        st_lower = status_str.lower()
        if "đã đạt" in st_lower:
            completed[cid] = score
            earned_credits += cred
        elif "đang học" in st_lower:
            in_progress.append(cid)
        elif "chưa đạt" in st_lower or "học lại" in st_lower:
            failed[cid] = score

    return {
        "student_id": sid,
        "program_id": pid,
        "current_semester": sem,
        "completed": completed,
        "in_progress": in_progress,
        "failed": failed,
        "earned_credits": earned_credits,
        "gpa": 0.0,
    }


def load_student_state(
    source: "str | dict",
    validate: bool = True,
) -> StudentState:
    """Tạo StudentState từ đường dẫn JSON, Markdown hoặc dict.

    Args:
        source: đường dẫn file JSON/MD hoặc dict.
        validate: kiểm tra checksum nếu có trường `total_taken`.
    """
    if isinstance(source, str):
        if source.endswith(".md"):
            data = _parse_markdown_student(source)
        else:
            with open(source, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        src_path = source
    else:
        data = source
        src_path = ""

    required = {"student_id", "program_id"}
    missing = required - data.keys()
    if missing:
        raise StudentStateError(f"Thiếu trường bắt buộc: {missing}")

    completed: Dict[str, Optional[float]] = {}
    for k, v in (data.get("completed") or {}).items():
        try:
            completed[k] = float(v) if v is not None else None
        except (TypeError, ValueError):
            completed[k] = None

    failed: Dict[str, Optional[float]] = {}
    for k, v in (data.get("failed") or {}).items():
        try:
            failed[k] = float(v) if v is not None else None
        except (TypeError, ValueError):
            failed[k] = None

    st = StudentState(
        student_id=str(data["student_id"]),
        program_id=str(data["program_id"]),
        current_semester=int(data.get("current_semester") or 1),
        completed=completed,
        in_progress=set(data.get("in_progress") or []),
        failed=failed,
        earned_credits=float(data.get("earned_credits") or 0.0),
        gpa=float(data.get("gpa") or 0.0),
        pinned=set(data.get("pinned") or []),
        banned=set(data.get("banned") or []),
        source_path=src_path,
    )

    # Basic consistency
    overlap = set(st.completed) & st.in_progress
    if overlap:
        raise StudentStateError(f"Môn vừa completed vừa in_progress: {sorted(overlap)}")

    if validate and "total_taken" in data:
        expected = int(data["total_taken"])
        actual = len(st.completed) + len(st.failed)
        if actual != expected:
            raise StudentStateError(
                f"Checksum lệch: total_taken={expected} nhưng completed+failed={actual}"
            )

    return st


def load_students_from_dir(root: str, validate: bool = True) -> List[StudentState]:
    """Đọc toàn bộ student_*.json dưới root (đệ quy)."""
    states: List[StudentState] = []
    for dirpath, _dirs, files in os.walk(root):
        for fn in sorted(files):
            if fn.startswith("student_") and fn.endswith(".json"):
                states.append(load_student_state(os.path.join(dirpath, fn), validate))
    return states
