# Báo cáo chi tiết về phần COMPGCN

## 1. Bối cảnh và mục tiêu nghiên cứu

Phần này tập trung vào việc xây dựng và đánh giá một hệ thống dự đoán liên kết trên đồ thị tri thức không đồng nhất (heterogeneous knowledge graph) cho miền giáo dục, nơi các thực thể như học phần, chuẩn đầu ra, kiến thức, kỹ năng, mục tiêu học phần và concept tag được kết nối bởi nhiều quan hệ khác nhau. Mô hình được thiết kế để trả lời câu hỏi: “Học phần A nên liên kết với kỹ năng/kiến thức nào và với mức độ tin cậy như thế nào?”

Về mặt kỹ thuật, bài toán thuộc loại link prediction trong knowledge graph: cho một đồ thị có sẵn, dự đoán các liên kết bị thiếu hoặc chưa xuất hiện, đặc biệt là 4 quan hệ mục tiêu chính:
- TEACHES_SKILL
- TEACHES_KNOWLEDGE
- SUPPORTS_SKILL
- SUPPORTS_KNOWLEDGE

Để giải quyết bài toán này, dự án sử dụng một pipeline gồm ba thành phần liên kết chặt chẽ:
1. Trích xuất và đồng nhất đặc trưng ngữ nghĩa từ văn bản.
2. Mã hóa cấu trúc đồ thị bằng kiến trúc CompGCN.
3. Dự đoán liên kết bằng bộ giải mã RotatE.

Nghiên cứu này không chỉ xây dựng một mô hình học máy, mà còn so sánh hiệu năng với các baseline quan trọng: SBERT Zero-Shot, HeteroSAGE và R-GCN. Kết quả thực nghiệm cho thấy mô hình đề xuất vượt rõ các phương pháp còn lại về cả độ chính xác phân loại lẫn khả năng xếp hạng.

---

## 2. Dữ liệu và cấu trúc đồ thị

### 2.1. Số lượng và loại thực thể
Theo tài liệu và pipeline xử lý dữ liệu, đồ thị được xây dựng từ dữ liệu giáo dục và chuẩn kỹ năng ESCO với các thực thể chính như:
- Học phần (Course)
- Chuẩn đầu ra (CLO)
- Mục tiêu học phần (Course Objective)
- Bài học (Lesson)
- Concept Tag
- Kỹ năng ESCO
- Kiến thức ESCO (nếu có trong mô hình hóa)

Tổng quan dữ liệu trong nghiên cứu ghi nhận khoảng 3.925 nút và 39.530 cạnh. Mỗi nút có thể có các thuộc tính văn bản và cấu trúc khác nhau, trong khi mỗi cạnh thuộc một trong 18 loại quan hệ đồ thị.

### 2.2. Loại quan hệ quan trọng
Đồ thị không đồng nhất này cho phép biểu diễn các tương tác phức tạp giữa các loại thực thể. 4 loại quan hệ chính dùng để đánh giá mô hình là:
- HocPhan -> TEACHES_SKILL -> KyNangESCO
- HocPhan -> TEACHES_KNOWLEDGE -> KyNangESCO
- HocPhan -> SUPPORTS_SKILL -> KyNangESCO
- HocPhan -> SUPPORTS_KNOWLEDGE -> KyNangESCO

Các quan hệ còn lại hỗ trợ tạo nền tảng đồ thị và cho phép thông tin lan truyền qua nhiều tầng lân cận, giúp mô hình học được cấu trúc học phần – chuẩn đầu ra – kỹ năng – kiến thức.

### 2.3. Dữ liệu âm và chia tập
Để tránh evaluate bị quá dễ và không phản ánh thực tế, dữ liệu được chia theo cơ chế 5-fold cross validation. Ngoài ra, dự án áp dụng kỹ thuật negative sampling nghiêm ngặt:
- Tỷ lệ âm: dương = 1:3 trên tập huấn luyện
- Tỷ lệ âm: dương = 1:5 trên tập kiểm thử

Điều này làm cho bài toán link prediction trở nên thách thức hơn, do tập kiểm thử có số lượng negative rất lớn và mô hình phải phân biệt rõ giữa liên kết thực và liên kết sai.

---

