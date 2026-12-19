# Bố cục bài báo nghiên cứu khoa học

> Quy ước: mọi số liệu để dạng `[CẦN BỔ SUNG]` cho tới khi có kết quả chạy thật. Không ước lượng, không claim "đầu tiên", "tuyệt đối". Đây là nghiên cứu xây dựng tập dữ liệu/đồ thị tri thức có LLM và các mô hình NLP hỗ trợ; không phải nghiên cứu huấn luyện một mô hình tổng quát cho mọi nghề.

## Tiêu đề (đề xuất)
- **VI:** Ánh xạ có bằng chứng từ chuẩn đầu ra học phần đến kỹ năng ESCO bằng truy xuất lai, xếp hạng lại và xác thực chéo: xây dựng đồ thị tri thức trên Neo4j
- **EN:** Evidence-Based Mapping of Course Learning Outcomes to ESCO Skills via Hybrid Retrieval, Reranking and Cross-Verification: A Neo4j Knowledge Graph

**Tác giả, đơn vị, email liên hệ:** `[CẦN BỔ SUNG]`

---

## Tóm tắt (Abstract) — 150–250 từ
Cấu trúc 5 câu: (1) Bối cảnh/vấn đề → (2) Quy trình hỗ trợ tạo tập dữ liệu → (3) Phạm vi CTĐT, danh mục nghề ESCO và mẫu liên kết được chuyên gia đánh giá → (4) Chỉ số chất lượng của các liên kết trong phạm vi đó (Precision/Recall/F1 hoặc Recall@K khi phù hợp, CI nếu đã tính hợp lệ) → (5) Giới hạn, không khái quát sang nghề/CTĐT ngoài phạm vi.

**Từ khóa:** đồ thị tri thức; chương trình đào tạo; ESCO; mô hình ngôn ngữ lớn; truy xuất lai; Neo4j.

---

## 1. Giới thiệu (~1 trang)
1.1 Bối cảnh: CTĐT và thị trường lao động lệch pha; đối chiếu thủ công tốn công, khó lặp lại.
1.2 Khoảng trống nghiên cứu: ánh xạ nhãn tự động chưa có bằng chứng truy vết được; lớp quyết định phụ thuộc LLM.
1.3 Câu hỏi nghiên cứu:
- **RQ1:** Các thành phần truy xuất, xếp hạng và xác thực hỗ trợ chất lượng tập liên kết học phần–ESCO được tạo ra như thế nào trong phạm vi dữ liệu nghiên cứu, so với các cấu hình đối chiếu?
- **RQ2:** Lớp quy tắc Cypher có làm kết quả ổn định, truy vết được hơn dùng trực tiếp đầu ra LLM không?
- **RQ3:** Tập dữ liệu/đồ thị được xây dựng cho phép mô tả độ phủ và khoảng trống kỹ năng của CTĐT đối với 30 nghề ESCO đã chọn ra sao?

1.4 Đóng góp (3 ý): (i) tập dữ liệu/đồ thị tri thức được xây dựng với quy trình hỗ trợ bằng LLM và truy xuất; (ii) lược đồ KG có provenance để kiểm tra nguồn gốc liên kết; (iii) mô tả độ phủ/khoảng trống trên danh mục nghề ESCO được xác định trước.
1.5 Phạm vi: nêu rõ bài **không** đề xuất thuật toán retrieval mới, không huấn luyện mô hình dự đoán tổng quát cho mọi nghề, không tuyên bố tổng quát hóa ra ngoài CTĐT/danh mục ESCO đã chọn, không đánh giá năng lực thật của sinh viên hoặc xác nhận độc lập nhu cầu tuyển dụng.
1.6 Cấu trúc bài báo (1–2 câu).

## 2. Nghiên cứu liên quan (~1 trang)
2.1 Ánh xạ CTĐT/đề cương sang chuẩn kỹ năng (ESCO, O*NET).
2.2 Hybrid retrieval, RRF, CrossEncoder, RAG.
2.3 LLM trích xuất thông tin kết hợp tầng hình thức (bài legal HUST).
2.4 KG trong giáo dục và student model (Grubišić) — chỉ nêu như hướng liên quan.
2.5 **Bảng so sánh** các dòng nghiên cứu theo tiêu chí: dùng LLM / KG / bằng chứng truy vết / đánh giá mức cạnh. Chốt bằng khoảng trống mà bài này lấp.

