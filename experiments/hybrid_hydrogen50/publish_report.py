"""Publish aggregate-only Markdown and figures from a completed private run."""
import argparse,json,shutil
from pathlib import Path
import pandas as pd

def publish(source,reports):
    s=json.loads((source/'statistics.json').read_text(encoding='utf8'));provenance=json.loads((source/'provenance.json').read_text(encoding='utf8'));r=source/'representations';rs=json.loads((r/'statistics.json').read_text(encoding='utf8'));assert s['sessions']==100 and s['pending_turns']==0 and rs['represented_sessions']==s['sessions']
    target=reports/'StudentBench_Hybrid100_summary.md'
    if target.exists():raise ValueError('Preserve existing summary')
    def table(rows,cols):return '| '+' | '.join(cols)+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+''.join('| '+' | '.join(str(row.get(c,'')) for c in cols)+' |\n' for row in rows)+'\n'
    pct=lambda x:f'{100*x:.2f}%'
    ci=lambda domain,metric:'–'.join(f'{100*s["coverage_ci95"][domain][metric][k]:.2f}%' for k in ['lower','upper'])
    labels=pd.read_csv(source/'label_distribution.csv');categories=pd.read_csv(source/'category_distribution.csv');a=pd.read_csv(source/'annotations_provisional.csv',keep_default_na=False);sources=a.label_source.value_counts().to_dict();semantic=int(a.label_source.ne('HYDROGEN').sum())
    catalog=json.loads((r/'feature_dictionary.json').read_text(encoding='utf8'));paired=pd.read_csv(r/'paired_bootstrap_intervals.csv');allpairs=paired[paired.domain.eq('ALL')]
    text='# Thực nghiệm Hybrid Wang T0 và biểu diễn hành vi trên 100 phiên StudentBench\n\n'
    text+=f'Đã hoàn tất {s["sessions"]} phiên development với {s["eligible_turns"]:,} phát ngôn đủ điều kiện. Mẫu gồm hai đợt không giao nhau, mỗi đợt 25 Quant và 25 Verbal. Seed lấy mẫu lần lượt là 20261217 và 20261218. Các phiên huấn luyện, holdout E1/E5, phiên lặp đã công bố và phiên không hợp lệ được loại trước khi lấy mẫu. Mã phiên không xác nhận danh tính cá nhân độc lập.\n\n'
    text+='Dữ liệu dùng revision `304c8d63c726e72b60510bba3a44454fc0726721`. Codebook Wang T0 giữ nguyên 14 nhãn người học và sáu nhóm. Đơn vị gán nhãn là student_message hợp lệ, bảo toàn trajectory_position. Thông tin điểm và sự kiện đánh giá được loại khỏi đầu vào gán nhãn theo bộ lọc đã ghi trong protocol. Bộ lọc có thể bỏ sót tiết lộ gián tiếp hoặc loại nhầm nội dung.\n\n'
    text+=f'BGE-base chạy CPU bằng ONNX lượng tử hóa, với hai LogisticRegression head được huấn luyện từ {provenance["teacher_count"]:,} phát ngôn mang nhãn thăm dò cũ. Encoder giữ nguyên trọng số. Hai đợt tái sử dụng cùng classifier và codebook. Các ngưỡng đã cố định trước routing, chưa hiệu chỉnh thành xác suất đúng. Hydrogen nhận ngữ cảnh trước đó của từng phiên, không nhận nhãn teacher, rule hay dự đoán semantic. Hội thoại gán nhãn được tiếp tục để tái sử dụng ngữ cảnh, nên các đầu ra Hydrogen trước đó vẫn hiện diện trong lịch sử.\n\n'
    text+=f'Nguồn nhãn cuối gồm {semantic} lượt semantic và {sources.get("HYDROGEN",0):,} lượt Hydrogen. Tỷ lệ tự động chấp nhận qua semantic là {100*semantic/len(a):.2f}%. Cấu hình hybrid hiện tại tạo mức giảm tải LLM rất nhỏ. Các nhãn đều là provisional silver labels và chưa được kiểm chứng độc lập.\n\n'
    text+='## Phân bố và khả năng bao phủ thăm dò\n\n'
    rows=[]
    for d in s['domain_summary']:
        rows.append(dict(Miền=d['domain'],Phiên=d['sessions'],Lượt=d['evaluated'],Strict=pct(d['strict_coverage']),CI95=ci(d['domain'],'STRICT_COVERAGE'),Potential=pct(d['potential_coverage']),NoFit=pct(d['no_fit_rate']),Ambiguous=pct(d['ambiguous_rate']),Thiếu_ngữ_cảnh=pct(d['insufficient_context_rate'])))
    text+=table(rows,['Miền','Phiên','Lượt','Strict','CI95','Potential','NoFit','Ambiguous','Thiếu_ngữ_cảnh'])
    text+='Strict Coverage bằng EXACT_FIT/N, Potential Coverage bằng (EXACT_FIT + AMBIGUOUS)/N. N là số lượt hợp lệ đã được đánh giá, và ở lần chạy này toàn bộ lượt đã hoàn tất. Nhãn ứng viên và nhãn phụ được lưu riêng, không cộng vào tần suất nhãn chính. Tỷ lệ theo phát ngôn và trung bình theo phiên được tách trong dữ liệu thống kê.\n\n'
    text+='Bootstrap percentile 95% dùng 2.000 lần lấy mẫu lại phiên trong từng đợt, miền và nhóm độ dài, với seed 20261217 cho kết quả gộp. Khoảng tin cậy mô tả biến thiên lấy mẫu có điều kiện trên các nhãn máy quan sát được, chưa bao gồm sai số gán nhãn. Các khoảng là pointwise, mang tính thăm dò. Mẫu cân bằng này không ước lượng trực tiếp phân bố tự nhiên của toàn StudentBench.\n\n'
    overall=s['domain_summary'][0]
    text+=f'Số lượt EXACT_FIT là {overall["EXACT_FIT"]:,}, AMBIGUOUS là {overall["AMBIGUOUS"]}, NO_FIT là {overall["NO_FIT"]}, INSUFFICIENT_CONTEXT là {overall["INSUFFICIENT_CONTEXT"]}. CI95 của Potential Coverage là {ci("ALL","POTENTIAL_COVERAGE")}. Danh sách NO_FIT và AMBIGUOUS đã được xuất riêng tư để phân tích định tính sau.\n\n'
    rows=[dict(Nhóm=row.category,Số_lượt=int(row['count']),Phần_trăm=f'{row.percent_evaluated:.2f}%') for _,row in categories[categories.domain.eq('ALL')].iterrows()]
    text+=table(rows,['Nhóm','Số_lượt','Phần_trăm'])
    text+='![Phân bố nhãn chính thăm dò](figures/hybrid100_label_distribution.png)\n\n'
    text+='## R1, R2 và R3\n\n'
    rows=[dict(Phương_pháp=key.upper(),Đặc_trưng=len(value),Phiên=rs['represented_sessions']) for key,value in catalog['behavioral_features'].items()];text+=table(rows,['Phương_pháp','Đặc_trưng','Phiên'])
    text+='R1 ghi số lượng, tỷ lệ, độ đa dạng và trạng thái chưa phân loại. R2 ghi chuyển tiếp liền kề ở cấp 14 nhãn, sáu nhóm và trạng thái mở rộng. R3 ghi đồng xuất hiện có thứ tự trong cửa sổ 1, 2, 3 và 5 lượt người học, với trọng số 1/khoảng cách và chuẩn hóa theo số cặp. Cửa sổ một lượt của R3 được suy ra từ ma trận R2 mở rộng. Các cửa sổ lớn hơn bổ sung cặp phi liền kề. Cạnh đồ thị biểu diễn quan hệ thứ tự quan sát được. Không suy ra quan hệ nhân quả hoặc phụ thuộc ngữ nghĩa.\n\n'
    text+=f'Có {s["transition_pairs"]:,} cặp liền kề, trong đó {s["pairs_affected_by_unresolved_or_pending"]} cặp liên quan trạng thái chưa phân loại. Các trạng thái này được giữ trong chuỗi. Không nối hai lượt vốn không liền kề sau khi loại NO_FIT và không tạo cạnh giữa hai phiên.\n\n'
    text+=f'Mỗi phiên có {rs["shuffle_replicates"]} đối chứng xáo trộn, tạo {rs["represented_sessions"]*rs["shuffle_replicates"]:,} bản đối chứng. Các bản này giữ nguyên thành phần nhãn và trạng thái của phiên, không tạo thêm quan sát độc lập. R1 bất biến qua đối chứng đã được kiểm tra cho từng phiên. Chênh lệch R2/R3 được tính theo phiên, so với trung bình đối chứng của chính phiên đó, rồi bootstrap 2.000 lần theo phiên trong từng tầng lấy mẫu.\n\n'
    rows=[]
    for _,row in allpairs.iterrows():rows.append(dict(Đặc_trưng=row.metric,Thật=f'{row.mean_real:.4f}',Xáo_trộn=f'{row.mean_shuffle:.4f}',Chênh_lệch=f'{row.mean_difference:.4f}',CI95=f'{row.lower:.4f} đến {row.upper:.4f}'))
    text+=table(rows,['Đặc_trưng','Thật','Xáo_trộn','Chênh_lệch','CI95'])
    text+='![Phân bố một số đặc trưng theo miền](figures/hybrid100_representations.png)\n\n'
    text+='Một số đặc trưng của thứ tự nhãn quan sát được khác đối chứng xáo trộn, trong khi một số chênh lệch có khoảng tin cậy chứa 0. Kết quả định lượng cấu trúc của bộ nhãn thăm dò. Chưa có bằng chứng ở đây về giá trị dự báo bổ sung của R3, hiệu quả học tập hoặc quan hệ nhân quả. Hội thoại annotator được tiếp tục có thể gây phụ thuộc nối tiếp, vì vậy cấu trúc quan sát cũng có thể phản ánh tính nhất quán của annotator.\n\n'
    text+='## Phạm vi kết luận và tái lập\n\n'
    text+='Giữ T0 cho bộ biểu diễn thăm dò hiện tại. Tần suất và coverage chưa đủ để quyết định bổ sung nhãn hoặc mở rộng định nghĩa. Cần xem xét định tính các trường hợp không phù hợp và kiểm chứng nhãn độc lập trước khi khẳng định tính hợp lệ ngữ nghĩa. Không tính Cohen’s Kappa, không huấn luyện mô hình dự đoán kết quả học tập và không sử dụng holdout để phát triển hệ thống. Pretest/posttest chỉ được gắn vào bảng phân tích sau gán nhãn và được phân biệt với đặc trưng hành vi.\n\n'
    text+='Các kiểm tra kỹ thuật đã đối chiếu ID, số lượng, thứ tự, văn bản nguồn, phân tập, trạng thái, số cặp và bất biến thành phần qua xáo trộn. Chúng không đo độ chính xác ngữ nghĩa. Dữ liệu hội thoại, nhãn, ma trận cấp phiên, đồ thị và bảng đặc trưng được giữ trong annotation_work/hybrid_bge100/. Code và báo cáo tổng hợp nằm trong repository. Model, cấu hình, seed, phiên bản và SHA256 được ghi trong provenance và các manifest.\n\n'
    text+='Xem [thống kê annotation chi tiết](StudentBench_Hybrid100_annotation_report.md), [thống kê R1–R3 chi tiết](StudentBench_Hybrid100_R1_R2_R3_report.md) và [lệnh chạy lại](../experiments/hybrid_hydrogen50/README.md). Nguồn gồm [Wang et al.](https://doi.org/10.1007/s10639-024-13195-9), [StudentBench](https://huggingface.co/datasets/handshake-ai-research/studentbench) và [BGE-base](https://huggingface.co/BAAI/bge-base-en-v1.5).\n'
    reports.mkdir(exist_ok=True,parents=True);figures=reports/'figures';figures.mkdir(exist_ok=True)
    shutil.copy2(source/'label_distribution.png',figures/'hybrid100_label_distribution.png');shutil.copy2(r/'representation_distributions.png',figures/'hybrid100_representations.png');target.write_text(text,encoding='utf8');print(target)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--reports',type=Path,default=Path('reports'));a=p.parse_args();publish(a.source,a.reports)