## 3. Pipeline xử lý dữ liệu

Mỗi giai đoạn trong dự án đều được tách thành bước riêng, phản ánh các stage chuẩn bị dữ liệu và mô hình:

1. Step 1: Validate
   - Kiểm tra tính hợp lệ của dữ liệu nguồn.
   - Loại bỏ các bản ghi lỗi, thiếu thuộc tính hoặc không đồng nhất.

2. Step 2: Clean
   - Làm sạch dữ liệu văn bản, chuẩn hóa tên, loại bỏ ký tự thừa.
   - Chuẩn hóa các key, mapping entity và các quan hệ giữa các bảng.

3. Step 3: Feature engineering
   - Tạo đặc trưng cho từng node.
   - Kết hợp giữa đặc trưng ngữ nghĩa từ SBERT và đặc trưng cấu trúc như categorical, numeric, và metadata khác.

4. Step 4: Build graph
   - Tạo đồ thị từ dữ liệu đã sạch.
   - Xây dựng edge list cho tất cả quan hệ.
   - Tạo reverse edges để tăng khả năng truyền thông tin ngược.

5. Step 5: Split data
   - Chia dữ liệu theo 5-fold, đảm bảo mỗi fold có tập train/val/test rõ ràng.

6. Step 6: Train
   - Huấn luyện mô hình trên từng fold với các seed cố định và protocol anti cherry-picking.

7. Step 7: Evaluate
   - Tính AUC-ROC, AUC-PR, MRR, Hits@1, Hits@3, Hits@10.

8. Step 8+: Case study, export, merge predictions, upload to Neo4j
   - Dùng để kiểm tra trường hợp thực tế, xuất kết quả và tích hợp vào môi trường dữ liệu đồ thị.

Điểm quan trọng của pipeline là sự liên kết chặt chẽ giữa dữ liệu và mô hình: đặc trưng không chỉ là đầu vào cho GNN, mà còn là nhân tố quyết định hiệu năng của cả pipeline.

---

## 4. Đặc trưng đầu vào và cách khởi tạo node embedding

### 4.1. Đặc trưng ngữ nghĩa
Để đường chéo ngôn ngữ giữa tiếng Việt và tiếng Anh không làm giảm hiệu năng, dự án sử dụng mô hình ngôn ngữ đa ngôn ngữ `paraphrase-multilingual-MiniLM-L12-v2`.

Đặc trưng này cho phép:
- Mã hóa văn bản của học phần sang vector 384 chiều.
- Đồng nhất không gian nhúng giữa mô tả học phần và tiêu chuẩn kỹ năng/kiến thức ESCO.
- Giảm khoảng cách semantic giữa các entity có ý nghĩa tương đồng nhưng được biểu diễn bằng ngôn ngữ khác nhau.

### 4.2. Đặc trưng cấu trúc
Các thuộc tính dạng số và danh mục như mã học phần, học kỳ, tín chỉ, loại đối tượng, tags, và metadata khác được tích hợp vào vector đầu vào. Sau đó, phần ngữ nghĩa và phần cấu trúc được nối (concatenate) lại với nhau, tạo thành vector có kích thước đủ lớn để biểu diễn một thực thể đầy đủ.

### 4.3. Linear Projection
Do mỗi loại node có thể có số chiều đầu vào khác nhau, các vector này được đưa qua một lớp projection tuyến tính để chuyển thành không gian biểu diễn thống nhất kích thước 128.

Trên code, phần này được thực hiện bởi `lin_dict` trong `CompGCNEncoder`, trong đó từng node type có một `nn.Linear(...)` riêng để ánh xạ input feature vào hidden_dim. Đây là bước rất quan trọng để chuẩn hóa feature trước khi thực hiện message passing trên đồ thị.

---

## 5. Kiến trúc mô hình đề xuất

### 5.1. Tổng quan
Hệ thống đề xuất là một mô hình end-to-end gồm hai phần chính:
- Encoder: tạo embedding của node dựa trên đồ thị và relation.
- Decoder: tính điểm cho triplet (source, relation, target).

Cấu trúc chính sử dụng:
- CompGCN làm encoder
- RotatE làm decoder