## 3. Phương pháp (~3 trang — phần cốt lõi)
3.1 **Bài toán hình thức:** ký hiệu `C, E(c), S, O, Ess(o), Opt(o), T`; độ phủ `Cov(o) = |{s ∈ Ess(o): ∃c,(c,s)∈T, tier(c,s) ≥ τ}| / |Ess(o)|`.
3.2 **Tổng quan kiến trúc** (Hình 1): pipeline 6 giai đoạn; nêu rõ phần nào do LLM, phần nào do quy tắc quyết định.
3.3 **Lược đồ KG** (Hình 2, Bảng 1): cấu trúc CTĐT; chuẩn ESCO; cầu nối (`ConceptTag`, `EVIDENCE_FOR`, `TEACHES_*`); thuộc tính provenance trên cạnh (`retrieval_score`, `rerank_score`, `validation_confidence`, `evidence_sources`, `matched_mentions`, `llm_reasoning`, `tier`).
3.4 **Tiền xử lý và trích xuất concept:** evidence unit (CLO, bài), prefix ngữ cảnh, bước dịch Việt → Anh, prompt trích xuất (Bảng prompt), chuẩn hóa.
3.5 **Truy xuất lai** (Thuật toán 1): BM25 + FAISS, RRF `score(k) = Σ_r 1/(RRF_K + rank_r(k))`, tham số K.
3.6 **Xếp hạng lại và xác thực** (Thuật toán 2): điểm CrossEncoder, hai ngưỡng `τ_acc`/`τ_rej`, vùng xám, LLM-judge (model khác model trích xuất), mẫu duyệt tay.
3.7 **Hậu xử lý:** gộp bằng chứng, điểm cuối `α·rerank + β·validation_conf + γ·đa dạng nguồn`, phân loại skill/knowledge theo `skill_type` ESCO (không do LLM chọn).
3.8 **Lớp quy tắc Cypher** (Bảng quy tắc): R1 phân tầng cạnh; R2 độ phủ theo nghề; R3 khoảng trống; R4 nhất quán. Kèm một đoạn Cypher mẫu; bàn về giả định closed-world.

## 4. Thiết lập thực nghiệm (~1 trang)
4.1 **Dữ liệu** (Bảng thống kê): số học phần, CLO, bài, concept, cạnh, nghề, kỹ năng ESCO; tiêu chí chọn 30 nghề; xử lý essential/optional.
4.2 **Tập nhãn tham chiếu và mẫu đánh giá:** mô tả cách tạo tập liên kết tham chiếu, pooling các ứng viên và quy trình chuyên gia đánh giá mù; chỉ báo Cohen's κ khi có ít nhất hai người gán nhãn độc lập trên cùng mẫu. Đây là đánh giá chất lượng đầu ra trong phạm vi tập dữ liệu, không phải phép đo khả năng khái quát cho mọi nghề.
4.3 **Baseline:** B1 LLM-only, B2 BM25, B3 FAISS, B4 hybrid RRF, B5 hybrid + CrossEncoder, B6 full.
4.4 **Chỉ số:** Recall@K, MRR (retrieval); Precision/Recall/F1 mức cạnh; bootstrap CI 95%; chi phí duyệt tay.
4.5 **Chi tiết cài đặt:** tên/phiên bản thành phần hỗ trợ, `RRF_K`, Top-K, `RERANK_THRESHOLD_*`, ngày chạy và môi trường. Không mô tả train/test split nếu không có bước huấn luyện. Nếu tham số được chọn sau khi xem nhãn đánh giá, công bố đây là kết quả phát triển/thăm dò; không dùng cùng mẫu để tuyên bố độ chính xác độc lập.

