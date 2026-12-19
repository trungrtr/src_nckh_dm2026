# Báo Cáo Kiến Trúc Hệ Thống: Recommender Module V2

## 1. Tổng Quan Hệ Thống (System Overview)
**Recommender Module V2** là một lõi thuật toán đóng vai trò phân tích, tính toán và đề xuất lộ trình học tập tối ưu, được cá nhân hóa cho từng sinh viên đại học. Thay vì xếp lịch một cách cứng nhắc theo mẫu chung, hệ thống áp dụng các kỹ thuật cấu trúc dữ liệu đồ thị (**Knowledge Graph**) và thuật toán định tuyến (**Backward Chaining**, **Topological Sort**) để sinh ra các lộ trình tối ưu đáp ứng cả hai điều kiện:
1. **Tuân thủ tuyệt đối chuẩn đầu ra và quy định tín chỉ** của Khung chương trình đào tạo (CTĐT).
2. **Hỗ trợ tối đa mục tiêu định hướng nghề nghiệp** của cá nhân sinh viên bằng cách ưu tiên dồn các môn học bổ trợ kỹ năng lên các học kỳ sớm hơn.

Hệ thống được thiết kế dưới dạng **Multi-objective Optimization** (Tối ưu hóa đa mục tiêu), cùng lúc sinh ra 3 phương án lộ trình khác nhau (Chuyên sâu nghề nghiệp, Đúng tiến độ CTĐT, Cân bằng tải) để sinh viên có quyền lựa chọn.

---

## 2. Kiến Trúc Dữ Liệu & Thành Phần (Data Architecture)

Kiến trúc Recommender Module V2 được xây dựng từ các thành phần mô-đun (Modularity) để dễ dàng bảo trì và mở rộng:

### 2.1. Cấu trúc thư mục lõi (`core/`)
- **`models.py` & `evidence.py`**: Định nghĩa cấu trúc dữ liệu (Data Classes) như `HocPhan`, `StudentProfile`, `PlacementDecision`, hệ thống phân lớp `Tier` và cơ chế sinh lý do gợi ý tự động (Evidence Generation).
- **`backward_chainer.py`**: Chứa thuật toán duyệt ngược trên đồ thị (Backward Traversal) từ các môn cốt lõi (Anchors) để tìm ra hệ thống các môn bổ trợ kỹ năng.
- **`backtracking_sequencer.py`**: Bộ não xếp lịch (Topological Sequencer), giải quyết các bài toán đóng gói (Bin-packing) để nhét các môn học vào từng học kỳ sao cho không vi phạm luật tín chỉ.
- **`sequencing.py` / `validator.py`**: Lọc lỗi vòng lặp (Cycles) trong đồ thị tiên quyết và xây dựng Directed Acyclic Graph (DAG) chuẩn.

### 2.2. Nguồn dữ liệu đầu vào (Input Sources)
1. **Khung CTĐT (Nodes & Groups)**: File `HocPhan.csv` và `NhomHocPhan.csv` định nghĩa số tín chỉ, học kỳ gợi ý và cấu trúc nhóm (chuyên ngành bắt buộc, tự chọn tự do, nhóm ngoại ngữ).
2. **Knowledge Graph (Edges)**: File `rel_TIEN_QUYET.csv`, `rel_HOC_TRUOC.csv` tạo ra các ràng buộc cứng (Hard edges) về trình tự học. Các file quan hệ cấp cao (`rel_TEACHES_SKILL`, `rel_REQUIRES...`) tạo ra liên kết mềm (Soft edges) đánh giá mức độ tương quan nghề nghiệp.
3. **IWSPS Score Matrix**: Một bảng ma trận điểm độc lập được truyền vào, định lượng mức độ phù hợp của mỗi môn học đối với 1 công việc cụ thể (Ví dụ: môn Lập trình Web được 90đ cho nghề Web Developer).

---

## 3. Quy Trình Xử Lý & Sinh Lộ Trình (Recommendation Pipeline)

Quy trình tự động hóa của module diễn ra theo một Pipeline 4 giai đoạn chặt chẽ:

