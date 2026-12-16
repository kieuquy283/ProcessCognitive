"""Generate an aggregate Vietnamese report from actual computed artifacts."""
import argparse
import json
from pathlib import Path
import sqlite3
import pandas as pd


def write_report(out,destination):
    checkpoint=json.loads((out/'annotation_checkpoint.json').read_text())
    provenance=json.loads((out/'provenance.json').read_text())
    historical=json.loads((out/'historical_final/summary.json').read_text())
    fresh=json.loads((out/'full_context_final/summary.json').read_text())
    sessions=pd.read_csv(out/'sessions_private.csv')
    valid=sessions[sessions.valid]
    db=sqlite3.connect(out/'checkpoint.sqlite')
    counts=pd.read_sql_query('SELECT session_id,count(*) turns FROM turns GROUP BY session_id',db)
    db.close()
    frame=valid.merge(counts,on='session_id')
    frame['sealed']=frame.split.ne('development')|frame.e5_holdout
    rows=[]
    for (domain,sealed),g in frame.groupby(['domain','sealed']):
        rows.append(f'| {domain} | {"Giữ kín" if sealed else "Development"} | {len(g)} | {int(g.turns.sum())} |')
    h=out/'historical_final'
    r1=pd.read_csv(h/'r1_features.csv')
    r2=pd.read_csv(h/'r2_features.csv')
    r3=pd.read_csv(h/'r3_features.csv')
    combined=pd.read_csv(h/'combined_features.csv')
    expanded_pairs=int(r2.status_pairs.sum())
    affected=int(r2.fine_affected_pairs.sum())
    features=[]
    for domain,g in r1.groupby('domain'):
        ids=g.session_id
        f2=r2[r2.session_id.isin(ids)]
        f3=r3[r3.session_id.isin(ids)]
        features.append(f'| {domain} | {len(g)} | {int(g.n_turns.sum())} | {g.fine_richness.mean():.3f} | {g.unresolved_rate.mean():.3f} | {f2.status_conditional_entropy.mean():.3f} | {f3.w5_density.mean():.3f} |')
    text=f'''# Biểu diễn hành vi StudentBench bằng R1, R2 và R3

Ngày 16/12/2026. **PARTIAL**. Đã triển khai và chạy ba biểu diễn cùng đối chứng xáo trộn. Chưa gán nhãn đầy đủ đoàn hệ. Các bảng lịch sử và ngữ cảnh đầy đủ dùng protocol khác nhau, không gộp để đưa ra kết luận tổng thể.

## Phạm vi thực tế

Đã kiểm tra nguồn tại revision `{provenance['revision']}`, đối chiếu SHA256 trích xuất với E1T. Metadata có {len(sessions)} phiên nguồn, {len(valid)} phiên hợp lệ và {int(counts.turns.sum())} lượt. Ba phiên QA không đạt vẫn nằm trong inventory nguồn. Giữ thông tin pretest, posttest, nhiệm vụ, tutor và thứ tự ở vùng riêng tư. Điểm chỉ ghép vào đặc trưng sau gán nhãn.

| Miền | Phân tập xử lý | Phiên hợp lệ | Lượt |
|---|---|---:|---:|
{chr(10).join(rows)}

Holdout hợp nhất E1/E5 vẫn giữ kín cho việc gán nhãn và biểu diễn. Chưa có bằng chứng hoàn tất điều kiện review/freeze gốc để xử lý T0 trên các phiên này. Các ID lặp giữ cờ, cần tính đến phụ thuộc khi phân tích tiếp.

Đã tái sử dụng {historical['represented_sessions']} phiên và {historical['represented_turns']} lượt E1T để kiểm tra biểu diễn lịch sử. Chúng có ngữ cảnh rút gọn, chưa đạt protocol ngữ cảnh đầy đủ. Lần này mới gán {checkpoint['full_context_labeled_turns']} lượt, hoàn tất {checkpoint['full_context_complete_sessions']} phiên, gồm Quant và Verbal. Mẫu mới được chọn để kiểm tra đầu cuối, không đại diện thống kê. Model được môi trường hiện tại xác định là gpt-6.1-sol; reasoning effort không có metadata xác minh. Không suy rằng model này trùng định danh Astra của pilot cũ.

## Phương pháp đã cố định

R1 gồm số lượng và tỷ lệ 14 nhãn chính, sáu nhóm, tỷ lệ ba trạng thái chưa phân loại, richness, entropy cơ số 2 và evenness. Tỷ lệ chia cho tất cả lượt; entropy hành vi chỉ tính trên lượt rõ. Không cộng ứng viên hoặc mã phụ vào mã chính.

R2 giữ toàn bộ chuỗi người học theo trajectory_position. Ma trận cấp nhãn và nhóm chỉ đếm cặp liền kề đủ mã. Ma trận 17 trạng thái giữ các lượt chưa phân loại. Lưu số lượng, xác suất theo hàng, vector đặc trưng, bigram, trigram và entropy có điều kiện. Không nối qua khoảng trống hoặc giữa các phiên.

R3 dùng đồ thị có hướng trên 17 trạng thái, cửa sổ tích lũy 1..W với W bằng 1, 2, 3, 5. Mỗi cặp cách d lượt có trọng số 1/d/P, P là số cặp của phiên trong cửa sổ. Lưu đóng góp từng lag, ma trận 17×17, strength, PageRank, density, reciprocity và entropy. Density và reciprocity bỏ self loop, dùng tập nút có quan sát. R3 ở W=1 bằng chuyển tiếp mở rộng chuẩn hóa. Các cạnh phi liền kề ở cửa sổ lớn chỉ biểu thị đồng xuất hiện có thứ tự.

Mỗi phiên có {historical['shuffles']} đối chứng xáo trộn giữ nguyên cả trạng thái chưa phân loại. Seed gốc {historical['seed']}, seed từng phiên và lần lặp được suy từ SHA256. R1 phải bất biến. Lưu chuỗi xáo trộn và đặc trưng R2/R3 để có thể dựng lại ma trận.

## Kết quả mô tả đã tính

Ở nhánh lịch sử có {len(combined)} dòng đặc trưng hoàn chỉnh. Số cặp liền kề là {expanded_pairs}, trong đó {affected} cặp chạm trạng thái chưa phân loại. Đã tạo {len(r1)*historical['shuffles']} chuỗi đối chứng lịch sử. Ở nhánh ngữ cảnh đầy đủ có {fresh['represented_sessions']} phiên, {fresh['represented_turns']} lượt và {fresh['represented_sessions']*fresh['shuffles']} đối chứng.

| Miền, nhãn lịch sử | Phiên | Lượt | Richness trung bình | Tỷ lệ thiếu trung bình phiên | Entropy chuyển tiếp có điều kiện, bit | Density W=5 trung bình |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(features)}

Các con số mô tả chỉ áp dụng cho tập có nhãn. Chưa xác định mối liên hệ với học tập, giá trị dự báo hoặc lợi ích của R3 so với R1/R2. Kích thước lớp, độ dài chuỗi và tutor có thể ảnh hưởng mạnh đến các đặc trưng.

## Kiểm tra và tái lập

Kiểm thử đơn vị bao phủ chuẩn hóa hàng, không bắc cầu, khoảng cách, trọng số, bất biến thành phần, tính nhạy thứ tự, phiên suy biến, không nối phiên, loại ngữ cảnh đánh giá và từ chối mở holdout. Kiểm tra dữ liệu thật xác minh ID, số lượng, thứ tự, hữu hạn, tổng cặp/bộ ba, seed và tổng trọng số. Đã chạy lại nhánh lịch sử độc lập với cùng seed và đối chiếu chính xác các bảng CSV trước khi thêm bảng inventory rộng. Các ảnh cơ bản được tạo bằng matplotlib, không có dashboard.

## Tệp đầu ra

`annotation_work/behavioral_full/` chứa SQLite checkpoint, CSV nhãn mới, archive ngữ cảnh/quyết định và metadata nguồn. `historical_final/` và `full_context_final/` chứa r1_features.csv, r2_features.csv, r3_features.csv, combined_features.csv, combined_all_sessions.csv, cohort_status.csv, transitions.csv, graph_edges_by_lag.csv, graph_matrices.csv, graph_nodes.csv, sequences.csv, ngrams.csv, shuffle_controls.csv, summary.json, output_hashes.json và figures/. Bảng all_sessions có một dòng mỗi phiên hợp lệ, đặc trưng phiên chưa hoàn tất để thiếu, không điền 0. Dữ liệu này riêng tư.

## Phần chưa hoàn thành và giới hạn

Còn {checkpoint['eligible_turns']-checkpoint['full_context_labeled_turns']} lượt chưa có quyết định theo protocol mới, bao gồm cả holdout đang khóa. Pipeline không có dịch vụ suy luận LLM tự động đang được cấu hình; quyết định ngữ nghĩa hiện được Codex nhập trong phiên làm việc theo từng lượt. Chạy script không tự sinh nhãn cho các lượt còn lại. Đây là khối lượng công việc đang chờ, không phải lỗi tải dữ liệu. Các nhãn cũ chưa thể được nhập như nhãn đầy đủ ngữ cảnh.

Bộ lọc bảo thủ giữ riêng những thông điệp nhắc tới điểm, assessment hoặc năng lực. Đây là lọc ngữ cảnh, không phải classifier hành vi. Nó có thể bỏ thông tin hữu ích và không bảo đảm phát hiện mọi tiết lộ gián tiếp. Cần tiếp tục rà soát khi gán nhãn. Model effort chưa xác minh. T0 chưa có đánh giá độc lập. Các biểu diễn đều mang tính thăm dò.

Để hoàn tất đoàn hệ cần tiếp tục gán nhãn development với checkpoint hiện tại, kiểm tra chất lượng độc lập, hoàn tất điều kiện protocol trước khi xử lý holdout, rồi dựng đặc trưng ở thư mục snapshot mới. Không cần huấn luyện ML trong giai đoạn này. Các lựa chọn W, trọng số, PageRank và số lần xáo trộn đã được cố định trong protocol, chưa chọn theo điểm học tập.
'''
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(text,encoding='utf8')
    (out/'report.md').write_text(text,encoding='utf8')
    print(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args();write_report(args.out,args.report)