## 5. Kết quả và phân tích (~2 trang)
5.1 Retrieval: Recall@K, MRR của B2/B3/B4 (Bảng 3).
5.2 Ablation B1→B6 (Bảng 4) — trả lời RQ1.
5.3 Tác động của xác thực và chi phí duyệt tay: số cạnh bị loại, tỷ lệ cứu đúng, tỷ lệ loại nhầm; κ người–LLM-judge (Bảng 5).
5.4 Thí nghiệm lớp quy tắc Cypher: kết quả khi có/không có R1–R4 — trả lời RQ2.
5.5 Thống kê KG sau khi dựng.
5.6 Độ phủ 30 nghề: heatmap nghề × nhóm kỹ năng (Hình 3), danh sách khoảng trống lớn nhất — trả lời RQ3.
5.7 Case study truy vết: CLO → Bài → ConceptTag → KyNangESCO, kèm câu Cypher (Hình 4).
5.8 Phân tích lỗi: False Positive (ngữ cảnh, đa nghĩa), False Negative (OOV, diễn đạt gián tiếp), lỗi dịch, concept quá rộng so với kỹ năng ESCO.

## 6. Thảo luận và giới hạn (~0,5 trang)
- Diễn giải kết quả theo từng RQ.
- Giới hạn: một CTĐT và một danh mục 30 nghề ESCO được chọn; phụ thuộc chất lượng đề cương và bước dịch; pool nhãn tham chiếu hữu hạn có thể chưa bao phủ mọi liên kết hợp lệ; độ phủ theo văn bản không phải năng lực thật hay kiểm chứng thị trường lao động.
- Mối đe dọa tính hợp lệ: độ tin cậy của quy trình gán nhãn và phạm vi bao phủ của mẫu; không diễn giải kết quả như khả năng tổng quát của mô hình sang nghề hoặc CTĐT khác.

## 7. Kết luận và hướng phát triển (~0,3 trang)
- Tóm tắt kết quả định lượng, nhắc lại phạm vi.
- Hướng phát triển: nhiều CTĐT, chọn kỹ năng đại diện cho kiểm tra đầu vào (khi có dữ liệu sinh viên), đối chiếu với đánh giá nhà tuyển dụng.

## Lời cảm ơn / Tuyên bố đạo đức & dữ liệu
Nguồn kinh phí, đề tài; tính sẵn sàng của mã nguồn/dữ liệu; chính sách dùng API LLM.

## Tài liệu tham khảo
ESCO; RRF (Cormack et al.); BM25; FAISS; Sentence-BERT/CrossEncoder; RAG (Lewis et al.); bài legal HUST; Grubišić et al. 2020; Hogan et al. (Knowledge Graphs).

## Phụ lục
A. Prompt đầy đủ (trích xuất, LLM-judge). B. Tham số cấu hình. C. Truy vấn Cypher R1–R4. D. Hướng dẫn chú thích gold standard.

---

## Danh mục hình/bảng

| Mã | Nội dung | Mục |
|---|---|---|
| Hình 1 | Kiến trúc pipeline 6 giai đoạn | 3.2 |
| Hình 2 | Lược đồ KG ba tầng | 3.3 |
| Hình 3 | Heatmap độ phủ nghề × nhóm kỹ năng | 5.6 |
| Hình 4 | Case study truy vết bằng Cypher | 5.7 |
| Bảng 1 | Thuộc tính node/cạnh | 3.3 |
| Bảng 2 | Thống kê dữ liệu | 4.1 |
| Bảng 3 | Retrieval (Recall@K, MRR) | 5.1 |
| Bảng 4 | Ablation B1–B6 (P/R/F1 + CI) | 5.2 |
| Bảng 5 | Hiệu quả bước xác thực + κ | 5.3 |

## Checklist trước khi nộp
- [ ] Chốt Layer 5: LLM-judge (model khác model trích xuất) + mẫu người duyệt
- [ ] Gold standard + Cohen's κ
- [ ] Nếu có hiệu chỉnh tham số dựa trên nhãn, tách riêng mẫu hiệu chỉnh và mẫu báo cáo; nếu không, mô tả rõ đây là đánh giá chất lượng tập dữ liệu trong phạm vi đã chọn
- [ ] Mọi con số lấy từ lần chạy thật
- [ ] Sửa câu overclaim ("tuyệt đối", "vô cùng ổn định", "kết lai" → "kết hợp")
- [ ] Giới hạn nêu cả trong Tóm tắt