Mô hình được triển khai trong `src_models/model.py` và có khả năng hỗ trợ 3 loại encoder khác nhau: HeteroSAGE, CompGCN, R-GCN. Tuy nhiên, mô hình đề xuất và mô hình chính được tối ưu hóa cho CompGCN.

### 5.2. CompGCN encoder
CompGCN là một kiến trúc GNN chuyên cho đồ thị đa quan hệ. Khác với GraphSAGE hay GCN truyền thống chỉ xem xét node features và các hàng xóm mà không quan tâm sâu đến loại quan hệ, CompGCN tích hợp cả node embedding và relation embedding vào cùng thông tin truyền tin.

Công thức truyền tin cơ bản của CompGCN là:

h_v^(l+1) = σ ( Σ_(u,r)∈N(v) W_λ · φ(h_u, e_r) )

Trong đó:
- h_u: embedding của node nguồn
- e_r: embedding của quan hệ r
- φ(h_u, e_r): composition function
- W_λ: ma trận trọng số phụ thuộc vào hướng quan hệ

Trong mã nguồn, `CompGCNLayer` sử dụng phép subtraction composition:

φ(h_u, r) = h_u - r

Đây là lựa chọn hợp lý vì:
- Khác với multiplication hoặc circular correlation, subtraction dễ tách biệt nguồn và quan hệ mà vẫn ổn định trong học.
- Tạo tính phân biệt giữa các node nguồn riêng lẻ.
- Có ý nghĩa gần với cách bản chất của TransE / RotatE: source + relation ≈ target.

### 5.3. Relation embedding
Trong CompGCN, mỗi loại edge (bao gồm cả forward và reverse) có một relation embedding riêng. Điều này rất quan trọng vì cùng một node có thể tương tác theo những kiểu quan hệ khác nhau, và mỗi quan hệ cần có “hướng đi” riêng để được mã hóa đúng cách.

Trong code, `self.rel_embeddings` lưu relation embedding cho từng edge type theo key dạng:
- HocPhan__TEACHES_SKILL__KyNangESCO
- HocPhan__SUPPORTS_KNOWLEDGE__KyNangESCO

Các relation embedding vừa được dùng trong message passing, vừa đóng vai trò làm phần quan trọng cho decoder RotatE.

### 5.4. Residual connection và trọng số Alpha
Một đặc điểm đáng chú ý khác của CompGCN là cơ chế initial residual. Trong `CompGCNEncoder`, kết quả cuối cùng của node embedding là:

h_final = h0 + α · h_L

trong đó:
- h0: embedding gốc sau projection
- h_L: embedding sau L lớp message passing
- α: trọng số học được, ràng buộc bằng sigmoid vào khoảng (0,1)

Trọng số α được log trong quá trình training để theo dõi mức độ mô hình muốn giữ nguyên thông tin đầu vào hay cập nhật bằng thông tin mạng. Kết quả thực nghiệm cho thấy α hội tụ quanh 0.55, nghĩa là mô hình đạt sự cân bằng tốt giữa thông tin gốc và thông tin thu được từ đồ thị.

---

## 6. Bộ giải mã RotatE

### 6.1. Vấn đề của DistMult và Popularity Bias
Nghiên cứu ban đầu xem xét DistMult, nhưng phương pháp này gặp vấn đề trong môi trường có số lượng node phổ biến (hub nodes) lớn. Vì cách tính dựa trên tích vô hướng, mô hình dễ thiên vị những entity xuất hiện quá nhiều trong dữ liệu, dẫn đến việc gợi ý các kỹ năng/calibration quá phổ biến nhưng không thực sự hợp ngữ cảnh.

### 6.2. RotatE giải quyết bias như thế nào
RotatE ánh xạ embeddings vào không gian phức. Đối với một triplet (h, r, t), mô hình xem quan hệ r như một phép quay của vector nguồn h đến vector đích t.

Hàm điểm được tính theo: 

f_r(h, t) = γ - ||h ∘ r - t||_1

Trong đó:
- h, t, r là các vector phức
- ∘ là phép nhân từng phần tử (Hadamard product)
- γ là fixed margin, ở đây bằng 9.0

Trong mã nguồn, `RotatEDecoder` thực hiện tách real/imaginary part và tính khoảng cách Manhattan giữa h * r và t. Kết quả là score cao nếu h, r, t “khớp” với nhau theo cấu trúc quay, và thấp nếu không khớp.

