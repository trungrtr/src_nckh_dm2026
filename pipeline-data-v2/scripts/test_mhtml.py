import json
import sys
from email import message_from_binary_file
from pathlib import Path

from bs4 import BeautifulSoup

def get_html_part(mhtml_path: Path) -> str:
    with mhtml_path.open("rb") as f:
        msg = message_from_binary_file(f)
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            return part.get_payload(decode=True).decode("utf-8", errors="replace")
    raise ValueError(f"Khong tim thay phan text/html trong {mhtml_path}")

def parse_course_detail(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    container = soup.find("div", class_="main-content") or soup.body
    info = {}
    chuong_trinh = []
    for row in container.find_all("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 2: continue
        label_cell, value_cell = cells[0], cells[1]
        label_classes = label_cell.get("class") or []
        if "k-table-view" not in label_classes: continue
        label = label_cell.get_text(" ", strip=True)
        nested_table = value_cell.find("table")
        if nested_table is not None:
            for r in nested_table.find_all("tr", class_="kTableRow"):
                tds = r.find_all("td")
                if len(tds) < 3 or tds[0].get("colspan"): continue
                ten_muc = tds[1].get_text(" ", strip=True)
                noi_dung = tds[2].get_text(" ", strip=True)
                if ten_muc: chuong_trinh.append(f"{ten_muc}: {noi_dung}" if noi_dung else ten_muc)
            nested_table.extract()
            continue
        value = value_cell.get_text(" ", strip=True)
        if label: info[label] = value
    if chuong_trinh:
        deduped = []
        for x in chuong_trinh:
            if not deduped or deduped[-1] != x: deduped.append(x)
        info["Noi dung chuong trinh (danh sach)"] = deduped
    return info

html = get_html_part(Path(__file__).resolve().parents[1] / "data" / "01_raw" / "raw" / "5_mhtml" / "BM6001.mhtml")
out = parse_course_detail(html)
print(json.dumps(out, ensure_ascii=False, indent=2))
