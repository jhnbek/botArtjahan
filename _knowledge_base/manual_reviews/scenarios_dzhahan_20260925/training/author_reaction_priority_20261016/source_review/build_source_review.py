"""Bound the author's reaction comparison to primary sources and real closed OHLC."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[6]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr

DAY = 86_400_000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def context(path, first, last, meaning, limits):
    lines = path.read_text(encoding='utf-8').splitlines()
    return dict(**bind(path), line_start=first, line_end=last,
                exact_context='\n'.join(lines[first-1:last]),
                applicable_meaning=meaning, limits=limits)


def history_binding(path):
    rel = path.relative_to(ROOT).as_posix()
    rev = subprocess.run(['git', 'log', '-1', '--format=%H', '--', rel], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.strip()
    if not rev:
        return dict(**bind(path), git_commit=None, status='uncommitted_current_research_record')
    blob = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT,
                          capture_output=True, check=True).stdout
    return dict(**bind(path), git_commit=rev,
                historical_blob_sha256=hashlib.sha256(blob).hexdigest(),
                historical_bytes_equal_current=(blob == path.read_bytes()),
                historical_text_equal_current=(blob.decode('utf-8').replace('\r\n', '\n') ==
                                               path.read_text(encoding='utf-8').replace('\r\n', '\n')))


def main():
    prefs_path = T / 'author_97963_roles_20261015/source_preferences_v12.json'
    prefs = read(prefs_path)
    wanted = ['A20261014_OWN_STOP', 'A20261014_AUG23_NO_STOP',
              'A20261014_AUG22_COUNTERTREND', 'A20261015_REMOVE119844',
              'A20261015_JULY30_CHOP_EXIT_NOT_LOCAL_STRENGTH',
              'A20261015_P107_NEXT_BAR_AND_LATER_RETURN',
              'A20261015_GLOBAL_CLOSE_LOW_UPDATE_AND_AUG29_INFLECTION']
    author = []
    for key in wanted:
        row = prefs['sources'][key]
        path = ROOT / row['path']
        assert sha(path) == row['sha256'], key
        author.append(dict(id=key, **bind(path), source_record=read(path),
                           use='Direct author clarification; historical pending notes are superseded by newer explicit replies.'))
    current_quote = ('у уровня от 16 июня нету сильной реакции от уровня и это видно (разве там есть сильное начало движения? нету.)\n\n'
                     'я вижу всего лишь два бара, которые совпадают с этим уромнем.\n\n'
                     'а у ровня от 29 авугста мы видим сильное движение цены от этого уровня')
    current = dict(source_kind='direct_user_message_current_turn', exact_text=current_quote,
                   context=dict(symbol='BTCUSDT', interval='1d', year=2025,
                                June16_high=108955.5, August29_low=107432.6),
                   confirmed_meaning='June16 matching contacts do not constitute strong initial movement; August29 has the stronger own movement in this comparison.',
                   not_claimed=['No minimum ATR or day count supplied.',
                                'The two matching bars are an author visual assessment, not a newly specified exact-contact detector.',
                                'No universal ban on two-contact, mirror, or channel-boundary levels.',
                                'No absolute preference for every inflection over all other level types.'])
    lectures = ROOT / 'knowledge/catalog/lectures'
    primary = [
        context(lectures/'06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',455,527,
                'The meaningful originating event is selected first; later contacts are separate confirmation of that origin.',
                ['The lecture does not prescribe generic oldest-bar priority or deny all later reinforcement.',
                 'Its LP-as-positive-strength wording is superseded by later author instructions; not restored here.']),
        context(lectures/'44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,679,
                'A trend inflection stops the ongoing movement and produces a meaningful opposite movement, rather than a single-bar pause.',
                ['No universal magnitude or duration cutoff is given.',
                 'Author close-based low update definition remains authoritative.']),
        context(lectures/'21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,405,
                'Distinguish a main movement and its stop from a local wave trapped between stronger boundaries; a strong level changes the balance.',
                ['Local levels are not universally invalid; lines399–405 explicitly allow circumstances for them.',
                 'No numerical selection weights or ATR threshold are given.']),
        context(lectures/'21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,95,
                'Precision and density of contacts and historical recurrence can strengthen a level; they are distinct from the own originating movement.',
                ['The PN >3 ATR statement concerns PN bar size; it is not a universal departure threshold.',
                 'Do not discard accurate mirror contacts just to make an origin preference win.'])]
    feedback_path = ROOT/'_knowledge_base/user_level_feedback.jsonl'
    feedback = feedback_path.read_text(encoding='utf-8').splitlines()
    journal = [dict(**bind(feedback_path), line_start=i, line_end=i,
                    exact_record=json.loads(feedback[i-1])) for i in (50,200)]
    assert journal[0]['exact_record']['price'] == 108955.5
    assert journal[1]['exact_record']['price'] == 108988
    raw_path = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    facts_path = T/'PN_history_resume_20261016/comparison_108955/chart_facts.json'
    facts = read(facts_path)
    bars = read(raw_path)['bars']
    observed = []
    for idx, kind, price in [(237,'H',108955.5),(311,'L',107432.6)]:
        origin = bars[idx]
        assert origin['high' if kind=='H' else 'low'] == price
        prior = [{**b, 'close_time_ms': b['open_time_ms']+DAY} for b in bars[idx-10:idx]]
        atr = closed_author_atr(prior, origin['open_time_ms'], interval_ms=DAY)
        atr_value = atr['value']
        direction = -1 if kind == 'H' else 1
        descriptive = []
        for horizon in (1,2,3,5,10,15,20):
            window = bars[idx+1:idx+1+horizon]
            most = max(window, key=lambda b: direction*(b['low' if kind=='H' else 'high']-price))
            best_wick = most['low' if kind=='H' else 'high']
            best_close = max(window, key=lambda b: direction*(b['close']-price))
            descriptive.append(dict(future_bars=horizon, end_bar_open_UTC=window[-1]['open_time'],
                                    known_at_ms=window[-1]['open_time_ms']+DAY,
                                    raw_max_wick_departure=direction*(best_wick-price),
                                    raw_max_wick_departure_ATR=direction*(best_wick-price)/atr_value,
                                    max_wick_bar_open_UTC=most['open_time'],
                                    raw_max_close_departure_ATR=direction*(best_close['close']-price)/atr_value,
                                    end_close_departure_ATR=direction*(window[-1]['close']-price)/atr_value,
                                    note='Descriptive future-closed horizons only; no LP exclusion, no causal attribution, no quality label or threshold.'))
        target = next(t for t in facts['targets'] if t['price'] == price)
        observed.append(dict(origin_global_index=idx, kind=kind, price=price,
                             origin=origin, source_json_pointer=f'/bars/{idx}',
                             actual_origin_close_time_ms=origin['open_time_ms']+DAY,
                             prior_author_ATR=atr,
                             nearby_real_bars=bars[idx-5:idx+21],
                             descriptive_departures=descriptive,
                             saved_algorithm_own_current_leg_evidence=target['current_selection'].get('own_current_leg_evidence'),
                             saved_algorithm_reaction_episodes=target['current_selection'].get('reaction_episodes'),
                             saved_algorithm_stopping_contacts=target['current_selection'].get('stopping_contacts')))
    june, august = [next(x['current_selection'] for x in facts['targets'] if x['price']==price)
                    for price in (108955.5,107432.6)]
    own = next(x for x in june['reaction_episodes'] if x['best']['index'] == 237)
    neg_june = next(x['arrival_atr'] for x in june['stopping_contacts'] if x['index'] == 237)
    neg_aug = next(x['arrival_atr'] for x in august['stopping_contacts'] if x['index'] == 311)
    assert own['best']['distance_atr'] > 3 and neg_june < 0 and neg_aug < 0
    report = dict(schema='author_reaction_source_review_v1', recorded_date='2026-10-16',
        scope='Bounded primary-source interpretation and OHLC observation; no detector, runtime, preference or state changes.',
        current_author_message=current, prior_author_sources=author, primary_contexts=primary,
        exact_feedback_records=journal,
        feedback_scope='J50 June16 inflection-mode rejection is distinct from J200 September27 mirror-limit rejection. New current author comparison resolves relative strength, not every possible standalone use.',
        historical_versions=[history_binding(feedback_path),*[history_binding(ROOT/x['path']) for x in primary]],
        observation_sources=[bind(raw_path),bind(facts_path),bind(prefs_path),bind(ROOT/'knowledge_bot/scenario_author_atr.py')],
        observations=observed,
        counterexamples=[dict(proposed_shortcut='A departure >=3 ATR implies a strong independent origin.',
            counterexample='June16 has3.078782131193929 measured ATR but is explicitly rejected as a strong start in this author comparison.',
            exact_algorithm_measure=own,
            second_author_counterexample='The July28 local line received3ATR distance; author says post-July30 movement belongs to the July10 chop context, not independent local strength.'),
            dict(proposed_shortcut='Reject every origin with negative3-bar arrival.',
                 rejected_June16=neg_june,accepted_August29=neg_aug,
                 conclusion='Would wrongly reject the accepted August29 origin too.')],
        implementation_relevant_distinctions=[
            'Meaningful own incoming movement/stop and subsequent independent departure are separate from a later contact episode.',
            'Use a confirmed parent/current movement context to distinguish a brief countertrend impulse from a real main-turn origin.',
            'A strong foundation can begin a range/chop; immediate departure is not a mandatory universal rule (July10 PN author example).',
            'Preserve contact geometry and later mirror evidence as evidence, but do not convert them into an unproven own inflection or strong origin.',
            'Compare nearby usable foundations; do not apply a blanket inflection-first hierarchy or universal ban on local levels.',
            'Current own-current-leg ordinary departure for Aug29 is1.83293ATR while its general own_reactions list is empty; the two pathways are semantically distinct.'
        ],
        numerical_limits='No new universal strong-reaction threshold, arrival threshold, horizon, minimum contact count, or scoring weight established by this review.',
        future_data_rule='Each descriptive horizon is known only after its last included bar closes; it is not a signal available at origin time.',
        tests=dict(exact_origin_identity=True, prior_ATR_only=True, shared_author_ATR=True,
                   no_legacy_ATR=True, two_shortcut_counterexamples_verified=True,
                   source_hashes_checked=True))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'source_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=bind(OUT/'source_review.json'),
                         prior_author_sources=len(author), primary_contexts=len(primary),
                         prior_ATR={str(x['price']):x['prior_author_ATR']['value'] for x in observed},
                         historical_versions=[{'path':x['path'],'same':x.get('historical_text_equal_current')} for x in report['historical_versions']]),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