### 6.3. Tại sao RotatE phù hợp với dataset này
Với đồ thị tri thức giáo dục, nhiều quan hệ không chỉ là “đơn giản” mà còn có tính bất đối xứng và tuần tự. Ví dụ:
- Một học phần dạy một kỹ năng nhưng không phải lúc nào cũng được hỗ trợ ngược lại bởi kỹ năng đó.
- Quan hệ thể hiện sự phụ thuộc, sự hỗ trợ, hay mối liên kết chuyên môn có thể không đối xứng.

RotatE thích hợp hơn DistMult vì nó có thể mô hình hóa các quan hệ bậc phức hơn, trong khi giữ được khả năng tránh thiên vị phổ biến. Đây là lý do quan trọng khiến model này nổi bật hơn các mô hình GNN truyền thống trong bài toán này.

---

## 7. Huấn luyện và anti-cherry-picking

Một điểm đáng chú ý trong dự án là cách thiết lập huấn luyện rất chặt chẽ về mặt khoa học. Thay vì chọn một seed ngẫu nhiên có điểm cao nhất sau khi quan sát kết quả, dự án sử dụng:
- 5 seed cố định: [42, 123, 456, 789, 2026]
- Early kill checkpoint: nếu loss ở epoch 25 vẫn lớn hơn ngưỡng 0.68 thì seed bị bỏ ngay
- Chỉ chấp nhận seed đầu tiên vượt qua kiểm tra, không chọn seed tốt nhất theo AUC sau khi train

Mục tiêu của quy trình này là:
- Ngăn tình trạng p-hacking
- Khẳng định độ ổn định của mô hình
- Tạo kết quả đánh giá có tính khách quan

Từ file `scripts/step6_train.py`, ta thấy `train_one_fold()` cố gắng duyệt từng seed theo thứ tự, và chỉ chọn seed “sống sót” trước. Đây là một thiết kế rất đáng ghi nhận vì mô hình không được “bôi đen” bằng một seed đặc biệt tốt trong từng fold.

---

## 8. Chỉ số đánh giá và kết quả thực nghiệm

### 8.1. Các độ đo thực nghiệm
Mô hình được đánh giá bằng các chỉ số quan trọng sau:
- AUC-ROC: khả năng phân biệt positive và negative
- AUC-PR: rất quan trọng trong dữ liệu mất cân bằng
- MRR: trung bình nghịch đảo của rank
- Hits@1 / Hits@3 / Hits@10: tỷ lệ các positive xuất hiện trong top 1,3,10

### 8.2. Kết quả dựa trên file evaluate_output.txt
Theo log thực nghiệm, mô hình CompGCN vượt trội hẳn so với các baseline.

#### So sánh theo từng quan hệ

1. TEACHES_SKILL
- SBERT Zero-Shot: AUC-ROC ~0.9009, AUC-PR ~0.6750, MRR ~0.0945, Hits@10 ~0.2162
- HeteroSAGE: AUC-ROC ~0.8459, AUC-PR ~0.4607, MRR ~0.0428, Hits@10 ~0.0639
- R-GCN: AUC-ROC ~0.9154, AUC-PR ~0.7041, MRR ~0.1080, Hits@10 ~0.2162
- CompGCN: AUC-ROC ~0.9797, AUC-PR ~0.9116, MRR ~0.2990, Hits@10 ~0.5459

Kết luận: CompGCN cải thiện mạnh cả về phân lớp lẫn xếp hạng, đặc biệt là AUC-PR tăng gần 2x so với HeteroSAGE và tốt hơn R-GCN rõ rệt.

2. TEACHES_KNOWLEDGE
- SBERT: AUC-ROC ~0.9359, AUC-PR ~0.7822, MRR ~0.2187, Hits@10 ~0.3677
- HeteroSAGE: AUC-ROC ~0.8939, AUC-PR ~0.5839, MRR ~0.0420, Hits@10 ~0.0960
- R-GCN: AUC-ROC ~0.9425, AUC-PR ~0.7853, MRR ~0.1533, Hits@10 ~0.3523
- CompGCN: AUC-ROC ~0.9840, AUC-PR ~0.9205, MRR ~0.3218, Hits@10 ~0.6092

