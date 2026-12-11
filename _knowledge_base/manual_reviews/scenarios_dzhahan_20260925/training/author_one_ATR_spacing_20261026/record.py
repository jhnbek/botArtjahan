"""Record explicit author confirmation; evaluate, never blacklist prices in code."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
PREFS=T/'author_mar2_noise_20261023/source_preferences_v32.json'
SOURCE_ID='A20261026_CONFIRM_ONE_D1_ATR_REMOVE59081'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rel(p): return p.relative_to(ROOT).as_posix()

def main():
    assert not (OUT/'author_confirmation.json').exists()
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        original=ROOT/name if name.endswith('.md') else T/name
        target=OUT/'source_checkpoint'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(original.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        guards=read(BASE/name)
        assert all(sha(ROOT/p)==h for p,h in guards.items()),name
        if name=='active_inputs_before.json':
            guards.update({rel(p):sha(p) for p in BASE.rglob('*') if p.is_file() and '__pycache__' not in p.parts})
        write(OUT/name,guards)
    answer='да, всё верно, если два уровня находится ближе чем 1 АТР, то убираем более слабый, надо убрать 59 081'
    rule=dict(id=SOURCE_ID,date='2026-10-26',recorded_utc=datetime.now(timezone.utc).isoformat(),
        verbatim=answer,source='direct_user_message_in_current_conversation',
        clarification_context='Assistant explained existing daily ATR filter and 59081/58042; user explicitly confirmed both general rule and removal.',
        status='explicit_author_confirmation',
        rule=dict(scope='daily_working_level_selection',distance_measure='absolute_price_gap_divided_by_existing_author_daily_ATR',
            threshold_ATR=1.0,comparison='strictly_less_than',action='exclude_strictly_weaker_neighbor',
            strength_formula_changed=False,ATR_calculation_changed=False,
            exactly_one_ATR_not_removed_by_this_rule=True,equal_strength_not_weaker=True,
            currently_verified_instrument='BTCUSDT',currently_verified_interval='1d'),
        selection_decision=dict(symbol='BTCUSDT',interval='1d',user_rounded_price=59081,
            exact_native_price=59081.4,working_selection=False,stronger_neighbor=58042.6,
            raw_foundation_existence_rejected=False,origin_BSU_relabelled=False),
        supersedes=dict(pending_question='scope_of_prior_minimum_ATR_revocation',
            old59081_keep_visible_for_current_working_set=True,
            previous_one_ATR_unconfirmed_authority=True,
            historical_foundation_and_confirmations=False,
            canceled_3_5_percent_rule_revived=False),
        existing_candidate=rel(BASE/'candidate'),existing_snapshot=rel(BASE/'result/snapshot.json'),
        existing_snapshot_sha256=sha(BASE/'result/snapshot.json'))
    write(OUT/'author_confirmation.json',rule)
    prefs=read(PREFS)
    prefs['parent_binding']=dict(path=rel(PREFS),sha256=sha(PREFS))
    prefs['version_note']='v33: author confirms under1 daily ATR stronger-neighbor rule and explicitly excludes59081.4 from current BTC working set; foundation roles preserved.'
    prefs['sources'][SOURCE_ID]=dict(path=rel(OUT/'author_confirmation.json'),sha256=sha(OUT/'author_confirmation.json'),
        json_pointer='/verbatim',quote=answer)
    prefs.setdefault('author_asset_spacing_rules',[]).append(dict(source_id=SOURCE_ID,**rule['rule']))
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=59081.4,
        selection_label=0,source_id=SOURCE_ID,foundation_existence_label=None,origin_BSU_relabelled=False,
        reason='explicit_author_exclusion_as_weaker_neighbor_within_one_daily_ATR',
        evaluation_only=True,no_runtime_price_blacklist=True))
    prefs.setdefault('supersession_notes',[]).append(dict(source_id=SOURCE_ID,
        note='Current working selection59081.4=false supersedes older keep_visible/keep_as_weaker_confirmed_level; original limit existence, Jun5/Jun24 roles and relative preference58042 remain. 3.5% and its fixed ATR conversions remain revoked.'))
    prefs['v33_extension']=dict(source_id=SOURCE_ID,author_rule_confirmed=True,
        new_selection_only_overrides=1,new_origin_labels=0,new_runtime_filters=0,
        no_unresolved_question_about_one_ATR=True)
    write(OUT/'source_preferences_v33.json',prefs)
    write(OUT/'questions.json',dict(pending_count=0,pending=[],clarification_needed=False,
        resolved=[dict(id='scope_of_prior_minimum_ATR_revocation',status='answered',
            source=rel(OUT/'author_confirmation.json'),answer=answer,
            resolution='Keep one daily ATR rule and exclude59081.4; older pending question is historical.',
            historical_question_file_has_lossy_question_marks=True,
            authority='Direct current user reply, not a reconstruction from the lossy old question file.')]))
    print('Author confirmation and v33 saved; no detector or runtime change.')

if __name__=='__main__': main()