### Giai đoạn 1: Nạp Đồ Thị & Lọc Môn Tự Chọn (Filtering & Initialization)
Đầu tiên, hệ thống trích xuất hồ sơ sinh viên để loại bỏ các môn **đã học qua**. 
Tiếp theo, đối với các nhóm môn **Tự chọn**, hệ thống sử dụng thuật toán **Knapsack (Bài toán cái túi tham lam)** để chọn ra tập hợp các môn có điểm IWSPS cao nhất sao cho vừa vặn với số tín chỉ yêu cầu của nhóm.
- **Ràng buộc đặc biệt:** Hệ thống có logic cứng phát hiện nhóm Ngoại ngữ (`TCNNNK`), bắt buộc thuật toán chỉ được nhặt các môn ngoại ngữ cùng loại (ví dụ: chỉ học Tiếng Anh) từ đầu đến cuối mà không được pha trộn Tiếng Anh với Tiếng Pháp.

### Giai đoạn 2: Phân lớp bằng Thuật toán Backward Chaining
Thay vì quét đồ thị tiến từ kỳ 1 đến kỳ 8, hệ thống thực hiện chiến lược quét ngược:
1. Nhận diện các môn học có điểm IWSPS cao nhất (Đích đến nghề nghiệp) và gán mác là **`Tier.ANCHOR` (Môn cốt lõi)**.
2. Từ `ANCHOR`, thuật toán **dò ngược lại (Backward Traversal)** theo các đường link `tiên quyết` và `kỹ năng` trong Knowledge Graph.
3. Mỗi lần lùi lại 1 bậc (Depth), điểm số truyền lại bị trừ đi một hệ số suy giảm (`decay_factor = 0.8`).
4. Bất kỳ môn Đại cương hay Cơ sở ngành nào nằm trên đường truy ngược này sẽ nhận được `skill_boost` hoặc `prereq_boost` và được phong cấp thành **`Tier.PILLAR` (Bệ đỡ)** hoặc **`Tier.SUPPORTER` (Bổ trợ)**. Những môn bắt buộc nhưng không có liên kết nào (do KG không tồn tại đường đi) sẽ giữ nguyên mác **`Tier.MANDATORY`**.

### Giai đoạn 3: Xếp Lịch Thuật Toán (Greedy Topological Sequencer)
Đây là giai đoạn cốt lõi sử dụng **Kahn's Algorithm**. 
Ở mỗi học kỳ `sem` (bắt đầu từ kỳ hiện tại của sinh viên, không bị chặn bởi `max_sem` để tránh nhồi nhét):
1. Quét đồ thị DAG để lấy ra danh sách các môn `available` (Các môn có `in_degree == 0` - tức là môn mà sinh viên đã đủ điều kiện tiên quyết để học).
2. **Sắp xếp (Sort)** danh sách `available` dựa trên *Hàm mục tiêu* của từng chiến lược. 
   - Với chiến lược "Chuyên sâu nghề nghiệp", thuật toán ưu tiên `Tier.PILLAR` > `Tier.SUPPORTER` > `Tier.MANDATORY` > `Tier.ANCHOR`, đồng thời thưởng điểm nếu môn bị trễ hạn (`overdue_bonus`) và phạt rất nặng nếu kéo môn của học kỳ tương lai về sớm (`future_penalty`).
3. **Nhét môn (Bin-packing)** vào học kỳ hiện tại cho đến khi chạm mốc tín chỉ tối đa (22 tín chỉ). Xóa các môn đã nhét khỏi đồ thị để giải phóng điều kiện cho các môn kỳ sau.

### Giai đoạn 4: Hậu xử lý & Chấm Điểm (Post-processing & Evaluation)
Lộ trình tạo ra được chấm điểm **CAS (Curriculum Alignment Score)** và xếp hạng (Ranking). Lộ trình nào có CAS cao nhất sẽ trở thành "Rank 1".
Lý do (Evidence) của từng môn học được hệ thống tự động chèn vào (ví dụ: in ra chuỗi truy ngược gốc rễ *Toán -> Machine Learning*) để giải thích tính minh bạch (Explainable AI) cho người dùng.

---

