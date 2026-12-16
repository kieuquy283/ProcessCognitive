# Biểu diễn hành vi StudentBench bằng R1, R2 và R3

Ngày 16/12/2026. **PARTIAL**. Đã triển khai và chạy ba biểu diễn cùng đối chứng xáo trộn. Chưa gán nhãn đầy đủ đoàn hệ. Các bảng lịch sử và ngữ cảnh đầy đủ dùng protocol khác nhau, không gộp để đưa ra kết luận tổng thể.

## Phạm vi thực tế

Đã kiểm tra nguồn tại revision `304c8d63c726e72b60510bba3a44454fc0726721`, đối chiếu SHA256 trích xuất với E1T. Metadata có 2139 phiên nguồn, 2136 phiên hợp lệ và 52601 lượt. Ba phiên QA không đạt vẫn nằm trong inventory nguồn. Giữ thông tin pretest, posttest, nhiệm vụ, tutor và thứ tự ở vùng riêng tư. Điểm chỉ ghép vào đặc trưng sau gán nhãn.

| Miền | Phân tập xử lý | Phiên hợp lệ | Lượt |
|---|---|---:|---:|
| gre_quant | Development | 673 | 20279 |
| gre_quant | Giữ kín | 465 | 13694 |
| gre_verbal | Development | 699 | 13231 |
| gre_verbal | Giữ kín | 299 | 5397 |

Holdout hợp nhất E1/E5 vẫn giữ kín cho việc gán nhãn và biểu diễn. Chưa có bằng chứng hoàn tất điều kiện review/freeze gốc để xử lý T0 trên các phiên này. Các ID lặp giữ cờ, cần tính đến phụ thuộc khi phân tích tiếp.

Đã tái sử dụng 100 phiên và 2641 lượt E1T để kiểm tra biểu diễn lịch sử. Chúng có ngữ cảnh rút gọn, chưa đạt protocol ngữ cảnh đầy đủ. Lần này mới gán 7 lượt, hoàn tất 2 phiên, gồm Quant và Verbal. Mẫu mới được chọn để kiểm tra đầu cuối, không đại diện thống kê. Model được môi trường hiện tại xác định là gpt-6.1-sol; reasoning effort không có metadata xác minh. Không suy rằng model này trùng định danh Astra của pilot cũ.

## Phương pháp đã cố định

R1 gồm số lượng và tỷ lệ 14 nhãn chính, sáu nhóm, tỷ lệ ba trạng thái chưa phân loại, richness, entropy cơ số 2 và evenness. Tỷ lệ chia cho tất cả lượt; entropy hành vi chỉ tính trên lượt rõ. Không cộng ứng viên hoặc mã phụ vào mã chính.

R2 giữ toàn bộ chuỗi người học theo trajectory_position. Ma trận cấp nhãn và nhóm chỉ đếm cặp liền kề đủ mã. Ma trận 17 trạng thái giữ các lượt chưa phân loại. Lưu số lượng, xác suất theo hàng, vector đặc trưng, bigram, trigram và entropy có điều kiện. Không nối qua khoảng trống hoặc giữa các phiên.

R3 dùng đồ thị có hướng trên 17 trạng thái, cửa sổ tích lũy 1..W với W bằng 1, 2, 3, 5. Mỗi cặp cách d lượt có trọng số 1/d/P, P là số cặp của phiên trong cửa sổ. Lưu đóng góp từng lag, ma trận 17×17, strength, PageRank, density, reciprocity và entropy. Density và reciprocity bỏ self loop, dùng tập nút có quan sát. R3 ở W=1 bằng chuyển tiếp mở rộng chuẩn hóa. Các cạnh phi liền kề ở cửa sổ lớn chỉ biểu thị đồng xuất hiện có thứ tự.

Mỗi phiên có 20 đối chứng xáo trộn giữ nguyên cả trạng thái chưa phân loại. Seed gốc 20261216, seed từng phiên và lần lặp được suy từ SHA256. R1 phải bất biến. Lưu chuỗi xáo trộn và đặc trưng R2/R3 để có thể dựng lại ma trận.

## Kết quả mô tả đã tính

