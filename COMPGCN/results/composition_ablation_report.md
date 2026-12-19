# Báo cáo ablation: phép hợp thành trong CompGCN

## Mục tiêu và phạm vi

So sánh bốn composition operator ở encoder: phép trừ, phép cộng, phép nhân theo từng chiều và circular correlation. Các thí nghiệm dùng chung 5 fold, cùng seed, đặc trưng, decoder RotatE, loss và cấu hình huấn luyện; chỉ operator được thay đổi.

## Cấu hình thực nghiệm

- Folds: 5; seed cố định cho mỗi fold/operator: `42`.
- Hidden dimension: 128; số lớp: 2.
- Tối đa 300 epoch; early stopping patience 50.
- Negative sampling lấy từ các fold đã được tạo trước đó.
- Chỉ số chính để xếp hạng operator: macro AUC-PR trên bốn quan hệ; MRR và Hits@10 được báo cáo làm chỉ số bổ trợ.

## Kết quả macro

Mỗi ô là trung bình ± độ lệch chuẩn giữa các fold; macro mỗi fold được tính bằng trung bình đều của bốn quan hệ.

| Operator | AUC-ROC | AUC-PR | MRR | Hits@10 |
|---|---:|---:|---:|---:|
| subtraction | 0.9731 ± 0.0121 | 0.8845 ± 0.0441 | 0.2549 ± 0.0194 | 0.4875 ± 0.0741 |
| addition | 0.9703 ± 0.0136 | 0.8663 ± 0.0545 | 0.2321 ± 0.0458 | 0.4738 ± 0.0872 |
| multiplication | 0.9653 ± 0.0171 | 0.8576 ± 0.0614 | 0.1879 ± 0.0247 | 0.3683 ± 0.0870 |
| circular_correlation | 0.9694 ± 0.0141 | 0.8662 ± 0.0536 | 0.2191 ± 0.0522 | 0.4271 ± 0.0865 |

## Kết luận theo chỉ số chính

Theo macro AUC-PR, operator có điểm trung bình cao nhất trong lần chạy này là **subtraction** (0.8845 ± 0.0441). Đây là kết luận trên cấu hình và dữ liệu của thí nghiệm này; không khẳng định operator đó luôn tốt nhất cho các đồ thị khác.

So với lựa chọn đứng thứ hai là addition (0.8663 ± 0.0545), subtraction cao hơn 0.0182 điểm AUC-PR tuyệt đối. Subtraction cũng có macro MRR cao hơn (0.2549 so với 0.2321) và macro Hits@10 cao hơn (0.4875 so với 0.4738). Đây là so sánh mô tả; chưa thực hiện kiểm định ý nghĩa thống kê, và độ lệch chuẩn giữa các fold có chồng lấp nên không nên diễn giải chênh lệch này như bằng chứng kết luận chắc chắn.

## Kết quả theo quan hệ

| Operator | Quan hệ | AUC-ROC | AUC-PR | MRR | Hits@10 |
|---|---|---:|---:|---:|---:|
| subtraction | TEACHES_SKILL | 0.9778 ± 0.0073 | 0.8989 ± 0.0298 | 0.2707 ± 0.0589 | 0.4931 ± 0.0795 |
| subtraction | TEACHES_KNOWLEDGE | 0.9828 ± 0.0064 | 0.9133 ± 0.0297 | 0.3327 ± 0.0608 | 0.5402 ± 0.0780 |
| subtraction | SUPPORTS_SKILL | 0.9520 ± 0.0438 | 0.8257 ± 0.1491 | 0.1963 ± 0.1249 | 0.4300 ± 0.2182 |
| subtraction | SUPPORTS_KNOWLEDGE | 0.9797 ± 0.0048 | 0.8999 ± 0.0352 | 0.2199 ± 0.0131 | 0.4865 ± 0.0483 |
| addition | TEACHES_SKILL | 0.9692 ± 0.0164 | 0.8456 ± 0.0926 | 0.2039 ± 0.0954 | 0.4328 ± 0.1793 |
| addition | TEACHES_KNOWLEDGE | 0.9795 ± 0.0053 | 0.8933 ± 0.0176 | 0.2714 ± 0.0616 | 0.5330 ± 0.0758 |
| addition | SUPPORTS_SKILL | 0.9568 ± 0.0443 | 0.8364 ± 0.1639 | 0.2286 ± 0.1256 | 0.4700 ± 0.1887 |
| addition | SUPPORTS_KNOWLEDGE | 0.9759 ± 0.0054 | 0.8899 ± 0.0252 | 0.2244 ± 0.0243 | 0.4595 ± 0.0342 |
| multiplication | TEACHES_SKILL | 0.9633 ± 0.0212 | 0.8407 ± 0.0950 | 0.1829 ± 0.0842 | 0.3765 ± 0.1503 |
| multiplication | TEACHES_KNOWLEDGE | 0.9759 ± 0.0117 | 0.8806 ± 0.0523 | 0.2583 ± 0.0547 | 0.4596 ± 0.0376 |
| multiplication | SUPPORTS_SKILL | 0.9488 ± 0.0604 | 0.8365 ± 0.1629 | 0.1475 ± 0.1116 | 0.2400 ± 0.2332 |
| multiplication | SUPPORTS_KNOWLEDGE | 0.9733 ± 0.0053 | 0.8725 ± 0.0238 | 0.1631 ± 0.0191 | 0.3973 ± 0.0583 |
| circular_correlation | TEACHES_SKILL | 0.9736 ± 0.0123 | 0.8817 ± 0.0503 | 0.2293 ± 0.0681 | 0.4131 ± 0.1071 |
| circular_correlation | TEACHES_KNOWLEDGE | 0.9798 ± 0.0047 | 0.8981 ± 0.0142 | 0.2804 ± 0.0716 | 0.5173 ± 0.0812 |
| circular_correlation | SUPPORTS_SKILL | 0.9504 ± 0.0507 | 0.8072 ± 0.1877 | 0.1776 ± 0.1360 | 0.3400 ± 0.2154 |
| circular_correlation | SUPPORTS_KNOWLEDGE | 0.9736 ± 0.0057 | 0.8777 ± 0.0273 | 0.1890 ± 0.0266 | 0.4378 ± 0.0488 |

## Giới hạn cần lưu ý

Các file fold hiện không có tập validation riêng. Để tương thích với pipeline train hiện có, checkpoint được chọn theo macro AUC-ROC trên test fold tại mỗi epoch. Vì vậy test fold tham gia chọn epoch, có thể làm các kết quả lạc quan hơn; bảng này phù hợp để so sánh operator trong cùng protocol nhưng chưa phải ước lượng test độc lập hoàn toàn. Nên tạo validation riêng và chạy lại trước khi công bố.

- Epoch tốt nhất theo fold/operator: `{'subtraction': [240, 103, 172, 189, 298], 'addition': [38, 242, 70, 296, 300], 'multiplication': [294, 61, 98, 295, 272], 'circular_correlation': [151, 234, 97, 294, 276]}`
- Thời gian chạy: khoảng 14.5 phút trên GPU CUDA.
- Runtime sử dụng: Python 3.11, PyTorch 2.6.0+cu124, PyG 2.8.0.post1.
- Số liệu chi tiết từng fold: [composition_ablation_metrics.csv](./composition_ablation_metrics.csv).
