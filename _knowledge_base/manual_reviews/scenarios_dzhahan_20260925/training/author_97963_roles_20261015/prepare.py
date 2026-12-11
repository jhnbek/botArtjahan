"""Freeze two author clarifications and create explicit, separate role targets."""
from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREVIOUS=T/'remaining_BTC_origins_20261015'
BASE=T/'inflection_context_resume_20261015'


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    cp=OUT/'source_checkpoint';cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,cp/p.name)
    runtime=[*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in runtime})
    source=PREVIOUS/'Jan14_mirror_context_review.json'
    review=read(source)
    contexts=review['primary_KB']
    for context in contexts:
        p=ROOT/context['path']
        assert sha(p)==context['sha256']
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(raw_path)['bars']
    def binding(date,edge):
        matches=[(i,r) for i,r in enumerate(raw) if r['open_time'][:10]==date]
        assert len(matches)==1
        i,r=matches[0]
        return dict(source_path=raw_path.relative_to(ROOT).as_posix(),source_sha256=sha(raw_path),
                    json_pointer=f'/bars/{i}',global_index=i,open_time_ms=r['open_time_ms'],
                    actual_close_time_ms=r['open_time_ms']+86400000,date_UTC=date,wick=edge,
                    wick_price=r['high' if edge=='H' else 'low'],
                    OHLC={k:r[k] for k in ['open','high','low','close']})
    origin,contact=binding('2026-01-14','H'),binding('2025-11-13','L')
    assert origin['wick_price']==97963.2 and contact['wick_price']==97931.
    question=read(PREVIOUS/'pending_author_questions.json')['questions'][0]
    source_id='A20261015_BTC97963_MIRROR_CONFIRMATION_AND_INFLECTION'
    write('author_instruction.json',dict(
        schema='source_bound_author_level_role_resolution_v1',recorded_utc=datetime.now(timezone.utc).isoformat(),
        source_kind='direct_author_answer_in_current_conversation',
        question_tool_call='call_7d2b2df35807402182c0b4ca5cb084a7',question=question['question'],
        exact_user_answer='да, считаем как подтверждение. Также этот уровень являтся не только зеркальным, но еще и уровнем излома тренда',
        subject=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d',level_price=97963.2),
        origin=origin,confirmation=contact,
        confirmed_meaning=['Nov13 is accepted as confirmation of this reviewed level.',
                           'The reviewed Jan14 level has BOTH mirror and trend-inflection roles.'],
        not_inferred=['Nov13 is not newly assigned as the origin.',
                      'No universal new piercing or mirror-overlap threshold.',
                      'No blanket permission to strengthen every level by LP.',
                      'No same-date knowledge of a later confirmed reversal.',
                      'No approval of the rejected shadow parent-removal algorithm.'],
        existing_geometric_piercing_percent=(97963.2-97931.)/97963.2*100,
        general_piercing_percent_unchanged=0.03,
        application_scope='Retrospective exact author supervision; numerical geometry stays separately recorded.',
        primary_KB_contexts=contexts,
        previous_source_binding=dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source))))
    write('author_neighbor_reaffirmation.json',dict(
        recorded_utc=datetime.now(timezone.utc).isoformat(),source_kind='direct_author_instruction',
        exact_user_text='насчёт того что робот вернул линию 76200.  же тебе говорил, что уровни не должны быть слишком близко друг к другу (выбираем сильнейших в таких случаях)',
        meaning='Select the stronger level when nearby working levels compete; retaining both74900 and76200.9 violates the existing author choice.',
        existing_exact_pair='P749_76200',new_global_numeric_distance=None,
        author_reaffirmed_selection_rule=True,manual_price_blacklist_requested=False))
    targets=dict(schema='author_level_role_supervision_v1',source_id=source_id,
        source_binding=dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'author_instruction.json')),
        market=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d'),
        origin=origin,level_price=97963.2,
        retrospective=True,annotation_time_is_not_market_known_time=True,
        required_origin_types=['mirror_level','inflection'],all_required_types_must_match=True,
        require_own_origin_inflection_not_later_reinforcement=True,
        confirmations=[dict(identity=contact,confirms_level=True,scope='this_reviewed_level',
                            role='author_confirmed_historical_mirror_contact',
                            geometric_piercing_erased=False)],
        selection_fact_id='POS-0d56e8a206aaeecfdf4b',new_selection_fact_added=False,
        assessment_only=True,automatic_detector_price_exception=False)
    write('role_supervision.json',targets)
    prefs=read(BASE/'source_preferences_v11.json');old=deepcopy(prefs)
    prefs['sources'][source_id]={'path':(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
                                'sha256':sha(OUT/'author_instruction.json')}
    prefs['sources']['A20261015_NEIGHBOR_STRONGEST_REAFFIRMED']={
        'path':(OUT/'author_neighbor_reaffirmation.json').relative_to(ROOT).as_posix(),
        'sha256':sha(OUT/'author_neighbor_reaffirmation.json')}
    pair=next(p for p in prefs['preferences'] if p['id']=='P749_76200')
    pair['author_source_ids'].append('A20261015_NEIGHBOR_STRONGEST_REAFFIRMED')
    prefs.setdefault('author_level_role_reviews',[]).append({
        'path':(OUT/'role_supervision.json').relative_to(ROOT).as_posix(),
        'sha256':sha(OUT/'role_supervision.json'), 'evaluator':'evaluate_roles.py',
        'selection_fact_id':targets['selection_fact_id'],'new_pair_created':False})
    prefs['version_note']='v12: Nov13 confirmation and BOTH Jan14 roles resolved; strongest-neighbor rule reaffirmed. No new pair, no global numeric threshold.'
    prefs['parent_binding']={'path':(BASE/'source_preferences_v11.json').relative_to(ROOT).as_posix(),
                             'sha256':sha(BASE/'source_preferences_v11.json')}
    assert prefs['summary']==old['summary'] and len(prefs['preferences'])==len(old['preferences'])
    write('source_preferences_v12.json',prefs)
    write('question_resolution.json',dict(status='resolved_by_author',question_id=question['id'],
        resolved_source='author_instruction.json',remaining_questions=[],
        supersedes_pending_status_in=question['source_review'],general_threshold_changed=False))
    print('Author answers, exact bindings and independent role targets saved.',flush=True)


if __name__=='__main__':main()
