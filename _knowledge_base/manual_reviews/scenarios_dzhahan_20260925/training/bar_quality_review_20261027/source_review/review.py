"""Bounded provenance audit of the exact J53 answer; writes only this folder."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT=Path(r'C:/Projects/bot_treiding/botArtjahan')
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT=Path(__file__).resolve().parent
HASHES={}

def bind(path):
    p=Path(path);HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p

def read(path):return json.loads(bind(path).read_text(encoding='utf-8'))

def git(*args):
    r=subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    if r.returncode:raise RuntimeError(r.stderr)
    return r.stdout

def exact_records(value,pointer=''):
    out=[]
    if isinstance(value,dict):
        if value.get('price')==88560.1:
            out.append(dict(pointer=pointer,record=value))
        for k,v in value.items():out.extend(exact_records(v,pointer+'/'+k))
    elif isinstance(value,list):
        for i,v in enumerate(value):out.extend(exact_records(v,pointer+'/'+str(i)))
    return out

registry_path=T/'author_correction_kb_alignment_20261007/levels/correction_registry.json'
registry=read(registry_path)
record=next(x for x in registry if x['id']=='LEVEL-J0053')
copies=[]
for src in record['author_sources']:
    p=bind(ROOT/src['path']);lines=p.read_text(encoding='utf-8').splitlines()
    event=json.loads(lines[src['line']-1])
    copies.append(dict(path=src['path'],line=src['line'],registry_hash_matches=HASHES[src['path']]==src['sha256'],record=event))
canonical=copies[0]['record']

manual_paths=[
 '_knowledge_base/manual_reviews/inflection_20260921T105717032508Z/rejected_inflections.json',
 '_knowledge_base/manual_reviews/channel_review_20260922/review.json',
 '_knowledge_base/manual_reviews/tail_boundary_20260922/comparison.json',
 '_knowledge_base/manual_reviews/user_corrections_20260924/review.json',
 '_knowledge_base/manual_reviews/price_consensus_20260923/review.json',
]
manual=[]
for rel in manual_paths:
    data=read(ROOT/rel);manual.append(dict(path=rel,exact_price_records=exact_records(data)))

consensus=read(ROOT/manual_paths[-1])
def locate_id(value,wanted):
    found=[]
    if isinstance(value,dict):
        if value.get('id')==wanted:found.append(value)
        for v in value.values():found.extend(locate_id(v,wanted))
    elif isinstance(value,list):
        for v in value:found.extend(locate_id(v,wanted))
    return found
c02=locate_id(consensus,'C02')[0]

stage_paths=[
 'unlabelled_origin_review_20261016/april_mirror/review.json',
 'collateral_level_review_20261019/source_review.json',
 'contact_62810_resume_20261026/collateral_review/report.json',
 'author_62810_accumulation_20261026/J53_review/report.json',
 'author_62810_accumulation_20261026/evaluator_review/historical_J53_source.json',
 'foundation_quality_20261027/contrast_review/report.json',
]
stages=[]
for rel in stage_paths:
    d=read(T/rel)
    texts=[]
    def walk(x,pointer=''):
        if isinstance(x,dict):
            for k,v in x.items():walk(v,pointer+'/'+k)
        elif isinstance(x,list):
            for i,v in enumerate(x):walk(v,pointer+'/'+str(i))
        elif isinstance(x,str) and re.search(r'88560[.,]1|J0053|J53',x):
            texts.append(dict(pointer=pointer,text=x))
    walk(d)
    stages.append(dict(path=(T/rel).relative_to(ROOT).as_posix(),matching_interpretations=texts,
        supplies_new_individual_author_answer=False))

# Search saved direct replies/instructions without scanning blobs, marketdata or candidate code.
args=['rg','-l','88560[.,]1|88 560|J0053|J53|2 апреля 2025|2025-04-02',
      '_knowledge_base/manual_reviews','--glob','*reply*.json','--glob','*answers*.json',
      '--glob','author_instruction*.json','--glob','!**/source_checkpoint/**',
      '--glob','!**/candidate*/**','--glob','!**/bar_quality_review_20261027/**']
search=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
assert search.returncode in (0,1),search.stderr
direct_hits=[]
for rel in search.stdout.splitlines():
    p=bind(ROOT/rel);data=json.loads(p.read_text(encoding='utf-8'))
    # Retain whole hit for review; date/price inside another context is not an exact answer.
    direct_hits.append(dict(path=p.relative_to(ROOT).as_posix(),data=data))

# All existing committed versions of these exact author-bearing files, not all Git blobs.
history=[]
history_paths=['_knowledge_base/user_level_feedback.jsonl',*manual_paths]
for rel in history_paths:
    commits=git('log','--all','--format=%H','--',rel).splitlines()
    for commit in commits:
        content=git('show',commit+':'+rel)
        if rel.endswith('.jsonl'):
            found=[dict(line=n,record=json.loads(line)) for n,line in enumerate(content.splitlines(),1)
                   if json.loads(line).get('price')==88560.1]
        else:found=exact_records(json.loads(content))
        history.append(dict(path=rel,commit=commit,content_sha256=hashlib.sha256(content.encode()).hexdigest(),
            exact_price_records=found))

primary=[]
for rel,first,last,meaning in [
 ('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',571,607,
  'Long-tail and later-touch exceptions permit a line; do not promise strong working quality.'),
 ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,381,
  'Generic local/strong context. It does not name BTC Apr2 boundaries or allocate this movement to another bar.'),
]:
    p=bind(ROOT/rel);primary.append(dict(path=rel,line_start=first,line_end=last,
        text='\n'.join(p.read_text(encoding='utf-8').splitlines()[first-1:last]),scope=meaning))

historical_records=[hit['record'] for item in history for hit in item['exact_price_records']]
historical_note_values=[x.get('note','') for x in historical_records if x.get('action')=='hide_robot_level']
contrast=read(T/stage_paths[-1])
j53=next(x for x in contrast['cases'] if x['price']==88560.1)
checks={
 'exact_J53_identity':canonical['price']==88560.1 and canonical['bsu']['index']==162 and canonical['bsu']['time'].startswith('2025-04-02'),
 'all_eight_primary_copies_checked':len(copies)==8,
 'all_eight_registry_hashes_match':all(x['registry_hash_matches'] for x in copies),
 'all_eight_events_identical':all(x['record']==canonical for x in copies),
 'original_note_empty':canonical['note']=='',
 'original_reason_is_only_channel_or_noise':canonical['reason_labels']==['Внутри канала или рыночного шума'],
 'registry_no_individual_supersession':record['supersedes']==[] and record['superseded_by']==[],
 'committed_exact_rejection_notes_also_empty':bool(historical_note_values) and all(x=='' for x in historical_note_values),
 'C02_author_annotation_not_enclosing_J53_quote':c02['status']=='user_annotated' and c02['upper']==85211 and 88560.1>c02['upper'],
 'real_chart_identity_bound':j53['technical_origin']['date']=='2025-04-02' and j53['technical_origin']['high']==88560.1,
 'source_no_global_late_reaction_requirement':contrast['proposed_bounded_consumer_hypothesis']['source_confirms_mandatory_late_strong_reaction'] is False,
 'source_no_general_foreign_boundary_cap':contrast['proposed_bounded_consumer_hypothesis']['source_confirms_general_cap'] is False,
}
bind(Path(__file__))
question=('По максимуму 2 апреля 2025 — 88 560,1 — сохранён ваш отказ «внутри канала или рыночного шума». '
          'Какие именно границы или соседние бары здесь показывают, что длинный верхний хвост и последующее падение '
          'не делают этот максимум самостоятельным рабочим уровнем? На графике отдельно выделены 1–2 апреля.')
report=dict(schema='J53_missing_individual_criterion_source_audit_v1',all_checks_passed=all(checks.values()),checks=checks,
 conclusion='No more specific individual author explanation was found in the inspected sources. Exact working rejection is already known; named channel boundaries and discriminating neighbouring bars are not.',
 exact_record=record,primary_journal_copies=copies,manual_reviews=manual,
 committed_history=dict(scope='All committed versions of six listed author-bearing paths, not every repository blob.',
    repository_commit_count=int(git('rev-list','--all','--count').strip()),versions=history),
 direct_answer_search=dict(command=args,hit_files=direct_hits,
    interpretation='Keyword matches are context candidates, not automatically exact J53 answers.'),
 later_stage_interpretations=stages,primary_KB=primary,
 nearby_author_channel=dict(source=manual_paths[-1],record=c02,
    individual_J53_association_confirmed=False,
    caveat='C02 is an independent author annotation. High88560.1 protrudes above85211; it cannot be silently supplied as the specific reason for J53.'),
 chart_context=dict(technical_origin=j53['technical_origin'],
    surrounding_OHLC=j53['decompositions'][0]['bars'],
    foreign_LP2_parent='85007.7 Low2Mar2025; native causal PN context, not independently approved author working boundary.',
    long_tail_distance_ATR=1.3052616108171695,measured_native_reaction_ATR=4.509553203997653,
    neither_measurement_proves_working_strength=True),
 missing_criterion=dict(rejection_already_answered=True,
    missing='Which exact visible boundaries/bars make the Apr2 long-tail return a weak local/noise event despite the allowed long-tail existence exception?',
    do_not_ask_again='Whether to retain88560.1 as a working level; that rejection is already preserved.',
    proposed_question=question,question_sent_by_this_agent=False,
    current_question_status='sent_by_parent_answer_pending',
    question_status_source='Parent task update2026-10-28; question sent with real OHLC chart. No answer supplied.',
    not_a_numeric_threshold_request=True,not_a_universal_LP_rule_request=True),
 historical_mode_scope=dict(original_review_mode=canonical['review_mode'],
    direct_record_scope='hide_robot_level for this exact BTC D1 Apr2 origin during an inflection review',
    current_J53_v34_guard_unchanged=True,
    generic_all_types_or_eternal_price_rejection_inferred=False,
    note='The old review mode alone does not establish a universal all-types rejection. J53 has an existing separately registered v34 working guard, which this audit neither widens nor revises. J46 scope ambiguity is not transferred to J53 and J46 was not audited here.'),
 limitations=['Bounded exact-source/history search; not an exhaustive review of every image, blob, chat export or arbitrary paraphrase.',
    'Later assistant mechanism reports and generic KB explanations do not supply missing words from the author.',
    'No new label, bar role, score formula or engine edit follows from this audit.'],
 source_hashes=HASHES)
assert report['all_checks_passed'],checks
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(checks=len(checks),all_checks_passed=True,source_bindings=len(HASHES),
    direct_answer_hits=len(direct_hits),git_versions=len(history),
    report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()),ensure_ascii=False))