## 4. Chi Tiết Các Luật Cứng Phức Tạp (Hard Constraints Deep Dive)

Trong quá trình xếp lịch (Giai đoạn 3), thuật toán phải giải bài toán thỏa mãn ràng buộc (Constraint Satisfaction) cho các nhóm môn đặc thù của CTĐT Việt Nam:

1. **Ràng buộc "Không học vượt rào" đối với khối Đại Cương:**
   - Các môn Quân sự, Triết học, Tiếng Anh, Thể chất... **bị cấm tuyệt đối** việc xếp sớm hơn học kỳ gợi ý của trường. (Ví dụ: Triết học kỳ 3 thì không bao giờ được nhét vào kỳ 1 dù kỳ 1 có dư tín chỉ).
2. **Ràng buộc "Gom cụm" khối Quốc phòng/Quân sự:**
   - Các môn Quân sự/Quốc phòng được cộng điểm ưu tiên cục bộ cực cao (`tier_score += 10`) để thuật toán đẩy chúng lên đầu hàng chờ. Điều này ép hệ thống phải nhét **trọn bộ 4 môn Quốc phòng vào cùng 1 học kỳ** (Ví dụ kỳ 1), tránh việc tín chỉ bị vỡ vụn khiến sinh viên phải học Quốc phòng rải rác ở 2 học kỳ khác nhau.
3. **Ràng buộc "Rải đều" Thể chất & Ngoại ngữ:**
   - Hệ thống đếm động biến `pe_count` và `fl_count` ở từng học kỳ. Ngay khi đã xếp thành công 1 môn Thể chất hoặc 1 môn Tiếng Anh vào kỳ hiện tại, tất cả các môn Thể chất/Tiếng Anh còn lại trong danh sách hàng chờ sẽ bị Block (chặn) và đẩy sang kỳ sau. Nhờ vậy, sinh viên sẽ học Tiếng Anh và Thể chất đều đặn mỗi học kỳ đúng 1 môn cho đến khi tích lũy đủ tín.
4. **Cân bằng tải Khối ngành Cốt lõi & Giảm tải Kỳ 8:**
   - **Chặn kỳ 1 & 2:** Các học phần lõi `Tier.ANCHOR` bị chặn tuyệt đối không được học vào Học kỳ 1 và 2 để sinh viên tập trung cho Đại cương.
   - **Giới hạn số lượng:** Mỗi học kỳ được phép xếp tối đa 3 môn `Tier.ANCHOR` để không làm sinh viên quá tải chuyên ngành sâu trong một kỳ.
   - **Giải phóng Kỳ cuối:** Các môn Thực tập doanh nghiệp và Khóa luận tốt nghiệp được miễn trừ khỏi các liên kết mềm (`SKILL_DEP`, `HOC_TRUOC`) từ Knowledge Graph. Điều này cho phép chúng tự do "rơi" vào Kỳ 7 & Kỳ 8 một cách tự nhiên theo tiên quyết cứng, đảm bảo Học kỳ 8 được để trống nhiều nhất có thể (chỉ còn Khóa luận - 8 tín chỉ) nhằm phục vụ sinh viên đi làm tại doanh nghiệp.

---

## 5. Khả Năng Mở Rộng & Định Hướng Tương Lai (Scalability)

- **Cập nhật CTĐT dễ dàng:** Các thay đổi về nhóm tín chỉ (TCNNNK, TC Tự do) hay luật điều kiện tiên quyết hoàn toàn nằm ở tầng Dữ liệu (File CSV). Thuật toán DAG sẽ tự động uốn nắn theo dữ liệu mới mà không cần sửa đổi Code.
- **Tiêm (Inject) thuật toán AI tiên tiến hơn:** Phần lõi `_greedy_schedule` hiện tại là thuật toán Tham lam. Trong tương lai, cấu trúc này có thể dễ dàng thay lõi bằng thuật toán Genetic Algorithm (Di truyền) hoặc Reinforcement Learning (Học tăng cường) để tối ưu hóa cục bộ tốt hơn nếu bài toán tín chỉ trở nên phức tạp (hàng nghìn môn học).
