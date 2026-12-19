import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from pathlib import Path

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'''
        <w:tcMar {nsdecls("w")}>
            <w:top w:w="{top}" w:type="dxa"/>
            <w:bottom w:w="{bottom}" w:type="dxa"/>
            <w:left w:w="{left}" w:type="dxa"/>
            <w:right w:w="{right}" w:type="dxa"/>
        </w:tcMar>
    ''')
    tcPr.append(tcMar)

def create_styled_table(doc, headers, data, col_widths=None):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Style header row
    hdr_cells = table.rows[0].cells
    for i, header_text in enumerate(headers):
        hdr_cells[i].text = header_text
        set_cell_background(hdr_cells[i], "1F497D")  # Dark Blue
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.font.size = Pt(10)
            run.font.name = "Arial"

    # Style data rows
    for r_idx, row_data in enumerate(data):
        row_cells = table.rows[r_idx + 1].cells
        bg_color = "F2F5F8" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, cell_value in enumerate(row_data):
            row_cells[c_idx].text = str(cell_value)
            set_cell_background(row_cells[c_idx], bg_color)
            set_cell_margins(row_cells[c_idx], top=80, bottom=80, left=120, right=120)
            p = row_cells[c_idx].paragraphs[0]
            if c_idx in [0, 1] and len(headers) > 4:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.size = Pt(9.5)
                run.font.name = "Arial"

    if col_widths:
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = width

    tblPr = table._tbl.tblPr
    borders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
            <w:left w:val="none"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="1F497D"/>
            <w:right w:val="none"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="E0E0E0"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
    ''')
    tblPr.append(borders)
    doc.add_paragraph()
    return table

def add_callout(doc, title, text, bg_color="EBF1F5", border_color="1F497D"):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.rows[0].cells[0].width = Inches(6.5)
    cell = table.cell(0, 0)
    set_cell_background(cell, bg_color)
    set_cell_margins(cell, top=140, bottom=140, left=200, right=160)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>
            <w:top w:val="none"/>
            <w:right w:val="none"/>
            <w:bottom w:val="none"/>
        </w:tcBorders>
    ''')
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run_t = p.add_run(f"📌 {title}\n")
    run_t.font.bold = True
    run_t.font.size = Pt(10.5)
    run_t.font.color.rgb = RGBColor(31, 73, 125)
    run_t.font.name = "Arial"
    
    run_b = p.add_run(text)
    run_b.font.size = Pt(9.5)
    run_b.font.color.rgb = RGBColor(50, 50, 50)
    run_b.font.name = "Arial"
    doc.add_paragraph()

