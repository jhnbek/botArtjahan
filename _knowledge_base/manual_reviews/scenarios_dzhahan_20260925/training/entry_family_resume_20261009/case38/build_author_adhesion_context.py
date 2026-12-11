"""Read-only source scope of the author's rejection of the03:00 H1 SHORT."""
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
E=OUT.parent
T=E.parent
C=T.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_author_piercing import classify_level_piercing


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ref(path,**extra):return dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),**extra)


def main():
    author_path=E/'author_38_adhesion_resolution.json'
    author=json.loads(author_path.read_text(encoding='utf8'))
    author_hash=sha(author_path)
    case=next(json.loads(line) for line in (T/'market_v2/cases.jsonl').read_text(encoding='utf8').splitlines()
              if json.loads(line)['scenario_id']==38)
    h=load_case_history(C,case,'hourly');d=load_case_history(C,case,'daily')
    permission=case['signal_d1_open_time_ms']+86400000;cutoff=permission+3*3600000
    bars=[row for row in h if permission<=row['open_time_ms'] and row['close_time_ms']<=cutoff]
    assert len(bars)==3 and [row['open_time_ms'] for row in bars]==list(range(permission,cutoff,3600000))
    D1=next(row for row in d if row['open_time_ms']==case['signal_d1_open_time_ms'])
    level=case['level']
    observations=[]
    for bar in bars:
        observations.append({**bar,'range':bar['high']-bar['low'],
            'body':abs(bar['close']-bar['open']),
            'signed_close_distance_percent':(bar['close']/level-1)*100,
            'range_touches_level':bar['low']<=level<=bar['high']})
    primary=[]
    for name,read_lines,relevant,meaning in (
        ('knowledge/catalog/lectures/677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/source_unit-0001.md',
         [425,505],[441,449,465,473,481],
         'Adhesion is narrow trading near the level without a pronounced retreat; it supports breakout. No universal percentage, minimum count or exact-touch condition is established here.'),
        ('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md',
         [405,477],[421,429,435,443,457,469,477],
         'Lack of LP reaction and remaining near the level support breakout in the full context. A local SHORT indication is not automatically tradable. This contextual lesson does not itself resolve every D1tie or ban all later SHORTs.'),
    ):
        path=ROOT/name;lines=path.read_text(encoding='utf8').splitlines()
        primary.append(ref(path,context_read_lines=read_lines,relevant_lines=relevant,
            excerpts={str(n):lines[n-1] for n in relevant},interpretation=meaning))
    result=dict(schema='case38_author_H1_adhesion_no_reaction_scope_v1',scenario_id=38,
        source_author=ref(author_path,source_kind='saved_exact_current_user_answer_and_followups',
            question=author['question'],answer_exact=author['author_answer_exact'],
            followup_exact=author['author_followup_exact'],
            revoked_message_exact=author['revoked_message_exact'],revocation_exact=author['revocation_exact'],
            revoked_message_not_applied=True),
        original_H1_image=ref(C/'images/1H_38.jpg',freshly_visually_read=True,
            caption=['ОТСУТСТВИЕ РЕАКЦИИ НА ЛП','ПРИЛИПАНИЕ К УРОВНЮ','ПРОТОРГОВКА ВОЗЛЕ УРОВНЯ',
                     'ЗАКРЕПЛЕНИЕ БАРА НАД УРОВНЕМ (ОТТУДА ЗАХОДИМ В ЛОНГ)'],
            caveat='The later whole-bar-confirmation arrow is context, not future evidence for the03:00 decision.'),
        primary_KB_contexts=primary,
        exact_market=dict(symbol=case['market_symbol'],category=case['market_category'],level=level,
            original_D1_permission_ms=permission,reviewed_H1_known_at_ms=cutoff,
            signal_D1= D1,closed_H1_00_to_03=observations,
            source_hourly=ref(C/case['source_hourly_cache']),source_daily=ref(C/case['source_daily_cache'])),
        observed_geometry=dict(
            first_two_H1_do_not_touch_level=all(not row['range_touches_level'] for row in observations[:2]),
            lowest_price_before03=min(row['low'] for row in bars),
            decline_from_D1_close_to_low=D1['close']-min(row['low'] for row in bars),
            geometry_has_a_local_H1_false_breakout=True,
            last_closed_H1_high_piercing=classify_level_piercing(level,bars[-1]['high'],'long'),
            last_closed_H1_returns_below_level=bars[-1]['close']<level,
            last_closed_H1_close_distance_percent=abs(bars[-1]['close']/level-1)*100,
            numeric_observations_are_not_new_adhesion_thresholds=True),
        confirmed_author_meaning=dict(
            H1_prerequisite_name='Прилипание к уровню после D1 без реакции на дневной ложный пробой',
            direction='long',known_for_this_review_at_ms=cutoff,
            author_context_confirmed=True,earliest_general_adhesion_detection_time_established=False,
            original_D1_counts_preserved={'long':2,'short':2},
            H1_context_added_retroactively_to_D1=False,
            reject='SHORT from the02:00–03:00 H1 false-breakout confirmation',
            LP_geometry_not_deleted=True,immediate_LONG_entry_not_authorized=True,
            no_reaction_does_not_mean_zero_downward_price_movement=True,
            exact_level_touch_is_not_required_by_this_confirmed_example=True),
        runtime_scope_assessment=dict(
            existing_module='knowledge_bot/scenario_reviewed_h1_lp_veto.py',
            existing_schema='reviewed_H1_false_breakout_direction_veto_v1',
            proposed_scope='exact_reviewed_closed_H1_confirmation_only',
            scope_sufficient_for_confirmed_rejected_entry=True,
            reviewed_event_repeated_quotes='Veto the same closed02–03 H1 event while it is the assessed confirmation; this is not a tick-only03:00 exemption.',
            add_named_H1_context_as_source_metadata=True,
            create_generic_adhesion_detector=False,change_runtime_code_required=False,
            all_day_resolved_D1_LONG_or_all_future_SHORT_ban_established=False,
            later_independent_LONG_trigger_preserved=True,
            unresolved='The answer does not numerically define adhesion onset, duration/invalidation, or the treatment of every future independent SHORT event. Do not infer those for this bounded change.'),
        protected_rules=['Original30h deadline','Selected D1 direction and explicit later context',
                         'PriorATR195/zone/retest obligations','External consume_once','No future OHLC'],
        read_only=True,runtime_model_labels_state_modified=False,new_public_API_calls=0)
    assert sha(author_path)==author_hash
    with (OUT/'author_adhesion_context.json').open('x',encoding='utf8') as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2,allow_nan=False);handle.write('\n')
    print(json.dumps(dict(path=str(OUT/'author_adhesion_context.json'),sha256=sha(OUT/'author_adhesion_context.json'),
                         author_source_sha256=author_hash,all_checks_passed=True),indent=2))


if __name__=='__main__':main()
