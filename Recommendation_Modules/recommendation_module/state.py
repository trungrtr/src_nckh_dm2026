"""S0 — Trạng thái sinh viên (Mục 5.3).

Parse file lộ trình Markdown (`src/markdown_cases/**/student_*.md`) thành `StudentState`
và kiểm tra checksum với phần header của file. Lệch checksum thì dừng (raise).

Quy ước trạng thái trong bảng:
    "Đã đạt"                -> completed
    "Chưa đạt, cần học lại" -> failed  (tính vào "Đã học" và "Còn thiếu" của header)
    "Đang học"              -> in_progress
    "Chưa học, còn thiếu"   -> missing_required (chỉ thông tin, KHÔNG coi là đã có kỹ năng)
    "Thuộc kỳ sau"          -> future
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


class StudentStateError(ValueError):
    """Lỗi parse hoặc lệch checksum của file sinh viên."""


@dataclass
class StudentState:
    student_id: str
    program_id: str
    current_semester: Optional[int] = None
    scenario: str = ""
    completed: Dict[str, Optional[float]] = field(default_factory=dict)  # mã HP -> điểm (chỉ lưu)
    failed: Dict[str, Optional[float]] = field(default_factory=dict)
    in_progress: Set[str] = field(default_factory=set)
    missing_required: Set[str] = field(default_factory=set)  # chưa học, còn thiếu đến kỳ hiện tại
    future: Set[str] = field(default_factory=set)
    course_names: Dict[str, str] = field(default_factory=dict)
    data_warnings: List[str] = field(default_factory=list)
    source_path: str = ""

    @property
    def taken(self) -> Set[str]:
        """C̃ = đã đạt ∪ đang học (dùng cho trạng thái kỹ năng)."""
        return set(self.completed) | set(self.in_progress)

    @property
    def program_gaps(self) -> List[str]:
        """Môn bắt buộc còn thiếu hoặc cần học lại — chỉ để thông tin (Mục 5.8)."""
        return sorted(self.missing_required | set(self.failed))


_STATUS_MAP = {
    "đã đạt": "completed",
    "chưa đạt, cần học lại": "failed",
    "đang học": "in_progress",
    "chưa học, còn thiếu": "missing",
    "thuộc kỳ sau": "future",
}

_RE_TITLE = re.compile(r"^#\s+.*?—\s*(?P<sid>\S+)")
_RE_PROGRAM = re.compile(r"Chương trình:.*\((?P<pid>\d+)\)")
_RE_SEM = re.compile(r"Học kỳ hiện tại suy ra:\s*(?P<sem>\d+)")
_RE_SCEN = re.compile(r"Tình huống giả lập:\s*(?P<scen>\S+)")
_RE_COUNT1 = re.compile(r"Đã học:\s*(?P<taken>\d+)\s*môn;\s*đang học:\s*(?P<inprog>\d+)\s*môn")
_RE_COUNT2 = re.compile(r"Còn thiếu đến kỳ này:\s*(?P<missing>\d+)\s*môn;\s*thuộc kỳ sau:\s*(?P<future>\d+)\s*môn")
_RE_WARN_ITEM = re.compile(r"^\s*-\s+(?P<msg>.+)$")


def _parse_grade(text: str) -> Optional[float]:
    text = text.strip()
    try:
        return float(text.replace(",", "."))
    except ValueError:
        return None


def parse_student_markdown(path: str, validate: bool = True) -> StudentState:
    """Đọc một file sinh viên và trả về `StudentState`.

    Args:
        path: đường dẫn file Markdown.
        validate: kiểm tra checksum với header; lệch thì raise `StudentStateError`.
    """
    with open(path, "r", encoding="utf-8-sig") as f:
        lines = [ln.rstrip("\r\n") for ln in f]

    sid = os.path.splitext(os.path.basename(path))[0]
    program_id = ""
    sem = None
    scenario = ""
    header_counts: Dict[str, int] = {}
    state_rows: List[tuple] = []
    warnings: List[str] = []
    in_warning_section = False

    for ln in lines:
        if m := _RE_TITLE.match(ln):
            sid = m.group("sid")
        if m := _RE_PROGRAM.search(ln):
            program_id = m.group("pid")
        if m := _RE_SEM.search(ln):
            sem = int(m.group("sem"))
        if m := _RE_SCEN.search(ln):
            scenario = m.group("scen")
        if m := _RE_COUNT1.search(ln):
            header_counts["taken"] = int(m.group("taken"))
            header_counts["in_progress"] = int(m.group("inprog"))
        if m := _RE_COUNT2.search(ln):
            header_counts["missing"] = int(m.group("missing"))
            header_counts["future"] = int(m.group("future"))

        if ln.startswith("## "):
            in_warning_section = "cảnh báo" in ln.lower()
            continue
        if in_warning_section:
            if m := _RE_WARN_ITEM.match(ln):
                warnings.append(m.group("msg").replace("`", "").strip())
            continue

        # Dòng bảng: | Mã HP | Học phần | Loại | Tín chỉ | Trạng thái | Điểm /10 |
        if ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 6 or cells[0] in ("Mã HP",) or set(cells[0]) <= {"-", ":", " "}:
                continue
            state_rows.append(cells)

    if not program_id:
        raise StudentStateError(f"{path}: không tìm thấy mã chương trình")

    st = StudentState(student_id=sid, program_id=program_id, current_semester=sem,
                      scenario=scenario, data_warnings=warnings, source_path=path)
    for cells in state_rows:
        code, name, _loai, _tc, status, grade = cells[:6]
        key = _STATUS_MAP.get(status.lower())
        if key is None:
            raise StudentStateError(f"{path}: trạng thái lạ '{status}' ở môn {code}")
        st.course_names[code] = name
        if key == "completed":
            st.completed[code] = _parse_grade(grade)
        elif key == "failed":
            st.failed[code] = _parse_grade(grade)
        elif key == "in_progress":
            st.in_progress.add(code)
        elif key == "missing":
            st.missing_required.add(code)
        else:
            st.future.add(code)

    if validate:
        validate_state(st, header_counts, path)
    return st


def validate_state(st: StudentState, header: Dict[str, int], path: str = "") -> None:
    """So khớp số môn parse được với header (ví dụ HTTT_TEST_04: 14/3/4/0)."""
    if set(header) != {"taken", "in_progress", "missing", "future"}:
        raise StudentStateError(f"{path}: header thiếu dòng đếm số môn")
    parsed = {
        "taken": len(st.completed) + len(st.failed),
        "in_progress": len(st.in_progress),
        "missing": len(st.missing_required) + len(st.failed),
        "future": len(st.future),
    }
    if parsed != header:
        raise StudentStateError(f"{path}: lệch checksum header={header} parsed={parsed}")
    overlap = set(st.completed) & st.in_progress
    if overlap:
        raise StudentStateError(f"{path}: môn vừa đã đạt vừa đang học: {sorted(overlap)}")


def load_all_students(root: str, validate: bool = True) -> List[StudentState]:
    """Đọc toàn bộ `student_*.md` dưới `root` (đệ quy), sắp theo đường dẫn."""
    paths = []
    for dirpath, _dirs, files in os.walk(root):
        for fn in files:
            if fn.startswith("student_") and fn.endswith(".md"):
                paths.append(os.path.join(dirpath, fn))
    return [parse_student_markdown(p, validate) for p in sorted(paths)]
