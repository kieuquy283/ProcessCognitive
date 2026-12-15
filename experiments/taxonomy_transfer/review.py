"""Review locked decisions. theme_map.json maps previously judged reasons, never student text."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
import pandas as pd
from annotate import CODES, STATUS, digest

themes = {
'lex':('Nghĩa từ','CQ','Xin định nghĩa một từ, chưa hỏi ý tưởng giải','T2'),
'flow':('Điều phối bài','AP','Xin bài khác hay chuyển phần, vượt quá ghi nhận','T2'),
'help':('Trợ giúp chung','CQ','Xin hỗ trợ nhưng chưa rõ cần ý tưởng nào','T1'),
'direct':('Xin kết quả hoặc dữ kiện','CQ','Nhờ tính hộ hay nêu đáp án, không xin ý tưởng','T2'),
'tech':('Giao diện và công cụ','FB','Báo không chọn được phương án, đối tượng là hệ thống','T2'),
'relay':('Chuyển đề','C','Gửi lại đề theo yêu cầu, chưa đóng góp lời giải','T2'),
'delivery':('Điều chỉnh AI','FB','Đề nghị AI chờ trước khi tiết lộ, không nhất thiết đánh giá câu trước','T2'),
'meaning':('Làm rõ đề','PQ','Hỏi đề yêu cầu gì, chưa hỏi cách giải','T1'),
'motivation':('Động viên','CQ','Xin khích lệ tập trung, không tìm phương án giải','Chờ'),
'C/EVQ':('Đáp án thăm dò','C/EVQ','Đưa con số dưới dạng nghi vấn, chưa rõ có xin kiểm tra','T1'),
'C/P':('Biểu thức','C/P','Một phép chia có thể là đáp án hoặc bước tính','T1'),
'EVQ/PQ':('Kiểm tra thủ tục','EVQ/PQ','Hỏi có nên thế số, có thể xin cách làm hoặc kiểm chứng','T1'),
'A/AP':('Đồng ý hay tiếp nhận','A/AP','Lời đáp thuận ngắn không nêu đối tượng tán thành','T1'),
'AP/RF':('Tiếp nhận hay tự đánh giá','AP/RF','Báo đã hiểu có thể chỉ để tiếp tục','T1'),
'PQ/REQ':('Bước hay lý do','PQ/REQ','Hỏi cách ra kết quả có thể đòi biện minh','T1'),
'CQ/PQ':('Ý tưởng hay kỹ thuật','CQ/PQ','Hỏi lối giải ngắn hơn không chỉ rõ loại tư vấn','T1'),
'C/RE':('Ý kiến hay lập luận','C/RE','Diễn giải nghĩa có thể đồng thời là căn cứ','T1')}

def review(o):
    x=pd.read_csv(o/'annotations.csv',keep_default_na=False)
    src=pd.read_csv(o/'input.csv',keep_default_na=False)
    manifest=pd.read_csv(o/'sampling_manifest.csv',keep_default_na=False)
    selected=manifest[manifest.order>0].sort_values('order')
    assert selected.exclusion.eq('').all() and selected.split.eq('development').all()
    assert selected.section.value_counts().to_dict()==dict(gre_quant=50,gre_verbal=50)
    assert selected.session_id.tolist()==x.session_id.drop_duplicates().tolist()
    assert x.utterance_id.is_unique and x.utterance_id.equals(src.turn_key)
    assert x.student_text.equals(src.current_utterance) and x.trajectory_position.equals(src.trajectory_position)
    assert x.groupby('session_id').trajectory_position.apply(lambda a:a.is_monotonic_increasing).all()
    assert x[['reason','evidence']].ne('').all().all()
    for row in x.itertuples():
        candidates=row.alternative_labels.split('|') if row.alternative_labels else []
        extra=row.secondary_labels.split('|') if row.secondary_labels else []
        assert len(candidates)>=2 if row.fit_status=='AMBIGUOUS' else not candidates
        assert set(extra+candidates)<=set(CODES) and (not extra or row.primary_label)
        assert row.primary_label not in extra
    data=json.loads((o/'statistics.json').read_text())
    provenance=json.loads((o/'provenance.json').read_text())
    assert provenance['manifest']==digest(o/'sampling_manifest.csv')
    mapping=json.loads((o/'theme_map.json').read_text())
    lines=[]
    for name,status in [('no_fit',STATUS[2]),('ambiguity',STATUS[1])]:
        z=x[x.fit_status==status].copy()
        z['theme_id']=z.reason.map(mapping) if name=='no_fit' else z.alternative_labels.map(
            lambda a:'/'.join(sorted(a.split('|'))))
        assert z.theme_id.isin(themes).all()
        for i,field in enumerate(['theme','nearest','boundary','adaptation']):
            z[field]=z.theme_id.map(lambda k:themes[k][i])
        z.to_csv(o/(name+'_review.csv'),index=False)
        for k,n in z.theme_id.value_counts().items():
            f=z[z.theme_id==k]
            title,near,why,level=themes[k]
            lines.append(f'{title}|{n}|{100*n/len(z):.2f}|{f.session_id.nunique()}|{sum(f.domain=="gre_quant")}/{sum(f.domain=="gre_verbal")}|{near}|{why}|{level}')
    ss=pd.read_csv(o/'session_statistics.csv')
    rng=np.random.default_rng(20261215)
    rates=[]
    metrics=STATUS+['potential']
    for _,frame in ss.groupby('domain'):
        vals=frame[['n']+metrics].to_numpy()
        b=vals[rng.integers(0,50,(5000,50))].sum(1)
        rates.append(b[:,1:]/b[:,0:1])
    data['difference_pp_quant_minus_verbal']=dict(zip(metrics,
        np.percentile(100*(rates[0]-rates[1]),[2.5,97.5],axis=0).T.tolist()))
    for size in (2,3):
        counts=data[str(size)+'gram']
        assert sum(counts.values())==len(x)-(size-1)*len(ss)
        data['confirmed_'+str(size)+'gram']={k:v for k,v in counts.items() if set(k.split())<=set(CODES)}
    for name,dim in [('fine',14),('coarse',6),('with_status',17)]:
        m=pd.read_csv(o/f'transition_matrix_{name}.csv',index_col=0)
        assert m.shape==(dim,dim) and m.values.sum()==data[name]['pairs']
    data['mean_session_strict']=float(ss.EXACT_FIT_rate.mean())
    data['secondary_turns']=int(x.secondary_labels.ne('').sum())
    (o/'statistics.json').write_text(json.dumps(data,indent=2))
    table=pd.read_csv(o/'domain_comparison.csv').pivot(index='metric',columns='domain',values='percent')
    labels=[]
    for name in ['label','category']:
        dist=pd.read_csv(o/f'{name}_distribution.csv')
        for r in dist[dist.level=='all'].itertuples():
            t=table.loc[r.code]
            labels.append(f'{r.code}|{r.count}|{r.percent:.2f}|{r.sessions}|{r.mean_count:.2f}|{r.mean_percent:.2f}|{t.gre_quant:.2f}|{t.gre_verbal:.2f}')
    (o/'tables.md').write_text('\n'.join(labels+['']+lines),encoding='utf8')
    provenance.update(annotator='Codex, single semantic pass with same-source review',
        source_commit='ba1f566a6617fbf76b47cfb4768af09fc8de13ea',bootstrap=5000,
        annotation_context='Current message, generally abbreviated prior tutor tail, selected longer context and task checks. Six prior messages available but not systematically examined.',
        hashes_private={p.name:digest(p) for p in o.iterdir() if p.suffix in ('.csv','.md') and p.name!='report.md'})
    (o/'provenance.json').write_text(json.dumps(provenance,indent=2))
    provenance.update(status='PARTIAL',completed_sessions=len(ss),completed_turns=len(x),remaining=0,
        limitations=['abbreviated prior context','Astra model ID and effort unverified'])
    (o/'provenance.json').write_text(json.dumps(provenance,indent=2))
    print(data['difference_pp_quant_minus_verbal'])
    print('Validated',len(x),'turns')

if __name__=='__main__':
    review(Path(sys.argv[1]))
