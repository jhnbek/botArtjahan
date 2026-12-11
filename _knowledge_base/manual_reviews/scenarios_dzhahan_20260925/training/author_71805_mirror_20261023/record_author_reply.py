"""Record group formation separately from later confirmations and trade outcomes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'reaction_credit_scope_20261023'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        data=read(BASE/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        if name=='active_inputs_before.json':
            for p in [*(BASE/'candidate').rglob('*.py'),*(BASE/'result').glob('*.json')]:data[rel(p)]=sha(p)
        write(OUT/name,data)
    quote=('насчёт уровня 71 805. Здесь нету четкого критерия какой бар сформировал уровень . '
        'БАры 4 феварял и 10 марта образовали зеркальный уровень - этого достаточно. Далее '
        '23 марта усилил уровень. А наличие ложного пробоя 25 марта - еще раз усилил уровень, '
        'т.к. это удачная точка входа и там отработался уровень, т.е. это показатель того что уровень там есть')
    write(OUT/'author_reply.json',dict(schema='author_level_group_reply_v1',
        id='A20261023_BTC71805_MIRROR_PAIR_AND_SUCCESSFUL_LP',
        recorded_utc=datetime.now(timezone.utc).isoformat(),source='current user message',quote=quote,
        answers_question='BTC_L19_71805_FEB4_MAR10_MAR23_BINDING',
        interpretation=dict(level_region=71805.,single_formative_bar_required=False,
            formation='2026-02-04 and 2026-03-10 together form the mirror level; enough for existence',
            reinforcement=['2026-03-23 ordinary confirmation','2026-03-25 successful false breakout validates the established level'],
            earlier_association_with_84288_resolved_to_L19=True,
            LP_success_is_author_observation_not_quantified_backtest=True,
            automatic_positive_score_for_every_LP_authorized=False)))
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path)
    def identity(day,kind):
        for i,b in enumerate(market['bars']):
            stamp=b['open_time_ms']
            if datetime.fromtimestamp(stamp/1000,timezone.utc).strftime('%Y-%m-%d')==day:
                return dict(source_path=rel(market_path),source_sha256=sha(market_path),
                    json_pointer='/bars/'+str(i),global_index=i,date_UTC=day,
                    open_time_ms=stamp,actual_close_time_ms=stamp+86400000,kind=kind,
                    wick_price=b['low' if kind=='L' else 'high'],
                    OHLC={k:b[k] for k in ('open','high','low','close')})
        raise AssertionError(day)
    formation=[identity('2026-02-04','L'),identity('2026-03-10','H')]
    confirms=[dict(identity=identity('2026-03-23','H'),role='ordinary_level_reinforcement',
        reinforces_existing_level=True),dict(identity=identity('2026-03-25','H'),
        role='successful_false_breakout_validation',reinforces_existing_level=True,
        successful_entry_author_confirmed=True,trade_PnL_measured=False,
        eventual_success_known_at_ms=None,not_used_to_form_or_backdate_mirror_pair=True)]
    write(OUT/'group_supervision.json',dict(schema='author_level_group_supervision_v1',
        id='BTC_L19_71805_MIRROR_GROUP',source_binding=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json')),
        market=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d'),
        author_region_approx=71805.,prior_manual_coordinate=71816.07473885626,
        computational_reference_price=71805.2,reference_price_is_not_single_author_origin=True,
        required_type='mirror_level',formation_members=formation,single_origin_required=False,
        designated_author_origin=None,formation_sufficient_for_existence=True,
        earliest_closed_pair_clock_ms=max(x['actual_close_time_ms'] for x in formation),
        clock_is_information_lower_bound_not_complete_detector_availability=True,
        confirmations=confirms,retrospective=True,annotation_time_is_not_market_known_time=True,
        author_working_area_already_accepted=True,automatic_detector_price_exception=False))
    paths=[OUT/'author_reply.json',OUT/'group_supervision.json',market_path,
        BASE/'source_review.json',BASE/'questions.json']
    checks=dict(two_mirror_members=len(formation)==2 and {x['kind'] for x in formation}=={'L','H'},
        no_unique_origin_assigned=True,later_confirmations_after_pair=all(x['identity']['actual_close_time_ms']>formation[-1]['actual_close_time_ms'] for x in confirms),
        previous_191_runtime_files_unchanged=len(read(OUT/'runtime_before.json'))==191,
        previous_results_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'active_inputs_before.json').items()))
    assert all(checks.values())
    write(OUT/'registration.json',dict(checks=checks,all_checks_passed=True,source_hashes={rel(p):sha(p) for p in paths}))
    write(OUT/'questions.json',dict(pending_count=0,resolved_ids=['BTC_L19_71805_FEB4_MAR10_MAR23_BINDING'],
        resolution=rel(OUT/'author_reply.json'),new_questions=[]))
    print(dict(reply_saved=True,formation_indices=[x['global_index'] for x in formation],
        confirmation_indices=[x['identity']['global_index'] for x in confirms],unique_origin=None))

if __name__=='__main__':main()