def build_docx_and_md():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Styles
    styles = doc.styles
    normal_style = styles['Normal']
    normal_style.font.name = 'Arial'
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(40, 40, 40)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(4)
    r_title = p_title.add_run("BÁO CÁO TOÀN CẢNH QUY TRÌNH HỆ THỐNG VÀ DÒNG CHẢY DỮ LIỆU")
    r_title.font.bold = True
    r_title.font.size = Pt(18)
    r_title.font.color.rgb = RGBColor(31, 73, 125)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(18)
    r_sub = p_sub.add_run("ĐỀ TÀI NCKH 2026: XÂY DỰNG ĐỒ THỊ TRI THỨC ĐÀO TẠO, BÙ ĐẮP NĂNG LỰC NGHỀ NGHIỆP COMPGCN VÀ GỢI Ý HỌC PHẦN")
    r_sub.font.bold = True
    r_sub.font.size = Pt(11)
    r_sub.font.color.rgb = RGBColor(100, 100, 100)

    doc.add_paragraph("─" * 60)

    # 1. TỔNG QUAN HỆ THỐNG
    doc.add_heading("1. TỔNG QUAN HỆ THỐNG VÀ ĐỊNH VỊ BÀI TOÁN", level=1)
    
    doc.add_paragraph(
        "Nghiên cứu giải quyết bài toán cốt lõi: Làm thế nào để tự động hóa và tối ưu hóa việc cá nhân hóa "
        "lộ trình học tập của sinh viên đại học gắn liền với yêu cầu năng lực thực tế của thị trường lao động. "
        "Hệ thống xây dựng một kiến trúc liên hoàn gồm 4 phân hệ chính hoạt động thống nhất:"
    )

    overview_table_headers = ["Phân hệ", "Tên thành phần", "Nhiệm vụ cốt lõi", "Quy mô dữ liệu chính"]
    overview_table_data = [
        ["Giai đoạn 1", "Xây dựng Đồ thị Tri thức Nền", "Trích xuất CTĐT, đề cương chi tiết và ánh xạ kỹ năng chuẩn Châu Âu ESCO", "129 môn học, 4,203 Nodes, 14,118 Triples"],
        ["Giai đoạn 2", "Thẩm định Chuyên gia Độc lập", "Kiểm định khoa học tập liên kết với sự tham gia của 2 chuyên gia con người", "10 môn benchmark, 233 cặp, Kappa = 0.644, Precision = 85.7%"],
        ["Giai đoạn 3", "Học sâu Đồ thị (CompGCN)", "Dự đoán liên kết tiềm ẩn đa quan hệ trong không gian số phức RotatE", "+1,136 cạnh tiềm ẩn mới, mở rộng đồ thị lên 15,200 Triples"],
        ["Giai đoạn 4", "Hệ thống Gợi ý Cá nhân hóa", "Phân tích khoảng trống kỹ năng (Skill Gap) và sắp xếp lộ trình theo ràng buộc topo", "Gợi ý gói môn học tối ưu từng kỳ kèm báo cáo giải thích minh bạch"]
    ]
    create_styled_table(doc, overview_table_headers, overview_table_data, [Inches(1.0), Inches(1.8), Inches(2.5), Inches(1.8)])

    add_callout(
        doc,
        "Định nghĩa Toán học Đồ thị Tri thức Không đồng nhất (HKG)",
        "Đồ thị tri thức được định nghĩa là một Heterogeneous Knowledge Graph G = (V, E, R):\n"
        "• Tập đỉnh V (Nodes): Gồm 9 loại thực thể: ChuongTrinhDaoTao (Program), NhomHocPhan (CourseGroup), "
        "HocPhan (Course), MucTieuHocPhan (CourseObjective), CLO, Bai (Lesson), KyNangESCO (Skill), "
        "NgheNghiepESCO (Occupation), ConceptTag (Khái niệm chuyên môn NLP).\n"
        "• Tập cạnh E (Edges): Hơn 15,000 cạnh liên kết phản ánh cấu trúc đào tạo và quan hệ năng lực.\n"
        "• Tập loại quan hệ R (Relations): 16 loại quan hệ học thuật và ánh xạ nghề nghiệp."
    )

    # 2. GIAI ĐOẠN 1
    doc.add_heading("2. GIAI ĐOẠN 1: XÂY DỰNG ĐỒ THỊ TRI THỨC NỀN & ÁNH XẠ ESCO", level=1)
    doc.add_paragraph(
        "Giai đoạn 1 đảm nhiệm việc chuyển hóa toàn bộ văn bản phi cấu trúc (đề cương chi tiết học phần PDF/Markdown) "
        "và bán cấu trúc (khung CTĐT) thành Đồ thị Tri thức chuẩn tắc (Canonical Knowledge Graph)."
    )

    doc.add_heading("2.1. Phân bổ và cơ cấu học phần", level=2)
    doc.add_paragraph(
        "Cơ sở dữ liệu tích hợp từ 2 chương trình đào tạo của Khoa: Hệ thống thông tin (mã ngành 7480104 - 117 học phần) "
        "và Công nghệ thông tin (mã ngành 7480201 - 116 học phần). Tổng hợp nhất thu được 129 học phần duy nhất:"
    )

    c_dist_headers = ["Phân loại", "Số lượng", "Đặc điểm dữ liệu", "Tình trạng trích xuất"]
    c_dist_data = [
        ["Học phần chuyên môn có đề cương", "72 môn", "Có file đề cương chi tiết trong src/contract/hoc_phan/", "100% đầy đủ Mô tả, Bài học (860 bài) và CLO (252 CLO)"],
        ["Học phần đại cương (Non-IT)", "57 môn", "GD Thể chất (32), GD Quốc phòng (4), Ngoại ngữ (20), Khởi nghiệp (1)", "Chỉ có thông tin trong cây CTĐT do nhà trường quản lý (by design)"],
        ["Môn học chung cả 2 ngành", "104 môn", "Môn đại cương, toán cơ sở và khối kiến thức cơ sở ngành", "Được liên kết song song tới cả 2 node Program"],
        ["Môn học riêng ngành HTTT", "13 môn", "ERP, TMĐT, Quản lý dự án CNTT, Phân tích nghiệp vụ...", "Thuộc nhóm II.4 chuyên ngành HTTT"],
        ["Môn học riêng ngành CNTT", "12 môn", "Mạng máy tính, Hệ điều hành, Quản trị hệ thống mạng...", "Thuộc nhóm chuyên ngành CNTT"]
    ]
    create_styled_table(doc, c_dist_headers, c_dist_data, [Inches(1.8), Inches(0.8), Inches(2.2), Inches(2.0)])

    doc.add_heading("2.2. Dòng chảy dữ liệu trích xuất qua 4 bước", level=2)
    doc.add_paragraph(
        "1. Trích xuất Hợp đồng Đề cương (GD1): Bóc tách thực thể Course, CourseObjective, CLO, Lesson và quan hệ học thuật "
        "(HAS_LESSON, SUPPORTS_CLO, HAS_OBJECTIVE, PREREQUISITE, LEARN_BEFORE).\n"
        "2. Rút trích Khái niệm Ngữ nghĩa (NLP Concept Extraction): Rút trích 1,799 nút ConceptTag độc lập, "
        "2,053 quan hệ HAS_CONCEPT và 6,428 quan hệ EVIDENCE_FOR nối khái niệm sang kỹ năng ESCO.\n"
        "3. Gán nhãn Quan hệ Năng lực LLM (LLM Verification Layer): LLM (Gemini 3.1 Flash-Lite, T=0) kiểm chứng ngữ cảnh "
        "bài học + CLO để phân loại thành TEACHES (cốt lõi) hoặc SUPPORTS (bổ trợ).\n"
        "4. Chuẩn hóa & Khử Xung đột (Pillar 1 Disambiguation): Xử lý ràng buộc C1-C2 (nếu vừa TEACHES vừa SUPPORTS thì giữ TEACHES; "
        "gán đúng hậu tố _SKILL hoặc _KNOWLEDGE theo metadata ESCO), khử 162 cạnh EVIDENCE_FOR trùng và 37 cạnh HAS_CONCEPT trùng."
    )

    doc.add_heading("2.3. Bảng thống kê quy mô Đồ thị Tri thức Nền (Neo4j Aura)", level=2)
    kg_headers = ["Thành phần", "Loại thực thể / Quan hệ", "Số lượng", "Ý nghĩa trong hệ thống"]
    kg_data = [
        ["Node", "ConceptTag", "1,799", "Thuật ngữ, khái niệm công nghệ cốt lõi rút trích từ đề cương"],
        ["Node", "Lesson (Bai)", "860", "Bài học chi tiết phân bố theo từng tuần của học phần"],
        ["Node", "Skill (KyNangESCO)", "692", "Kỹ năng và kiến thức chuẩn hóa theo khung tham chiếu ESCO"],
        ["Node", "CourseObjective (MucTieu)", "360", "Mục tiêu đào tạo tổng quát (Kiến thức, Kỹ năng, Tự chủ)"],
        ["Node", "CLO", "252", "Chuẩn đầu ra chi tiết của học phần (Course Learning Outcomes)"],
        ["Node", "Course (HocPhan)", "129", "Học phần thuộc toàn bộ chương trình đào tạo của cả 2 ngành"],
        ["Node", "CourseGroup (NhomHocPhan)", "79", "Khối kiến thức phân cấp (Đại cương, Cơ sở ngành, Chuyên ngành)"],
        ["Node", "Occupation (NgheNghiep)", "30", "Vị trí việc làm/nghề nghiệp mục tiêu theo chuẩn ESCO ICT"],
        ["Node", "Program (ChuongTrinhDaoTao)", "2", "CTĐT chuẩn: Hệ thống thông tin (7480104) và CNTT (7480201)"],
        ["Quan hệ", "HAS_CONCEPT & EVIDENCE_FOR", "8,481", "Mạng lưới ngữ nghĩa vi mô làm bằng chứng cho kỹ năng ESCO"],
        ["Quan hệ", "Cấu trúc đào tạo & Đề cương", "2,698", "BELONGS_TO, HAS_COURSE, HAS_LESSON, HAS_CLO, HAS_OBJECTIVE..."],
        ["Quan hệ", "Yêu cầu nghề nghiệp ESCO", "2,436", "REQUIRES_ESSENTIAL (846) và REQUIRES_OPTIONAL (1,590)"],
        ["Quan hệ", "Ánh xạ Học phần - ESCO", "563", "214 TEACHES_SKILL, 164 TEACHES_KNOWLEDGE, 28 SUPPORTS_SKILL, 157 SUPPORTS_KNOWLEDGE"]
    ]
    create_styled_table(doc, kg_headers, kg_data, [Inches(1.0), Inches(2.2), Inches(0.9), Inches(2.6)])

    # 3. GIAI ĐOẠN 2
    doc.add_heading("3. GIAI ĐOẠN 2: THẨM ĐỊNH CHUYÊN GIA & PHÂN TÍCH CON SỐ 14% LỖI", level=1)
    
    doc.add_paragraph(
        "Nhằm đảm bảo tính chính xác khoa học trước khi nạp dữ liệu huấn luyện mô hình học sâu đồ thị, "
        "nghiên cứu thiết kế một quy trình thẩm định nghiêm ngặt với sự tham gia của chuyên gia con người."
    )

    doc.add_heading("3.1. Thiết kế quy trình thẩm định 2 chuyên gia độc lập", level=2)
    doc.add_paragraph(
        "• Thành phần: 2 Chuyên gia độc lập (giảng viên chuyên ngành CNTT/HTTT có trên 5 năm kinh nghiệm) và "
        "1 Trưởng nhóm thẩm định (Lead Adjudicator).\n"
        "• Tập kiểm thử (Benchmark Set): Chọn 10 học phần đại diện cho đủ 3 tầng kiến thức: Cơ sở (BS6019, BS6042), "
        "Cốt lõi ngành (IT6204, SC6013, SC6200, SC6206, SC6229, SC6241), và Chuyên ngành sâu (IT6218, SC6237). "
        "Tổng cộng gồm 233 cặp liên kết ứng viên (Course - Skill).\n"
        "• Đánh giá mù (Blind Review): 2 chuyên gia nhận 2 file riêng biệt, chấm độc lập 1 (CÓ) hoặc 0 (KHÔNG) "
        "dựa trên đối soát chuẩn đầu ra đề cương với định nghĩa kỹ năng ESCO.\n"
        "• Đo lường độ đồng thuận: 194 cặp đồng thuận tuyệt đối (83.26%). Hệ số Cohen's Kappa đạt k = 0.6440 "
        "(mức Substantial Agreement theo chuẩn quốc tế Landis & Koch).\n"
        "• Hội chẩn (Adjudication): 39 cặp có bất đồng (16.74%) được đưa ra hội đồng thảo luận cùng Lead Adjudicator, "
        "mở file bằng chứng gốc review_candidates.csv để đối soát chi tiết và chốt nhãn chuẩn (Ground Truth)."
    )

    doc.add_heading("3.2. Tiêu chí phân định 4 loại quan hệ ánh xạ", level=2)
    crit_headers = ["Loại quan hệ", "Bản chất năng lực", "Tiêu chuẩn xác thực", "Ví dụ thực tế"]
    crit_data = [
        ["TEACHES_SKILL", "Kỹ năng thực hành cốt lõi", "Môn học trực tiếp rèn luyện, có bài thực hành và CLO khảo thí", "IT6218 (HQT CSDL) -> manage database security"],
        ["TEACHES_KNOWLEDGE", "Kiến thức lý thuyết nền tảng", "Môn học trực tiếp truyền thụ nguyên lý, mô hình toán học cốt lõi", "SC6206 (CSDL) -> relational database concepts"],
        ["SUPPORTS_SKILL", "Kỹ năng bổ trợ / phụ trợ", "Sinh viên sử dụng kỹ năng như công cụ phụ trợ để làm bài tập lớn", "IT6204 (PTTK HT) -> use presentation software"],
        ["SUPPORTS_KNOWLEDGE", "Kiến thức mở rộng / bối cảnh", "Kiến thức nền được nhắc lại hoặc là môi trường ứng dụng", "SC6237 (Big Data) -> cloud technologies"]
    ]
    create_styled_table(doc, crit_headers, crit_data, [Inches(1.6), Inches(1.5), Inches(1.9), Inches(1.8)])

    doc.add_heading("3.3. Ma trận nhầm lẫn (Confusion Matrix) và Bản chất con số 14%", level=2)
    doc.add_paragraph(
        "Kết quả đánh giá mô hình phân loại trên tập benchmark 10 học phần (233 cặp) đối chiếu với Ground Truth chuyên gia:"
    )

    cm_headers = ["Chỉ số", "Giá trị thực tế", "Công thức toán học", "Ý nghĩa học thuật"]
    cm_data = [
        ["True Positives (TP)", "78", "Mô hình = 1, Chuyên gia = 1", "Số liên kết đúng mà mô hình phát hiện chính xác"],
        ["False Positives (FP)", "13", "Mô hình = 1, Chuyên gia = 0", "Số liên kết sai mà mô hình gán nhầm (Nhiễu)"],
        ["False Negatives (FN)", "56", "Mô hình = 0, Chuyên gia = 1", "Số liên kết đúng mà mô hình bị bỏ sót"],
        ["True Negatives (TN)", "86", "Mô hình = 0, Chuyên gia = 0", "Số liên kết không liên quan được mô hình từ chối đúng"],
        ["Precision (Độ chính xác)", "85.71% (~86%)", "TP / (TP + FP) = 78 / 91", "Tỷ lệ các liên kết do mô hình đưa ra là chuẩn xác"],
        ["Tỷ lệ lỗi (Error Rate)", "14.29% (~14%)", "FP / (TP + FP) = 13 / 91 = 1 - P", "Tỷ lệ sai sót của mô hình cần chuyên gia lọc bỏ"],
        ["Recall (Độ bao phủ)", "58.21%", "TP / (TP + FN) = 78 / 134", "Tỷ lệ kỹ năng thực tế được mô hình bao phủ"],
        ["F1-Score", "69.33%", "2 * P * R / (P + R)", "Điểm điều hòa cân bằng giữa Precision và Recall"]
    ]
    create_styled_table(doc, cm_headers, cm_data, [Inches(1.5), Inches(1.0), Inches(1.8), Inches(2.2)])

    doc.add_heading("3.4. Phân loại 13 lỗi False Positive (FP) và 3 ví dụ thực tế", level=2)
    doc.add_paragraph(
        "Toàn bộ 13 lỗi FP (tương ứng tỷ lệ lỗi 14%) được phân tích thành 3 nhóm nguyên nhân rõ ràng:\n"
        "1. Bẫy từ khóa bề mặt / Đa nghĩa (38.5% - 5/13 lỗi): LLM bắt gặp từ ngữ trùng lặp nhưng ngữ cảnh thực tế khác biệt.\n"
        "   • Ví dụ: Môn PTTK Hệ thống (IT6204) có bài vẽ sơ đồ UML (Use Case, Sequence Diagram) -> LLM gán nhầm sang 'deliver visual presentation of data' (trực quan hóa dữ liệu thống kê). Chuyên gia bác bỏ vì vẽ sơ đồ luồng phần mềm khác với vẽ biểu đồ cột/đường xu hướng dữ liệu.\n"
        "2. Kỹ năng quá rộng / Vượt quá chuẩn đào tạo đại học (38.5% - 5/13 lỗi): Kỹ năng thực hành ở mức bài tập sinh viên bị suy diễn thành nghiệp vụ cấp tổ chức.\n"
        "   • Ví dụ: Môn Nhập môn NCKH (BS6019) có xử lý bảng số liệu bài tập sinh viên -> LLM gán sang 'manage research data'. Chuyên gia bác bỏ vì chuẩn ESCO đòi hỏi năng lực quản trị dữ liệu khoa học mở (Open Science), siêu dữ liệu và lưu trữ dài hạn cấp viện/trường.\n"
        "3. Nhầm lẫn ranh giới nghiệp vụ chuyên ngành (23.0% - 3/13 lỗi): Kỹ năng thuộc chuyên ngành hẹp khác bị gán cho môn học cơ sở.\n"
        "   • Ví dụ: Môn Kiểm thử phần mềm (SC6241) có 1 tiết giới thiệu bảo mật web cơ bản -> LLM gán sang 'perform ICT security testing'. Chuyên gia bác bỏ vì chuẩn ESCO yêu cầu năng lực kiểm thử thâm nhập (Penetration Testing) và an ninh mạng - thuộc chuyên ngành An toàn thông tin."
    )

    add_callout(
        doc,
        "Khẳng định Tính Đại diện của Con số 14% trước Hội đồng",
        "Con số Precision 85.7% (tỷ lệ lỗi 14%) được đo lường chính xác trên tập benchmark 10 học phần đại diện (233 cặp liên kết). "
        "Nghiên cứu không ngoại suy con số này cho 100% toàn bộ đồ thị vì việc thẩm định thủ công hàng chục nghìn cạnh là bất khả thi. "
        "Tuy nhiên, do tập 10 học phần bao phủ đủ 3 tầng kiến thức, con số 14% là ước lượng thực nghiệm đáng tin cậy về biên độ sai sót "
        "của mô hình trước khi được tinh lọc và nạp vào đồ thị."
    )

    # 4. GIAI ĐOẠN 3
    doc.add_heading("4. GIAI ĐOẠN 3: BÙ ĐẮP TRI THỨC BẰNG HỌC SÂU ĐỒ THỊ (COMPGCN)", level=1)
    doc.add_paragraph(
        "Do đề cương môn học thường ngắn gọn và cô đọng, nhiều kỹ năng thực tế sinh viên tích lũy được không xuất hiện tường minh "
        "trong văn bản. CompGCN giải quyết bài toán Dự đoán liên kết (Link Prediction) nhằm phát hiện các quan hệ tiềm ẩn này."
    )

    doc.add_heading("4.1. Kiến trúc mô hình CompGCN + RotatE", level=2)
    doc.add_paragraph(
        "• Biểu diễn đặc trưng đa phương thức: Văn bản (tên, mô tả, nội dung bài học) được mã hóa thành vector 384 chiều bằng SBERT "
        "(paraphrase-multilingual-MiniLM-L12-v2); Loại thực thể được mã hóa One-hot; Tín chỉ chuẩn hóa MinMax [0, 1].\n"
        "• CompGCN Encoder: Nhúng đồng thời cả vector nút láng giềng và vector loại quan hệ thông qua toán tử hợp thành phi tham số "
        "(Non-parametric Composition Operator), giải quyết triệt để vấn đề mất mát thông tin loại cạnh trong GNN truyền thống.\n"
        "• RotatE Decoder: Mô hình hóa quan hệ như một phép xoay trong không gian số phức từ vector học phần sang vector kỹ năng ESCO, "
        "bắt trọn các tính chất logic quan trọng như đối xứng, bất đối xứng, và bắc cầu.\n"
        "• Giao thức thực nghiệm nghiêm ngặt (Anti-Cherry-Picking Protocol): 5-Fold Cross Validation, Negative Sampling tỷ lệ 1:3 và 1:5."
    )

    doc.add_heading("4.2. Kết quả suy luận đồ thị", level=2)
    doc.add_paragraph(
        "Mô hình CompGCN đã dự đoán bổ sung thành công 1,136 liên kết tiềm ẩn có độ tin cậy cao (predicted: true) nối học phần "
        "với kỹ năng ESCO. Toàn bộ đồ thị tri thức hợp nhất được mở rộng từ 14,118 lên 15,200 Triples, bù đắp triệt để độ thưa thớt dữ liệu."
    )

    # 5. GIAI ĐOẠN 4
    doc.add_heading("5. GIAI ĐOẠN 4: HỆ THỐNG GỢI Ý HỌC PHẦN ĐỊNH HƯỚNG NGHỀ NGHIỆP", level=1)
    doc.add_paragraph(
        "Hệ thống gợi ý (Career-Driven Recommender) đóng vai trò ứng dụng đầu cuối, biến đồ thị tri thức thành công cụ hỗ trợ "
        "sinh viên xây dựng lộ trình học tập tối ưu."
    )

    doc.add_heading("5.1. Thuật toán xử lý 3 bước", level=2)
    doc.add_paragraph(
        "1. Phân tích Khoảng trống Kỹ năng (Skill Gap Analysis - Chỉ số R2/R3):\n"
        "   Hệ thống trích xuất tập kỹ năng thiết yếu mà nghề mục tiêu đòi hỏi (REQUIRES_ESSENTIAL), trừ đi các kỹ năng sinh viên "
        "đã tích lũy được từ các môn đã hoàn thành -> Thu được tập kỹ năng còn thiếu S_gap.\n\n"
        "2. Xếp hạng Học phần Bù đắp (Career Relevance Scoring):\n"
        "   Mỗi môn học chưa học được tính điểm dựa trên độ phủ kỹ năng thiếu trong S_gap. Quan hệ TEACHES được gán trọng số cao hơn SUPPORTS; "
        "cạnh quan sát (chuẩn tắc) có độ tin cậy cao hơn cạnh dự đoán CompGCN.\n\n"
        "3. Ràng buộc Học thuật & Sắp xếp Topo (Topological Prerequisite Solver):\n"
        "   Tự động truy vết ngược cây quan hệ tiên quyết (PREREQUISITE, LEARN_BEFORE). Nếu môn chuyên sâu được đề xuất mà môn tiên quyết "
        "chưa học, hệ thống tự động kéo môn tiên quyết vào lộ trình và sắp xếp thứ tự học kỳ hợp lệ, tuân thủ giới hạn 15-20 tín chỉ/kỳ."
    )

    doc.add_heading("5.2. Đầu ra Lộ trình học tập Cá nhân hóa & Minh bạch (Explainability)", level=2)
    doc.add_paragraph(
        "Hệ thống xuất bản danh sách các môn học tự chọn theo từng học kỳ kèm giải thích minh bạch: "
        "Môn học được chọn để bù đắp kỹ năng cụ thể nào của nghề mục tiêu, và kỹ năng đó được chứng minh bằng bài học nào, "
        "chuẩn đầu ra nào trong đề cương chi tiết."
    )

    # Save DOCX
    out_docx = Path(r"d:\NCKH_2026\src\BAO_CAO_TOAN_CANH_QUY_TRINH_DU_LIEU_NCKH_2026.docx")
    doc.save(out_docx)
    print(f"✓ Đã tạo thành công tập tin Word: {out_docx}")

    # Also export Markdown
    out_md = Path(r"d:\NCKH_2026\src\BAO_CAO_TOAN_CANH_QUY_TRINH_DU_LIEU_NCKH_2026.md")
    md_content = f"""# BÁO CÁO TOÀN CẢNH QUY TRÌNH HỆ THỐNG VÀ DÒNG CHẢY DỮ LIỆU
## ĐỀ TÀI NCKH 2026: XÂY DỰNG ĐỒ THỊ TRI THỨC ĐÀO TẠO, BÙ ĐẮP NĂNG LỰC NGHỀ NGHIỆP COMPGCN VÀ GỢI Ý HỌC PHẦN

---

### 1. TỔNG QUAN HỆ THỐNG VÀ ĐỊNH VỊ BÀI TOÁN

Nghiên cứu giải quyết bài toán cốt lõi: Làm thế nào để tự động hóa và tối ưu hóa việc cá nhân hóa lộ trình học tập của sinh viên đại học gắn liền với yêu cầu năng lực thực tế của thị trường lao động. Hệ thống gồm 4 giai đoạn liên hoàn:

| Phân hệ | Tên thành phần | Nhiệm vụ cốt lõi | Quy mô dữ liệu chính |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1** | Xây dựng Đồ thị Tri thức Nền | Trích xuất CTĐT, đề cương chi tiết và ánh xạ kỹ năng chuẩn Châu Âu ESCO | 129 môn học, 4,203 Nodes, 14,118 Triples |
| **Giai đoạn 2** | Thẩm định Chuyên gia Độc lập | Kiểm định khoa học tập liên kết với sự tham gia của 2 chuyên gia con người | 10 môn benchmark, 233 cặp, Kappa = 0.644, Precision = 85.7% |
| **Giai đoạn 3** | Học sâu Đồ thị (CompGCN) | Dự đoán liên kết tiềm ẩn đa quan hệ trong không gian số phức RotatE | +1,136 cạnh tiềm ẩn mới, mở rộng đồ thị lên 15,200 Triples |
| **Giai đoạn 4** | Hệ thống Gợi ý Cá nhân hóa | Phân tích khoảng trống kỹ năng (Skill Gap) và sắp xếp lộ trình theo ràng buộc topo | Gợi ý gói môn học tối ưu từng kỳ kèm báo cáo giải thích minh bạch |

> **Định nghĩa Toán học Đồ thị Tri thức Không đồng nhất (HKG)**:  
> Đồ thị $\\mathcal{{G}} = (\\mathcal{{V}}, \\mathcal{{E}}, \\mathcal{{R}})$ gồm:  
> • **Tập đỉnh $\\mathcal{{V}}$ (Nodes)**: 9 loại thực thể (`Program`, `CourseGroup`, `Course`, `CourseObjective`, `CLO`, `Lesson`, `Skill`, `Occupation`, `ConceptTag`).  
> • **Tập cạnh $\\mathcal{{E}}$ (Edges)**: 15,200 cạnh liên kết phản ánh cấu trúc đào tạo và quan hệ năng lực.  
> • **Tập quan hệ $\\mathcal{{R}}$ (Relations)**: 16 loại quan hệ học thuật và ánh xạ nghề nghiệp.

---

### 2. GIAI ĐOẠN 1: XÂY DỰNG ĐỒ THỊ TRI THỨC NỀN & ÁNH XẠ ESCO

#### 2.1. Phân bổ và cơ cấu học phần
- Tổng 129 học phần hợp nhất từ 2 CTĐT (HTTT `7480104` - 117 môn; CNTT `7480201` - 116 môn).
- **72 học phần có đề cương chi tiết**: Trích xuất thành công 100% Mô tả, Bài học (860 bài) và Chuẩn đầu ra (252 CLO).
- **57 học phần đại cương (Non-IT)**: Giáo dục thể chất (32), Quốc phòng (4), Ngoại ngữ (20), Khởi nghiệp (1) chỉ quản lý trong khung CTĐT do nhà trường ban hành.
- **104 môn chung** cả 2 ngành; **13 môn đặc thù HTTT**; **12 môn đặc thù CNTT**.

#### 2.2. Bảng thống kê quy mô Đồ thị Tri thức Nền (Neo4j Aura)
- **4,203 Thực thể (Nodes)**:
  - `ConceptTag`: 1,799
  - `Lesson` (Bài học): 860
  - `Skill` (Kỹ năng ESCO): 692
  - `CourseObjective` (Mục tiêu): 360
  - `CLO` (Chuẩn đầu ra): 252
  - `Course` (Học phần): 129
  - `CourseGroup` (Nhóm môn): 79
  - `Occupation` (Nghề nghiệp ESCO): 30
  - `Program` (CTĐT): 2
- **14,118 Quan hệ (Triples)**:
  - `HAS_CONCEPT` (2,053) + `EVIDENCE_FOR` (6,428) = 8,481 cạnh ngữ nghĩa vi mô
  - Cấu trúc đào tạo & đề cương: 2,698 cạnh (`HAS_COURSE`, `BELONGS_TO`, `HAS_LESSON`, `HAS_CLO`, `HAS_OBJECTIVE`, `SUPPORTS_CLO`, `PREREQUISITE`, `LEARN_BEFORE`)
  - Yêu cầu nghề nghiệp ESCO: 2,436 cạnh (`REQUIRES_ESSENTIAL` 846, `REQUIRES_OPTIONAL` 1,590)
  - Ánh xạ Học phần - Kỹ năng ESCO chuẩn tắc: **563 cạnh** (`214 TEACHES_SKILL`, `164 TEACHES_KNOWLEDGE`, `28 SUPPORTS_SKILL`, `157 SUPPORTS_KNOWLEDGE`)

---

### 3. GIAI ĐOẠN 2: THẨM ĐỊNH CHUYÊN GIA & PHÂN TÍCH CON SỐ 14% LỖI

#### 3.1. Thiết kế quy trình thẩm định 2 chuyên gia độc lập
- **Thành phần**: 2 Chuyên gia độc lập (giảng viên CNTT/HTTT > 5 năm kinh nghiệm) và 1 Trưởng nhóm thẩm định (Lead Adjudicator).
- **Tập kiểm thử**: 10 học phần đại diện 3 tầng (233 cặp liên kết).
- **Đánh giá mù (Blind Review)**: 2 chuyên gia chấm độc lập 1 (CÓ) hoặc 0 (KHÔNG).
- **Độ đồng thuận**: 194 cặp đồng thuận tuyệt đối (83.26%). Hệ số **Cohen's Kappa $\\kappa = 0.6440$** (mức Substantial Agreement).
- **Hội chẩn (Adjudication)**: 39 cặp bất đồng (16.74%) được hội chẩn cùng Lead Adjudicator, mở toàn văn đề cương để chốt nhãn chuẩn (`gold_dataset_final.csv`).

#### 3.2. Ma trận nhầm lẫn (Confusion Matrix) và Bản chất con số 14%

| Chỉ số | Giá trị | Công thức | Ý nghĩa |
| :--- | :---: | :---: | :--- |
| **True Positives (TP)** | **78** | Model=1, Expert=1 | Số liên kết đúng được mô hình phát hiện chính xác |
| **False Positives (FP)** | **13** | Model=1, Expert=0 | Số liên kết sai mà mô hình gán nhầm (Nhiễu) |
| **False Negatives (FN)** | **56** | Model=0, Expert=1 | Số liên kết đúng bị mô hình bỏ sót |
| **True Negatives (TN)** | **86** | Model=0, Expert=0 | Số liên kết không liên quan được từ chối đúng |
| **Precision** | **85.71% (~86%)** | $TP / (TP + FP) = 78 / 91$ | Tỷ lệ liên kết do mô hình đưa ra là chuẩn xác |
| **Tỷ lệ lỗi ($1 - P$)** | **14.29% (~14%)** | $FP / (TP + FP) = 13 / 91$ | Tỷ lệ sai sót của mô hình cần chuyên gia lọc bỏ |
| **Recall** | **58.21%** | $TP / (TP + FN) = 78 / 134$ | Tỷ lệ kỹ năng thực tế được mô hình bao phủ |
| **F1-Score** | **69.33%** | $2PR / (P + R)$ | Điểm điều hòa cân bằng giữa Precision và Recall |

#### 3.3. Phân loại 13 lỗi False Positive (FP) và 3 ví dụ thực tế
1. **Bẫy từ khóa bề mặt / Đa nghĩa (38.5% - 5/13 lỗi)**:
   - *Ví dụ*: Môn PTTK Hệ thống (`IT6204`) vẽ sơ đồ UML $\\rightarrow$ LLM gán nhầm sang `deliver visual presentation of data` (trực quan hóa dữ liệu thống kê). Chuyên gia bác bỏ vì vẽ sơ đồ phần mềm khác với vẽ biểu đồ thống kê.
2. **Kỹ năng vượt quá phạm vi môn học (38.5% - 5/13 lỗi)**:
   - *Ví dụ*: Môn Nhập môn NCKH (`BS6019`) có xử lý bảng số liệu bài tập lớn $\\rightarrow$ LLM gán sang `manage research data`. Chuyên gia bác bỏ vì chuẩn ESCO đòi hỏi năng lực quản trị dữ liệu khoa học mở cấp viện/trường.
3. **Nhầm lẫn ranh giới chuyên ngành (23.0% - 3/13 lỗi)**:
   - *Ví dụ*: Môn Kiểm thử phần mềm (`SC6241`) có 1 tiết giới thiệu bảo mật web $\\rightarrow$ LLM gán sang `perform ICT security testing`. Chuyên gia bác bỏ vì chuẩn ESCO yêu cầu năng lực kiểm thử thâm nhập (Penetration Testing) thuộc chuyên ngành An toàn thông tin.

---

### 4. GIAI ĐOẠN 3: BÙ ĐẮP TRI THỨC BẰNG HỌC SÂU ĐỒ THỊ (COMPGCN)

- **Biểu diễn đặc trưng**: SBERT 384d (text) + One-hot (loại đỉnh) + MinMax (tín chỉ, kỳ học).
- **CompGCN Encoder**: Nhúng đồng thời cả vector nút láng giềng và vector loại quan hệ qua toán tử hợp thành phi tham số (Non-parametric Composition Operator).
- **RotatE Decoder**: Mô hình hóa quan hệ như phép xoay trong không gian số phức $\\mathbb{{C}}^d$, bắt trọn các tính chất đối xứng, bất đối xứng và bắc cầu.
- **Thực nghiệm**: 5-Fold Cross Validation + Negative Sampling (1:3 và 1:5).
- **Kết quả**: Dự đoán thêm **1,136 liên kết tiềm ẩn mới** (`predicted: true`), nâng tổng quy mô đồ thị lên **15,200 Triples**.

---

### 5. GIAI ĐOẠN 4: HỆ THỐNG GỢI Ý HỌC PHẦN ĐỊNH HƯỚNG NGHỀ NGHIỆP

1. **Phân tích Khoảng trống Kỹ năng (Skill Gap Analysis - R2/R3)**: Trích xuất kỹ năng thiết yếu của nghề mục tiêu trừ đi kỹ năng sinh viên đã tích lũy $\\rightarrow$ Tập kỹ năng còn thiếu $\\mathcal{{S}}_{{gap}}$.
2. **Xếp hạng Môn học Bù đắp (Career Relevance Scoring)**: Chấm điểm môn học theo độ phủ $\\mathcal{{S}}_{{gap}}$, ưu tiên TEACHES > SUPPORTS và cạnh quan sát > cạnh dự đoán CompGCN.
3. **Ràng buộc Học thuật & Sắp thứ tự Topo (Topological Prerequisite Solver)**: Tự động truy vết và kéo các môn tiên quyết chưa học vào lộ trình, sắp xếp thứ tự học kỳ hợp lệ (15-20 tín chỉ/kỳ).
4. **Đầu ra Minh bạch (Explainable Recommendation)**: Cung cấp lộ trình học tập cá nhân hóa kèm bằng chứng dẫn chứng trực tiếp từ bài học và chuẩn đầu ra của môn học.
"""
    out_md.write_text(md_content, encoding="utf-8")
    print(f"✓ Đã tạo thành công tập tin Markdown: {out_md}")

if __name__ == "__main__":
    build_docx_and_md()
