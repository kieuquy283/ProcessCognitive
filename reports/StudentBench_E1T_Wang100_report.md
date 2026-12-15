# E1T-Wang-100 — Khả năng chuyển giao hệ thống hành vi Wang sang StudentBench

**15/12/2026 · PARTIAL**. Đã gán nhãn thăm dò 2.641/2.641 lượt, đủ 100/100 phiên. Tỷ lệ khớp rõ là **73,95%**. Khuyến nghị thử T1 trước khi thay đổi phạm vi mã. Chưa xác minh đầy đủ ngữ cảnh từng lượt và định danh mô hình Astra. Đây là nhãn bạc tạm thời của một nguồn.

## 1. Mục tiêu

Kiểm tra liệu hành vi quan sát được ở người học GRE có thể được mô tả bằng bộ mã vốn xây dựng cho dạy kèm toán K12. Phân tích tập trung vào độ bao phủ, khả năng phân biệt và tính liên tục của chuỗi. Thiết kế không kiểm định hiệu quả học tập.

## 2. Cơ sở khoa học

[Wang và cộng sự (2025)](https://link.springer.com/article/10.1007/s10639-024-13195-9) tích hợp ICAP, SEDA và Cambridge Dialogue Analysis Scheme. Hai nhóm hỏi và đánh giá thể hiện tương tác, hai nhóm kiến tạo và tích cực phản ánh cách tham gia. Tác giả bổ sung siêu nhận thức và ngoài chủ đề, bỏ trạng thái thụ động khó quan sát. [Bảng 2](https://link.springer.com/article/10.1007/s10639-024-13195-9/tables/2) xác nhận đủ 14 mã học sinh theo đề cương, gồm cả RFQ. KS chỉ dành cho gia sư.

Trong nghiên cứu gốc, hai nhà nghiên cứu được huấn luyện ba vòng, gán nhãn 9.257 tin nhắn từ 1.000 phiên, đạt Cohen κ 0,83 và thảo luận bất đồng. F1 trung bình 0,89 của RoBERTa qua năm phần kiểm định là kết quả khác. Cả hai không đo độ tin cậy của E1T. Tác giả nêu giới hạn về một nền tảng, một quốc gia, phân bố cấp học, độ đầy đủ của mã, sai lệch mô hình và phân tích độ trễ một bước.

E1T dùng [phân tích nội dung định hướng](https://doi.org/10.1177/1049732305276687) để kiểm tra mã cố định trước khi phân tích phần dư. Chưa thấy chỉ dẫn rõ về thứ tự ưu tiên khi có nhiều chức năng trong mục 3.2–3.3. Việc giữ một mã chính và ghi riêng chức năng phụ là lựa chọn của pilot.

## 3. Dữ liệu và phương pháp

Khôi phục [StudentBench tại revision cố định](https://huggingface.co/datasets/handshake-ai-research/studentbench/tree/304c8d63c726e72b60510bba3a44454fc0726721) qua Git. Chạy lại trích xuất theo mã nghiên cứu ba1f566. Đếm được 1.139 phiên Quant và 1.000 Verbal. Một phiên Quant và hai phiên Verbal bị loại do thời điểm giao với posttest không rõ. Còn 2.136 phiên với 52.601 lượt. Bốn SHA256 của hai bảng nguồn, manifest và tập khóa đều trùng [báo cáo 08/12](StudentBench_E1B_1-3_execution_2026-12-08.md). Xác minh này áp dụng cho dữ liệu trích xuất, không thay thế kiểm định toàn bộ snapshot.

Chạy lại E1 với seed 20261126, giữ nguyên logic chọn và ghi nhận toàn bộ phân tập trước khi lấy 280 lượt. Bước máy tính khôi phục nguồn có xử lý các phiên sau đó được xác định là holdout. Không xuất phiếu holdout cho người gán nhãn hoặc dùng các lượt đó phát triển T0. Loại 640 phiên giữ riêng E1, 172 phiên E5 Quant theo cách chia của E8 và 150 ID lặp trong đoàn hệ. Các tập loại trừ giao nhau. E5 chỉ áp dụng trong phạm vi đoàn hệ Quant cũ. Khung development còn 635 Quant và 644 Verbal. Lấy 50 phiên mỗi miền không hoàn lại, theo thứ tự Quant rồi Verbal, ID tăng dần trước khi lấy mẫu bằng Python Random(20261215). ID biểu thị phiên, chưa xác nhận người học độc lập.

Mỗi tin nhắn học sinh có nội dung được giữ nguyên đơn vị và sắp theo vị trí trong phiên. Không dùng điểm đầu vào, đầu ra hay lượt tương lai. Mỗi đợt đưa tối đa một lượt tiếp theo mỗi phiên cho Codex. Người gán nhãn chọn mã ngữ nghĩa và lý do, chương trình chỉ ghi quyết định và kiểm tra cấu trúc. Không suy mã từ từ khóa. T0 và danh sách mẫu được khóa bằng SHA256. Có lưu bản đầu và nhật ký rà soát 25 hàng cùng nguồn.

**Sai lệch so với đề cương.** Đầu vào chứa tối đa sáu tin nhắn trước, phản hồi gần nhất cho mọi lượt và văn bản nhiệm vụ cho 2.582 lượt. Khi gán thực tế, phần lớn lượt chỉ được xem cùng đoạn cuối phản hồi gần nhất, nhiều đợt chỉ 15–22 ký tự. Đã mở rộng ngữ cảnh cho một số trường hợp khó. Chưa đọc hệ thống toàn bộ ngữ cảnh từng lượt. Trường bằng chứng thường lặp lại phát ngôn, nhiều lý do dùng chung diễn đạt ngắn. Môi trường không xác nhận ID Astra hoặc mức suy luận. Các hạn chế này có thể làm thay đổi cả quyết định khớp rõ.

## 4. Kết quả gán nhãn

Có 1.953 lượt khớp rõ, trong đó 182 lượt có ghi chức năng phụ. Có 290 lượt phân vân giữa các mã, 374 lượt rõ chức năng nhưng không khớp và 24 lượt thiếu ngữ cảnh. Mã phụ và ứng viên không được cộng vào phân bố chính. Tỷ lệ ở bảng dưới chia cho toàn bộ lượt tương ứng. Trung bình phiên tính tỷ lệ riêng từng phiên rồi lấy trung bình không trọng số. Sáu dòng cuối lần lượt là hỏi, đánh giá, kiến tạo, tham gia tích cực, siêu nhận thức và ngoài chủ đề.

Mã hoặc nhóm|Lượt|% lượt|Phiên có mã|Lượt/phiên|% trung bình phiên|% Quant|% Verbal
---|---:|---:|---:|---:|---:|---:|---:
CQ|33|1.25|20|0.33|2.61|0.76|1.96
PQ|214|8.10|57|2.14|9.13|10.01|5.32
REQ|73|2.76|33|0.73|4.12|2.23|3.54
EVQ|159|6.02|41|1.59|4.69|5.74|6.44
A|41|1.55|23|0.41|1.24|1.21|2.05
FB|116|4.39|41|1.16|4.34|5.35|2.99
C|783|29.65|77|7.83|23.91|30.40|28.54
P|88|3.33|25|0.88|2.22|5.42|0.28
RE|182|6.89|52|1.82|7.50|3.82|11.38
AP|23|0.87|13|0.23|1.29|0.96|0.75
RFQ|0|0.00|0|0.00|0.00|0.00|0.00
RF|86|3.26|42|0.86|3.77|3.06|3.54
RFN|151|5.72|55|1.51|6.19|5.74|5.69
OT|4|0.15|3|0.04|0.11|0.25|0.00
question|320|12.12|74|3.20|15.87|13.00|10.82
evaluation|316|11.97|68|3.16|10.27|12.30|11.47
constructive|1053|39.87|84|10.53|33.63|39.64|40.21
active|23|0.87|13|0.23|1.29|0.96|0.75
metacognition|237|8.97|69|2.37|9.96|8.80|9.24
off_topic|4|0.15|3|0.04|0.11|0.25|0.00

C chiếm 29,65% toàn mẫu và xuất hiện trong 77 phiên. C phổ biến gấp gần 196 lần OT, mã hiếm nhất có quan sát. Không có RFQ khớp rõ. Đáp án ngắn được xem là C nếu thực sự đề xuất lời giải trong ngữ cảnh. Cách hiểu này cần kiểm tra riêng vì có thể làm tăng mạnh C. Tự sửa có thể chỉ thay lựa chọn, có thể giải thích bằng chứng hoặc tự đánh giá sai sót. Ba trường hợp cần phân biệt lần lượt với C, RE và RF.

## 5. Kết quả thống kê

Miền|Phiên|Lượt|Lượt/phiên|Trung vị|Khoảng|Ký tự trung bình|Ký tự trung vị
---|---:|---:|---:|---:|---:|---:|---:
Quant|50|1.569|31,38|25,5|4–99|40,29|26
Verbal|50|1.072|21,44|16,5|3–87|59,20|40
Gộp|100|2.641|26,41|21,5|3–99|47,96|31

Khoảng tứ phân vị độ dài toàn mẫu là 13–64 ký tự, cực trị 1–837. Mỗi phiên có trọng số bằng nhau cho tỷ lệ khớp rõ trung bình 71,13%, Quant 71,55% và Verbal 70,72%. Phiên dài đóng góp nhiều hơn vào tỷ lệ theo lượt.

Mỗi ô dưới ghi số lượt, tỷ lệ % và khoảng tin cậy 95% theo phần trăm vị từ 5.000 lần lấy lại nguyên phiên trong từng miền bằng seed 20261215. Bao phủ tiềm năng cộng nhóm phân vân vào nhóm khớp rõ. Đây là kịch bản nếu phân giải được mọi trường hợp phân vân.

Chỉ số|Quant|Verbal|Gộp
---|---|---|---
Khớp rõ|1.176 · 74,95 [70,20–79,25]|777 · 72,48 [67,71–77,22]|1.953 · 73,95 [70,49–77,15]
Tiềm năng|1.388 · 88,46 [84,63–91,86]|855 · 79,76 [75,21–84,15]|2.243 · 84,93 [81,90–87,76]
Không khớp|165 · 10,52 [7,27–14,32]|209 · 19,50 [15,14–23,97]|374 · 14,16 [11,42–17,10]
Phân vân|212 · 13,51 [10,75–16,61]|78 · 7,28 [5,01–9,95]|290 · 10,98 [9,04–13,06]
Thiếu ngữ cảnh|16 · 1,02 [0,49–1,71]|8 · 0,75 [0,29–1,24]|24 · 0,91 [0,53–1,34]

Sau khi nhân tổng từng tầng với 635/50 và 644/50 trước khi lập tỷ số, tỷ lệ khớp rõ cho khung đủ điều kiện là 73,94% [70,48–77,15], tiềm năng 84,90% [81,87–87,73]. Không suy rộng sang các phiên bị loại hoặc toàn bộ StudentBench.

Chênh lệch Quant trừ Verbal về khớp rõ là 2,47 điểm phần trăm [−4,38 đến 8,96]. Chưa xác định miền nào cao hơn. Quant phân vân nhiều hơn 6,24 điểm [2,50 đến 10,06] và không khớp ít hơn 8,98 điểm [−14,71 đến −3,14]. PQ và P phổ biến hơn trong Quant, còn RE phổ biến hơn trong Verbal. Kết quả mô tả nhiều so sánh, chưa điều chỉnh kiểm định đồng thời.

Trong 2.541 cặp liên tiếp có 1.449 cặp đủ hai mã chính. 1.092 cặp (42,98%) chạm trạng thái chưa phân loại. Tỷ lệ tự chuyển là 35,89% ở 14 mã và 50,45% ở sáu nhóm trên 1.449 cặp, 27,00% trong ma trận 17 trạng thái trên toàn bộ cặp. C → C xuất hiện 351 lần, RFN → C 53 lần và C → RE 52 lần. Có 165 bộ ba C → C → C và 49 bộ ba liên tiếp không khớp. Không nối qua lượt thiếu mã hoặc ranh giới phiên.

## 6. Phân tích hành vi chưa được bao phủ

Chín dòng đầu dùng mẫu số 374 NO_FIT. Tám dòng sau dùng 290 AMBIGUOUS. Nhóm chức năng được tổng hợp từ lý do đã gán và cặp ứng viên. Minh họa diễn giải chức năng, không trích hội thoại. Q/V là số lượt theo miền. Cột cuối chỉ hướng cần thử.

Chức năng|Lượt|% nhóm|Phiên|Q/V|Mã gần|Minh họa và ranh giới|Hướng
---|---:|---:|---:|---|---|---|---
Nghĩa từ|80|21.39|28|7/73|CQ|Xin định nghĩa một từ, chưa hỏi ý tưởng giải|T2
Điều phối bài|63|16.84|34|34/29|AP|Xin bài khác hay chuyển phần, vượt quá ghi nhận|T2
Trợ giúp chung|61|16.31|25|38/23|CQ|Xin hỗ trợ nhưng chưa rõ cần ý tưởng nào|T1
Xin kết quả hoặc dữ kiện|53|14.17|26|36/17|CQ|Nhờ tính hộ hay nêu đáp án, không xin ý tưởng|T2
Giao diện và công cụ|49|13.10|26|12/37|FB|Báo không chọn được phương án, đối tượng là hệ thống|T2
Chuyển đề|26|6.95|9|17/9|C|Gửi lại đề theo yêu cầu, chưa đóng góp lời giải|T2
Điều chỉnh AI|22|5.88|11|12/10|FB|Đề nghị AI chờ trước khi tiết lộ, không nhất thiết đánh giá câu trước|T2
Làm rõ đề|19|5.08|15|9/10|PQ|Hỏi đề yêu cầu gì, chưa hỏi cách giải|T1
Động viên|1|0.27|1|0/1|CQ|Xin khích lệ tập trung, không tìm phương án giải|Chờ
Đáp án thăm dò|145|50.00|48|94/51|C/EVQ|Đưa con số dưới dạng nghi vấn, chưa rõ có xin kiểm tra|T1
Biểu thức|57|19.66|29|57/0|C/P|Một phép chia có thể là đáp án hoặc bước tính|T1
Kiểm tra thủ tục|51|17.59|27|42/9|EVQ/PQ|Hỏi có nên thế số, có thể xin cách làm hoặc kiểm chứng|T1
Đồng ý hay tiếp nhận|18|6.21|12|7/11|A/AP|Lời đáp thuận ngắn không nêu đối tượng tán thành|T1
Tiếp nhận hay tự đánh giá|14|4.83|10|9/5|AP/RF|Báo đã hiểu có thể chỉ để tiếp tục|T1
Bước hay lý do|3|1.03|2|3/0|PQ/REQ|Hỏi cách ra kết quả có thể đòi biện minh|T1
Ý tưởng hay kỹ thuật|1|0.34|1|0/1|CQ/PQ|Hỏi lối giải ngắn hơn không chỉ rõ loại tư vấn|T1
Ý kiến hay lập luận|1|0.34|1|0/1|C/RE|Diễn giải nghĩa có thể đồng thời là căn cứ|T1

Yêu cầu nghĩa từ chiếm 73/209 trường hợp không khớp của Verbal. Toàn bộ 57 trường hợp C/P thuộc Quant. Riêng cặp C/EVQ chiếm một nửa số lượt phân vân. Minh họa và quy tắc ngữ cảnh nên được kiểm tra trước khi xem sự lưỡng nghĩa là thiếu mã.

[RECIPE4U](https://arxiv.org/abs/2403.08272) đặt ý định người học trong nhiệm vụ viết tiếng Anh. [StudyChat](https://huggingface.co/datasets/wmcnicho/StudyChat) cung cấp bối cảnh sinh viên dùng ChatGPT trong môn AI. Có thể đối chiếu mục đích xin thông tin, nhờ thực hiện và tìm gợi ý giữa nhiệm vụ. [ISO 24617-2](https://www.iso.org/standard/76443.html) gợi ý tách chiều quản lý tương tác và phản hồi. SEDA hỗ trợ xem xét phát ngôn có đóng góp lập luận chung hay chỉ chuyển đề. Chưa kiểm chứng ánh xạ từng mã giữa các hệ thống.

## 7. Phản biện và hạn chế

Trong 14 cấu hình AI tutor, tỷ lệ khớp rõ từ 59,09% đến 84,21%, mỗi cấu hình chỉ có 3–13 phiên. Hai cực trị lần lượt có 66 và 95 lượt. Phân bố theo tutor chịu ảnh hưởng của nhiệm vụ và độ dài phiên. Không thể quy chênh lệch cho tutor. Một mẫu câu phản đối đáp án rồi chuyển bài lặp 49 lần trong 19 phiên, tương ứng 42,24% số FB. Chưa xác minh câu này có được giao diện tạo sẵn hay không. Nếu bỏ riêng 49 lượt đó trong phép kiểm tra độ nhạy về tỷ lệ, khớp rõ còn 1.904/2.592, khoảng 73,46%. Các ma trận chính vẫn giữ đủ lượt.

Đơn vị tin nhắn gộp nhiều hành động, còn chuỗi chỉ của học sinh bỏ qua vai trò trung gian của gia sư. Khoảng tin cậy phản ánh lấy mẫu phiên, không bao hàm sai số mã hóa. Một nguồn có thể sử dụng cùng một tiêu chí sai nhiều lần. Không tính κ, không diễn giải tần suất thành hiệu quả hoặc quan hệ nhân quả. Các mốc thời gian dùng để kiểm tra biên dữ liệu, không dùng làm bằng chứng ngữ nghĩa.

## 8. Đánh giá khả năng kế thừa Wang

Giữ T0 làm đối chứng. Ưu tiên **T1** với ví dụ đối sánh C/EVQ, C/P, EVQ/PQ và A/AP, dựa trên các nhóm phân vân ở mục 6. Cần đọc câu hỏi trước, xác định đối tượng được đánh giá và phân biệt nêu kết quả với mô tả thao tác. Với yêu cầu trợ giúp chung, chỉ gán theo T1 nếu ngữ cảnh xác nhận chức năng sẵn có.

Chỉ thử **T2** nếu việc đọc đủ ngữ cảnh và T1 vẫn để lại các nhóm lặp ở nhiều phiên. Đầu tiên nên thử tách xin nghĩa từ và xin kết quả, đồng thời ghi điều phối, giao diện và cách AI trả lời ở một chiều riêng. Nguồn đề xuất là các nhóm NO_FIT ở mục 6 và đối chiếu ý định, quản lý hội thoại. Chưa đưa các mã này vào T0. Một trường hợp xin động viên chưa đủ căn cứ lập mã mới.

## 9. Hướng nghiên cứu tiếp theo

Dữ liệu hiện dùng được để khảo sát chuỗi và đồ thị chuyển tiếp có đánh dấu trạng thái thiếu. Cạnh liền kề không chứng minh quan hệ phụ thuộc. Muốn xây dựng đồ thị phụ thuộc cần chú giải đích tham chiếu, liên kết với nhiệm vụ và phản hồi AI, rồi kiểm tra độc lập. Tỷ lệ cặp bị ảnh hưởng cao khiến việc chỉ giữ cặp đủ mã dễ lệch về phiên có nhiều câu trả lời ngắn.

Trước khi gán toàn bộ hoặc huấn luyện ML, cần đọc lại đủ ngữ cảnh, xác minh mô hình, khóa phiên bản, dùng người gán độc lập trên mẫu development mới, báo cáo đồng thuận theo mã và miền, phân tích lỗi ở lớp hiếm và so sánh T0/T1/T2 ngoài mẫu xây dựng. Tách dữ liệu theo phiên, nhóm người lặp và nhiệm vụ khi có thể. Đánh giá độ nhạy khi đổi đơn vị, loại câu mẫu, thay tutor và giữ trạng thái thiếu. Chưa có cơ sở huấn luyện bộ phân loại 14 lớp tin cậy khi RFQ chưa có mẫu rõ và OT chỉ có bốn lượt.
