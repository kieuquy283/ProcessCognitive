# Thực nghiệm Hybrid Wang T0 và biểu diễn hành vi trên 100 phiên StudentBench

Đã hoàn tất 100 phiên development với 2,342 phát ngôn đủ điều kiện. Mẫu gồm hai đợt không giao nhau, mỗi đợt 25 Quant và 25 Verbal. Seed lấy mẫu lần lượt là 20261217 và 20261218. Các phiên huấn luyện, holdout E1/E5, phiên lặp đã công bố và phiên không hợp lệ được loại trước khi lấy mẫu. Mã phiên không xác nhận danh tính cá nhân độc lập.

Dữ liệu dùng revision `304c8d63c726e72b60510bba3a44454fc0726721`. Codebook Wang T0 giữ nguyên 14 nhãn người học và sáu nhóm. Đơn vị gán nhãn là student_message hợp lệ, bảo toàn trajectory_position. Thông tin điểm và sự kiện đánh giá được loại khỏi đầu vào gán nhãn theo bộ lọc đã ghi trong protocol. Bộ lọc có thể bỏ sót tiết lộ gián tiếp hoặc loại nhầm nội dung.

BGE-base chạy CPU bằng ONNX lượng tử hóa, với hai LogisticRegression head được huấn luyện từ 2,922 phát ngôn mang nhãn thăm dò cũ. Encoder giữ nguyên trọng số. Hai đợt tái sử dụng cùng classifier và codebook. Các ngưỡng đã cố định trước routing, chưa hiệu chỉnh thành xác suất đúng. Hydrogen nhận ngữ cảnh trước đó của từng phiên, không nhận nhãn teacher, rule hay dự đoán semantic. Hội thoại gán nhãn được tiếp tục để tái sử dụng ngữ cảnh, nên các đầu ra Hydrogen trước đó vẫn hiện diện trong lịch sử.

Nguồn nhãn cuối gồm 9 lượt semantic và 2,333 lượt Hydrogen. Tỷ lệ tự động chấp nhận qua semantic là 0.38%. Cấu hình hybrid hiện tại tạo mức giảm tải LLM rất nhỏ. Các nhãn đều là provisional silver labels và chưa được kiểm chứng độc lập.

## Phân bố và khả năng bao phủ thăm dò

| Miền | Phiên | Lượt | Strict | CI95 | Potential | NoFit | Ambiguous | Thiếu_ngữ_cảnh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | 100 | 2342 | 84.71% | 81.48%–87.36% | 86.55% | 12.60% | 1.84% | 0.85% |
| gre_quant | 50 | 1423 | 87.42% | 83.37%–90.54% | 88.97% | 10.33% | 1.55% | 0.70% |
| gre_verbal | 50 | 919 | 80.52% | 75.55%–85.17% | 82.81% | 16.10% | 2.29% | 1.09% |

Strict Coverage bằng EXACT_FIT/N, Potential Coverage bằng (EXACT_FIT + AMBIGUOUS)/N. N là số lượt hợp lệ đã được đánh giá, và ở lần chạy này toàn bộ lượt đã hoàn tất. Nhãn ứng viên và nhãn phụ được lưu riêng, không cộng vào tần suất nhãn chính. Tỷ lệ theo phát ngôn và trung bình theo phiên được tách trong dữ liệu thống kê.

Bootstrap percentile 95% dùng 2.000 lần lấy mẫu lại phiên trong từng đợt, miền và nhóm độ dài, với seed 20261217 cho kết quả gộp. Khoảng tin cậy mô tả biến thiên lấy mẫu có điều kiện trên các nhãn máy quan sát được, chưa bao gồm sai số gán nhãn. Các khoảng là pointwise, mang tính thăm dò. Mẫu cân bằng này không ước lượng trực tiếp phân bố tự nhiên của toàn StudentBench.

Số lượt EXACT_FIT là 1,984, AMBIGUOUS là 43, NO_FIT là 295, INSUFFICIENT_CONTEXT là 20. CI95 của Potential Coverage là 83.30%–89.11%. Danh sách NO_FIT và AMBIGUOUS đã được xuất riêng tư để phân tích định tính sau.

| Nhóm | Số_lượt | Phần_trăm |
| --- | --- | --- |
| question | 309 | 13.19% |
| evaluation | 290 | 12.38% |
| constructive | 1096 | 46.80% |
| active | 66 | 2.82% |
| metacognition | 219 | 9.35% |
| off_topic | 4 | 0.17% |

![Phân bố nhãn chính thăm dò](figures/hybrid100_label_distribution.png)

## R1, R2 và R3

| Phương_pháp | Đặc_trưng | Phiên |
| --- | --- | --- |
| R1 | 54 | 100 |
| R2 | 1057 | 100 |
| R3 | 376 | 100 |