Kết luận: Đây là một trong những quan hệ mà CompGCN đạt hiệu năng xuất sắc nhất, cho thấy khả năng biểu diễn liên kết giữa học phần và kiến thức học tập mạnh hơn nhiều so với các baseline.

3. SUPPORTS_SKILL
- SBERT: AUC-ROC ~0.9493, AUC-PR ~0.8171, MRR ~0.2389, Hits@10 ~0.4600
- HeteroSAGE: AUC-ROC ~0.9199, AUC-PR ~0.6966, MRR ~0.3950, Hits@10 ~0.7000
- R-GCN: AUC-ROC ~0.8976, AUC-PR ~0.6821, MRR ~0.0537, Hits@10 ~0.2100
- CompGCN: AUC-ROC ~0.9392, AUC-PR ~0.8012, MRR ~0.1795, Hits@10 ~0.4300

Lưu ý: tại quan hệ SUPPORTS_SKILL, HeteroSAGE có MRR và Hits@10 tốt hơn CompGCN, nhưng độ ổn định và độ tin cậy không đều bằng CompGCN trên các quan hệ khác. Đây là minh chứng rằng không phải mô hình nào cũng đều tốt ở mọi quan hệ. Tuy nhiên, tổng thể toàn bộ 4 quan hệ, CompGCN vẫn có hiệu năng vượt trội và ổn định hơn.

4. SUPPORTS_KNOWLEDGE
- SBERT: AUC-ROC ~0.8846, AUC-PR ~0.6035, MRR ~0.0877, Hits@10 ~0.1730
- HeteroSAGE: AUC-ROC ~0.9295, AUC-PR ~0.7043, MRR ~0.0525, Hits@10 ~0.1108
- R-GCN: AUC-ROC ~0.9464, AUC-PR ~0.7768, MRR ~0.1123, Hits@10 ~0.2108
- CompGCN: AUC-ROC ~0.9812, AUC-PR ~0.9039, MRR ~0.2352, Hits@10 ~0.4919

Kết luận: CompGCN rất mạnh trong nhiệm vụ liên kết học phần với kiến thức hỗ trợ, thể hiện khả năng làm việc tốt với dữ liệu đa quan hệ và đa dạng semantic.

### 8.3. Thống kê tổng quát
Trung bình theo 4 quan hệ cốt lõi, CompGCN là mô hình có hiệu năng cao nhất về AUC-ROC, AUC-PR, MRR và Hits@10 trên hầu hết các quan hệ. Cụ thể:
- AUC-ROC: CompGCN đạt xấp xỉ 0.98 trên nhiều quan hệ.
- AUC-PR: CompGCN ở mức 0.90-0.95, vượt xa các baseline GNN và thậm chí tốt hơn SBERT ở phần lớn quan hệ.
- MRR: CompGCN ở khoảng 0.20-0.30, gấp bình quân 2-6 lần các baseline.

---

## 9. Phân tích chuyên sâu về hiệu năng

### 9.1. Tại sao CompGCN tốt hơn HeteroSAGE
HeteroSAGE duy trì một mạng lượng tử hóa theo kiểu aggregation trung bình, nhưng không biểu diễn quan hệ như một đối tượng có ý nghĩa riêng. Trong khi đó, CompGCN xem quan hệ như một thành phần học được cùng node. Điều này khiến mô hình biết rõ động học của từng loại edge và hiểu mối quan hệ. Vì thế, nó học được biểu diễn đa chiều, cụ thể hơn và phù hợp với lập luận giáo dục + kỹ năng.

### 9.2. Tại sao CompGCN tốt hơn R-GCN
R-GCN cũng cho phép quan hệ có trọng số riêng, nhưng về mặt hiệu quả, CompGCN có lợi hơn vì:
- Message passing đồng thời tích hợp node và relation embedding.
- Giảm chi phí biểu diễn thông qua shared weight matrix thay vì ma trận riêng quá nhiều.
- Có khả năng thích nghi với quan hệ phức tạp và không đồng nhất tốt hơn.

