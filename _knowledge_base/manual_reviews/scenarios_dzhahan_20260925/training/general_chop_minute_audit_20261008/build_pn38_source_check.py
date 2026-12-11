"""Separate normative-PN provenance from an author's older visual PN caption."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_author_atr import closed_author_atr

sources={}
def record(path):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    rel=path.relative_to(ROOT).as_posix();sources[rel]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path
def document(path,first,last,authority):
    p=record(path)
    return dict(path=p.relative_to(ROOT).as_posix(),sha256=sources[p.relative_to(ROOT).as_posix()],
        lines=[first,last],authority=authority,quote='\n'.join(p.read_text(encoding='utf8').splitlines()[first-1:last]))

c=next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id']==38)
d=load_case_history(COLLECTION,c,'daily');rows=[]
for b in [b for b in d if b['close_time_ms']<=c['signal_d1_open_time_ms']+86400000][-20:]:
    atr=closed_author_atr(d,b['open_time_ms'],interval_ms=86400000)
    body=abs(b['close']-b['open']);span=b['high']-b['low']
    rows.append(dict(bar={k:b[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')},
        date_UTC=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat(),
        body=body,range=span,prior_closed_author_ATR=atr,
        body_ATR=body/atr['value'],range_ATR=span/atr['value'],body_ge_1_6_ATR=body>=1.6*atr['value']))
assert not any(r['body_ge_1_6_ATR'] for r in rows)
record(COLLECTION/c['source_daily_cache']);record(COLLECTION/'images/1D_38.jpg')
record(ROOT/'knowledge_bot/scenario_author_atr.py');record(ROOT/'knowledge_bot/scenario_close_at_extreme.py')
record(ROOT/'knowledge_bot/detector_prototype.py');record(Path(__file__))
old=record(ROOT/'_knowledge_base/manual_reviews/bar_rules_20260925/review.json')
old_obj=json.loads(old.read_text(encoding='utf8'))
assert '2.5' in old_obj['rules']['paranormal']
docs=[
 document('_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/README.md',1,11,
    'Saved documentation explicitly records a later user correction replacing2.5 with1.6 and applying to approach context; this is not an independently available verbatim chat message.'),
 document('_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/active_methodology.json',1,15,
    'Structured saved methodology, not direct author wording. current_user_review points to the old2.5 review, so that link alone does not substantiate1.6.'),
 document('_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json',14,24,
    'Saved review narrative preserves1.6 and explicitly distinguishes a manual PN label from numeric body classification; the statement is an assistant summary, not a new exact reply.')]
out=dict(schema='PN38_saved_numeric_rule_vs_original_visual_annotation_v1',scenario_id=38,
    created_at_utc=datetime.now(timezone.utc).isoformat(),
    original_author_caption='на разворот (ложный пробой): 1) подход к уровню пн баром; 2) ложный пробой',
    scope='Bounded source check before activating any changed D1 majority. Original reports and runtime are untouched.',
    numeric_rule_provenance=docs,
    old_review_correction=dict(path=old.relative_to(ROOT).as_posix(),json_pointer='/rules/paranormal',
        saved_value=old_obj['rules']['paranormal'],supports_1_6_threshold=False,
        caution='Do not present this old review as a verbatim1.6 confirmation.'),
    current_numeric_result=dict(signal_bar=rows[-1],preceding_twenty_closed_D1=rows,
        qualifying_PN_bars_in_this_window=[],
        window_is_investigator_identity_check_not_a_new_20_bar_rule=True,
        July2_nearest_large_green_body_ATR=next(r['body_ATR'] for r in rows if r['date_UTC']=='2025-07-02'),
        numerator_is_real_body_not_range=True,no_rounding_to_1_6=True,entry_day_excluded=True),
    interpretation=dict(
        current_implemented_numeric_definition_yields_PN_false=True,
        old_caption_not_a_current_numeric_PN_detection=True,
        explicit_author_retraction_of_PN38_found=False,
        original_1_6_chat_verbatim_found_in_two_requested_reviews=False,
        preserved_user_revision_documentation_is_not_arbitrary_code_constant=True,
        do_not_claim_author_confirmed_PN38_removal=True,
        unresolved='Whether this older manually named PN approach must be treated as superseded by the later numeric definition, or was an intended distinct bar/qualitative context. Numeric false is established; no fresh author disambiguation for this caption is saved.',
        consequence='Adding only the separately proven rounding LONG gives partial2:1, but restoring this manual PN SHORT would give2:2. Do not choose the interpretation merely to remove an unwanted SHORT.'),
    optional_targeted_question_for_parent='В №38 (ETH, 9 июля 2025) подписан подход ПН-баром. По последнему скрипту тело153,58, ATR99,994:1,536ATR — меньше сохранённой границы1,6. Этот ПН-пункт больше не учитываем или здесь имеется в виду другой критерий/бар?',
    question_asked_by_this_agent=False,runtime_changed=False,labels_changed=False,
    source_sha256=sources,automatic_order_execution_allowed=False)
for path,digest in sources.items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
p=OUT/'pn38_source_check.json'
with p.open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps(dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())))
