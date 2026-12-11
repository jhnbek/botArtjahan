"""Presentation/provenance only; does not rerun or change discovery."""
from pathlib import Path
import csv
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')


def main():
    verification=read(OUT/'verification.json')
    if (OUT/'focus_summary.json').exists():raise FileExistsError('Already finalized')
    assert verification['all_checks_passed'] and verification['tests']['passed']==10
    for name,digest in verification['source_sha256'].items():assert sha(ROOT/name)==digest,name
    for name,digest in verification['code_sha256'].items():assert sha(ROOT/name)==digest,name
    for name,digest in verification['artifacts_sha256'].items():assert sha(OUT/name)==digest,name
    focus=read(OUT/'focus_diagnostics.json');comparison=read(OUT/'comparison.json')
    rows=[]
    for item in focus['items']:
        before=item['baseline_selection'];after=item['current_selection']
        rows.append(dict(price=item['price'],before_decision=[r['decision'] for r in before],
            before_reasons=[r['reasons'] for r in before],current_decision=[r['decision'] for r in after],
            current_reasons=[r['reasons'] for r in after],
            generated_for_working_selection=bool(item['generated_before_working_selection']),
            visible_within_3ATR=bool(item['current_nearby_output']),
            stronger_price=[r.get('stronger_price') for r in after if r.get('stronger_price') is not None],
            origins=[dict(utc=x['utc'],wick_fields=x['wick_fields'],PN=x['PN']['confirmed'],
                prior_author_ATR=x['PN']['scale']['value'],range_ATR=x['range_ATR'],
                continuous_body_ATR=x['continuous_body_ATR']) for x in item['exact_closed_wick_origins']]))
    trace=OUT.parent/'origin107_trace.json'
    source107=dict(path=trace.relative_to(ROOT).as_posix(),sha256=sha(trace),
        scope='Separate root diagnostic of immutable previous author engine; read with unchanged non-PN rules. Not a replay of the new intermediate raw-candidate stages.') if trace.exists() else None
    report=dict(schema='PN_migration_focus_summary_v1',as_of=comparison['as_of'],rows=rows,
        generation_stage_coverage=dict(preselection_candidates='captured exact objects passed to original selection',
            working_selection='full saved audit',nearest_display='full saved snapshot',
            raw_pivots_clusters_and_automatic_exclusions='not captured; empty arrays in the first focus report mean not captured, not evidence of absence'),
        origin107_source=source107,
        explanation='Only PN class changes. Requested author levels are diagnostic queries after calculation, never input targets. Previous reaction/spacing/candidate-generation rules remain hypotheses; this migration alone does not settle author methodology mismatches.',
        baseline_and_current_fields_remain_separate=True,source_sha256={
            (OUT/'focus_diagnostics.json').relative_to(ROOT).as_posix():sha(OUT/'focus_diagnostics.json'),
            (OUT/'comparison.json').relative_to(ROOT).as_posix():sha(OUT/'comparison.json')})
    if source107:report['source_sha256'][source107['path']]=source107['sha256']
    write(OUT/'focus_summary.json',report)
    with (OUT/'focus_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Цена','Решение до','Причина до','Решение после','Причина после','Конкурирующая цена','Есть среди кандидатов','Есть в выводе 3 ATR'])
        for x in rows:writer.writerow([x['price'],','.join(x['before_decision']),json.dumps(x['before_reasons']),
            ','.join(x['current_decision']),json.dumps(x['current_reasons']),x['stronger_price'],
            x['generated_for_working_selection'],x['visible_within_3ATR']])
    verification['diagnostic_scope']='Single frozen BTC D1 snapshot; PN-only fork, not active level selector or claim of corrected author logic.'
    verification['instrumentation']='Accepted run uses native cProfile and a read-only argument-recording selector wrapper. Original selector receives unchanged objects; uninstrumented closed-prefix/future replay exactly matches. An earlier expensive Python-profiler attempt was stopped before producing results, archived under attempts/.'
    verification['all_checks_passed']=True
    verification['source_sha256'].update(report['source_sha256'])
    verification['code_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*.py')}
    verification['artifacts_sha256']={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.suffix!='.py' and p.name!='verification.json' and '__pycache__' not in p.parts}
    write(OUT/'verification.json',verification)
    print(json.dumps(dict(all_checks_passed=True,verification_sha256=sha(OUT/'verification.json'),
        nearby_prices=comparison['current_nearby_prices'],changed_selections=comparison['candidate_selection_changed'])))


if __name__=='__main__':main()