R1 ghi số lượng, tỷ lệ, độ đa dạng và trạng thái chưa phân loại. R2 ghi chuyển tiếp liền kề ở cấp 14 nhãn, sáu nhóm và trạng thái mở rộng. R3 ghi đồng xuất hiện có thứ tự trong cửa sổ 1, 2, 3 và 5 lượt người học, với trọng số 1/khoảng cách và chuẩn hóa theo số cặp. Cửa sổ một lượt của R3 được suy ra từ ma trận R2 mở rộng. Các cửa sổ lớn hơn bổ sung cặp phi liền kề. Cạnh đồ thị biểu diễn quan hệ thứ tự quan sát được. Không suy ra quan hệ nhân quả hoặc phụ thuộc ngữ nghĩa.

Có 2,242 cặp liền kề, trong đó 562 cặp liên quan trạng thái chưa phân loại. Các trạng thái này được giữ trong chuỗi. Không nối hai lượt vốn không liền kề sau khi loại NO_FIT và không tạo cạnh giữa hai phiên.

Mỗi phiên có 20 đối chứng xáo trộn, tạo 2,000 bản đối chứng. Các bản này giữ nguyên thành phần nhãn và trạng thái của phiên, không tạo thêm quan sát độc lập. R1 bất biến qua đối chứng đã được kiểm tra cho từng phiên. Chênh lệch R2/R3 được tính theo phiên, so với trung bình đối chứng của chính phiên đó, rồi bootstrap 2.000 lần theo phiên trong từng tầng lấy mẫu.

| Đặc_trưng | Thật | Xáo_trộn | Chênh_lệch | CI95 |
| --- | --- | --- | --- | --- |
| r2_coarse_conditional_entropy | 0.7827 | 0.7759 | 0.0068 | -0.0348 đến 0.0517 |
| r2_coarse_self_rate | 0.5067 | 0.4740 | 0.0327 | 0.0071 đến 0.0595 |
| r2_fine_conditional_entropy | 0.8440 | 0.8835 | -0.0395 | -0.0915 đến 0.0122 |
| r2_fine_self_rate | 0.3739 | 0.3318 | 0.0420 | 0.0170 đến 0.0673 |
| r2_status_conditional_entropy | 1.0646 | 1.1183 | -0.0537 | -0.0879 đến -0.0187 |
| r2_status_self_rate | 0.3347 | 0.3018 | 0.0329 | 0.0109 đến 0.0546 |
| r3_w2_density | 0.4613 | 0.4938 | -0.0325 | -0.0518 đến -0.0129 |
| r3_w3_density | 0.5292 | 0.5630 | -0.0337 | -0.0554 đến -0.0131 |
| r3_w5_density | 0.6111 | 0.6403 | -0.0292 | -0.0493 đến -0.0088 |
| r3_w5_edge_entropy | 3.5115 | 3.5796 | -0.0680 | -0.1069 đến -0.0345 |
| r3_w5_reciprocity | 0.6208 | 0.6485 | -0.0277 | -0.0637 đến 0.0070 |

![Phân bố một số đặc trưng theo miền](figures/hybrid100_representations.png)

Một số đặc trưng của thứ tự nhãn quan sát được khác đối chứng xáo trộn, trong khi một số chênh lệch có khoảng tin cậy chứa 0. Kết quả định lượng cấu trúc của bộ nhãn thăm dò. Chưa có bằng chứng ở đây về giá trị dự báo bổ sung của R3, hiệu quả học tập hoặc quan hệ nhân quả. Hội thoại annotator được tiếp tục có thể gây phụ thuộc nối tiếp, vì vậy cấu trúc quan sát cũng có thể phản ánh tính nhất quán của annotator.

## Phạm vi kết luận và tái lập

Giữ T0 cho bộ biểu diễn thăm dò hiện tại. Tần suất và coverage chưa đủ để quyết định bổ sung nhãn hoặc mở rộng định nghĩa. Cần xem xét định tính các trường hợp không phù hợp và kiểm chứng nhãn độc lập trước khi khẳng định tính hợp lệ ngữ nghĩa. Không tính Cohen’s Kappa, không huấn luyện mô hình dự đoán kết quả học tập và không sử dụng holdout để phát triển hệ thống. Pretest/posttest chỉ được gắn vào bảng phân tích sau gán nhãn và được phân biệt với đặc trưng hành vi.

Các kiểm tra kỹ thuật đã đối chiếu ID, số lượng, thứ tự, văn bản nguồn, phân tập, trạng thái, số cặp và bất biến thành phần qua xáo trộn. Chúng không đo độ chính xác ngữ nghĩa. Dữ liệu hội thoại, nhãn, ma trận cấp phiên, đồ thị và bảng đặc trưng được giữ trong annotation_work/hybrid_bge100/. Code và báo cáo tổng hợp nằm trong repository. Model, cấu hình, seed, phiên bản và SHA256 được ghi trong provenance và các manifest.

Xem [thống kê annotation chi tiết](StudentBench_Hybrid100_annotation_report.md), [thống kê R1–R3 chi tiết](StudentBench_Hybrid100_R1_R2_R3_report.md) và [lệnh chạy lại](../experiments/hybrid_hydrogen50/README.md). Nguồn gồm [Wang et al.](https://doi.org/10.1007/s10639-024-13195-9), [StudentBench](https://huggingface.co/datasets/handshake-ai-research/studentbench) và [BGE-base](https://huggingface.co/BAAI/bge-base-en-v1.5).