Ở nhánh lịch sử có 100 dòng đặc trưng hoàn chỉnh. Số cặp liền kề là 2541, trong đó 1092 cặp chạm trạng thái chưa phân loại. Đã tạo 2000 chuỗi đối chứng lịch sử. Ở nhánh ngữ cảnh đầy đủ có 2 phiên, 7 lượt và 40 đối chứng.

| Miền, nhãn lịch sử | Phiên | Lượt | Richness trung bình | Tỷ lệ thiếu trung bình phiên | Entropy chuyển tiếp có điều kiện, bit | Density W=5 trung bình |
|---|---:|---:|---:|---:|---:|---:|
| gre_quant | 50 | 1569 | 5.200 | 0.284 | 1.294 | 0.662 |
| gre_verbal | 50 | 1072 | 4.440 | 0.293 | 1.016 | 0.611 |

Các con số mô tả chỉ áp dụng cho tập có nhãn. Chưa xác định mối liên hệ với học tập, giá trị dự báo hoặc lợi ích của R3 so với R1/R2. Kích thước lớp, độ dài chuỗi và tutor có thể ảnh hưởng mạnh đến các đặc trưng.

## Kiểm tra và tái lập

Kiểm thử đơn vị bao phủ chuẩn hóa hàng, không bắc cầu, khoảng cách, trọng số, bất biến thành phần, tính nhạy thứ tự, phiên suy biến, không nối phiên, loại ngữ cảnh đánh giá và từ chối mở holdout. Kiểm tra dữ liệu thật xác minh ID, số lượng, thứ tự, hữu hạn, tổng cặp/bộ ba, seed và tổng trọng số. Đã chạy lại nhánh lịch sử độc lập với cùng seed và đối chiếu chính xác các bảng CSV trước khi thêm bảng inventory rộng. Các ảnh cơ bản được tạo bằng matplotlib, không có dashboard.

## Tệp đầu ra

`annotation_work/behavioral_full/` chứa SQLite checkpoint, CSV nhãn mới, archive ngữ cảnh/quyết định và metadata nguồn. `historical_final/` và `full_context_final/` chứa r1_features.csv, r2_features.csv, r3_features.csv, combined_features.csv, combined_all_sessions.csv, cohort_status.csv, transitions.csv, graph_edges_by_lag.csv, graph_matrices.csv, graph_nodes.csv, sequences.csv, ngrams.csv, shuffle_controls.csv, summary.json, output_hashes.json và figures/. Bảng all_sessions có một dòng mỗi phiên hợp lệ, đặc trưng phiên chưa hoàn tất để thiếu, không điền 0. Dữ liệu này riêng tư.

## Phần chưa hoàn thành và giới hạn

Còn 52594 lượt chưa có quyết định theo protocol mới, bao gồm cả holdout đang khóa. Pipeline không có dịch vụ suy luận LLM tự động đang được cấu hình; quyết định ngữ nghĩa hiện được Codex nhập trong phiên làm việc theo từng lượt. Chạy script không tự sinh nhãn cho các lượt còn lại. Đây là khối lượng công việc đang chờ, không phải lỗi tải dữ liệu. Các nhãn cũ chưa thể được nhập như nhãn đầy đủ ngữ cảnh.

Bộ lọc bảo thủ giữ riêng những thông điệp nhắc tới điểm, assessment hoặc năng lực. Đây là lọc ngữ cảnh, không phải classifier hành vi. Nó có thể bỏ thông tin hữu ích và không bảo đảm phát hiện mọi tiết lộ gián tiếp. Cần tiếp tục rà soát khi gán nhãn. Model effort chưa xác minh. T0 chưa có đánh giá độc lập. Các biểu diễn đều mang tính thăm dò.

Để hoàn tất đoàn hệ cần tiếp tục gán nhãn development với checkpoint hiện tại, kiểm tra chất lượng độc lập, hoàn tất điều kiện protocol trước khi xử lý holdout, rồi dựng đặc trưng ở thư mục snapshot mới. Không cần huấn luyện ML trong giai đoạn này. Các lựa chọn W, trọng số, PageRank và số lần xáo trộn đã được cố định trong protocol, chưa chọn theo điểm học tập.