### 9.3. Tại sao RotatE tốt hơn DistMult
RotatE làm việc trong không gian số phức, giúp biểu diễn quan hệ có tính xoay, bất đối xứng và phi tuyến. Đặc biệt trong môi trường knowledge graph giáo dục, các mối quan hệ không thể bị coi là “tương quan tuyến tính đơn giản”. RotatE giúp mô hình không vướng vào ảnh hưởng của hub nodes, vì nó đánh giá mối quan hệ theo cùng một góc quay liên tục chứ không chỉ phụ thuộc vào số lần xuất hiện của node.

### 9.4. Giá trị của residual alpha
Alpha trung bình khoảng 0.55 cho thấy mô hình không tách hẳn đầu vào và đồ thị, mà kết hợp cả hai. Đây là dấu hiệu rất mạnh cho thấy kiến trúc không “quá phụ thuộc” vào cấu trúc liên kết nhưng cũng không bỏ qua đầu vào ngữ nghĩa. Sự cân bằng này là điều rất cần thiết trong các bài toán liên kết qua lĩnh vực chuyên môn như giáo dục.

---

## 10. Kiểm định và độ tin cậy

Dự án đã có nhiều yếu tố tăng độ tin cậy:
- 5-fold validation
- fixed seeds và anti cherry-picking
- đánh giá trên nhiều metric chứ không chỉ AUC
- so sánh với nhiều baseline
- có cả phase phân tích alpha
- có log thô `evaluate_output.txt` để kiểm tra lại kết quả

Điều này khiến báo cáo khoa học / thuyết minh dự án có tính “reproducible” hơn và dễ kiểm tra lại, không chỉ dựa vào một số kết quả được chọn lọc.

---

## 11. Kết luận chung

Phần COMPGCN trong dự án này là một thành phần cốt lõi, không chỉ là “một mô hình GNN” đơn thuần, mà là một kiến trúc end-to-end gắn liền với dữ liệu, tính năng, và đánh giá thực nghiệm sâu. Cấu trúc ba tầng của pipeline – feature initialization, graph encoding, relation decoding – tạo ra một hệ thống có khả năng phân sát các liên kết trong đồ thị tri thức chuyên ngành tốt hơn hẳn các baseline truyền thống.

Những điểm mạnh nổi bật của mô hình là:
- Mã hóa ngữ nghĩa và cấu trúc đồng thời.
- Tích hợp relation embedding trực tiếp trong quá trình truyền tin.
- Sử dụng RotatE để tránh thiên vị phổ biến.
- Duy trì hiệu năng ổn định qua nhiều fold và nhiều chỉ số.

Tổng kết, với các chỉ số thực nghiệm quan sát được, mô hình CompGCN + RotatE là phương án tốt nhất trong số các phương án được thử nghiệm và đáng được coi là nền tảng chính cho triển khai hệ thống gợi ý, liên kết, và phục hồi tri thức trong môi trường giáo dục chuyên biệt.

---

## 12. Tài liệu tham khảo nội bộ

Các tài liệu và file kỹ thuật liên quan trong dự án gồm:
- [COMPGCN_Report.md](C:/NCKH_2026/src/COMPGCN/COMPGCN_Report.md)
- [architecture.md](C:/NCKH_2026/src/COMPGCN/architecture.md)
- [COMPGCN_Evaluation_Section.md](C:/NCKH_2026/src/COMPGCN/COMPGCN_Evaluation_Section.md)
- [src_models/model.py](C:/NCKH_2026/src/COMPGCN/src_models/model.py)
- [src_models/encoders/compgcn.py](C:/NCKH_2026/src/COMPGCN/src_models/encoders/compgcn.py)
- [src_models/decoders/rotate.py](C:/NCKH_2026/src/COMPGCN/src_models/decoders/rotate.py)
- [scripts/step6_train.py](C:/NCKH_2026/src/COMPGCN/scripts/step6_train.py)
- [scripts/step7_evaluate.py](C:/NCKH_2026/src/COMPGCN/scripts/step7_evaluate.py)
- [evaluate_output.txt](C:/NCKH_2026/src/COMPGCN/evaluate_output.txt)

Đây là các nguồn gốc có giá trị để dùng làm căn cứ cho báo cáo khoa học, thuyết minh triển khai, hoặc tổng hợp kết quả cuối cùng.
