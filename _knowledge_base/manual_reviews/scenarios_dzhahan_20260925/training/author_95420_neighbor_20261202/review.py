"""Evaluate the dated author working-chart exclusion using the saved native selector inputs."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p / 'knowledge_bot').is_dir())
PREVIOUS = T/'author_September_pair_20261202'
CLOCK = T/'working_ATR_clock_20261130'
ENGINE = T/'author_Aug29_neighbor_20261127'
DEC = T/'Dec25_replay_20261127/selection/trial'
sys.path.insert(0, str(CLOCK))
from replay_clock import digest, load_module, read


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def source(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    reply = read(OUT/'author_reply.json')
    source_id = reply['id']
    questions = read(PREVIOUS/'questions.json')
    question, = [q for q in questions['pending'] if q['id']==reply['question_id']]
    cutoff = round(datetime.fromisoformat(question['as_of_UTC']).timestamp()*1000)
    price, origin = question['price'], question['origin']
    parent = PREVIOUS/'source_preferences_v51.json'
    prefs = read(parent)
    market_file = ROOT/prefs['market_source']['path']
    assert source(market_file)['sha256']==prefs['market_source']['sha256']
    bars = read(market_file)['bars']
    historical = {b['open_time'][:10]:b for b in bars if b['open_time_ms']+86400000<=cutoff}
    assert historical[origin[:10]]['low']==price
    assert question==read(PREVIOUS/'december_question.json')
    decision = dict(author_source_id=source_id, exchange='bybit', market='linear', symbol=question['symbol'],
                    interval=question['interval'], as_of_ms=cutoff, observed_price=price, wick='low',
                    origin_open_UTC=origin, working_selection=False, reason='near_author_levels',
                    preferred_neighbor_prices_explicitly_named=[], question=source(PREVIOUS/'december_question.json'))
    assert source_id not in prefs['sources']
    prefs['parent_binding'] = source(parent)
    prefs['sources'][source_id] = dict(**source(OUT/'author_reply.json'), quote=reply['quote'],
                                       json_pointer='/quote',source_kind=reply['source_kind'])
    prefs.setdefault('author_dated_working_exclusions',[]).append(decision)
    prefs['version_note'] = 'v52. На графике BTC 25 декабря 2025 автор убрал 95 420,3 из-за близости своих уровней.'
    prefs['v52_extension'] = dict(parent=source(parent), source=source(OUT/'author_reply.json'),
                                  dated_working_exclusion=source_id)
    prefs['verification'] = dict(prefs['verification'],new_dated_working_exclusions=1,new_dated_contextual_working_pairs=0)
    # The 94k line has its own original review. It was not named in the new reply.
    journal_ref = prefs['sources']['J146']
    journal = ROOT/journal_ref['path']
    assert source(journal)['sha256']==journal_ref['sha256']
    original = json.loads(journal.read_text(encoding='utf-8-sig').splitlines()[journal_ref['line_start']-1])
    assert {k:original[k] for k in journal_ref['record']}==journal_ref['record']
    assert original[journal_ref['quote_field']]==journal_ref['quote']
    preferred = next(r for r in prefs['preferences'] if r['id']=='P940_JAN14')['preferred']
    observed = preferred['observed_OHLC_identity']
    author_price = preferred['reference_price']
    assert observed['price_identity_exact'] and historical[observed['bar_open_UTC'][:10]][observed['wick']]==author_price
    geometry_file = ROOT/'_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
    geometry = read(geometry_file)['levels']
    nearby = next(r for r in geometry if r['id']=='L12')
    assert nearby['price_approx']==author_price and all(c['date'] in historical for c in nearby['touches'])
    dated_context = dict(source_ids=['J146','L12'], price=author_price, origin=observed['bar_open_UTC'],
                         confirmations=[c['date'] for c in nearby['touches']], gap_points=abs(price-author_price),
                         named_in_new_reply=False)

    suffix = load_module('bounded_native_replay', ENGINE/'validation_plan/run_suffix.py')
    case = dict(raw=str(DEC/'preselection.json'), params=str(DEC/'selection_params.json'), frozen_output=str(DEC))
    variants = {}
    inputs = [parent, OUT/'author_reply.json', PREVIOUS/'december_question.json', journal, geometry_file, market_file,
              DEC/'preselection.json', DEC/'selection_params.json', DEC/'selection_audit.json', DEC/'snapshot.json',
              DEC/'selector_selected_levels.json', ENGINE/'validation_plan/run_suffix.py']
    for version, stage in [('before',ENGINE), ('after',CLOCK), ('spacing_last',CLOCK/'spacing_last')]:
        public_file = CLOCK/f'2025-12-25_{version}.json'
        full = read(public_file)
        result = suffix.frozen_suffix(stage/'candidate',case,{})
        audit = result['audit']
        if version=='before':
            assert audit==read(DEC/'selection_audit.json') and result['selected']==read(DEC/'selector_selected_levels.json')
        assert cutoff==full['as_of_ms']==result['frozen_as_of_ms']
        assert len(audit)==full['raw_count']==524
        assert digest([(r['price'],r['bsu_time'],r['bsu_index']) for r in audit])==full['raw_identity_hash']
        assert digest([(r['price'],r['origin_evidence'],r['reaction_episodes'],r['independent_strength'])
                       for r in audit])==full['own_evidence_hash']
        native = [r['price'] for r in audit if r['decision']=='kept']
        assert native==full['catalog']['native_working']
        rows = {r['price']:r for r in audit}
        assert rows[price]['bsu_time']==origin
        def trace(p):
            visited = set()
            steps = []
            while p is not None:
                assert p not in visited
                visited.add(p)
                row = rows[p]
                steps.append({key:row.get(key) for key in ('price','bsu_time','decision','reasons','stronger_price')})
                p = row.get('stronger_price') if row['decision']=='rejected' else None
            return steps
        catalog = full['catalog']['experimental_working']
        variants[version] = dict(native_count=len(native), discarded_robot_line=price not in native,
                                 kept_documented_author_line=author_price in native,
                                 native_matches_both_checks=price not in native and author_price in native,
                                 robot_line_trace=trace(price), author_line_trace=trace(author_price),
                                 catalog_working=catalog)
        inputs.append(public_file)

    chart = list(variants['spacing_last']['catalog_working'])
    assert price in chart and author_price not in chart
    chart[chart.index(price)] = author_price
    # Use previously confirmed display prices for the December channel in the reviewed chart.
    channel_file = T/'author_C02_both_Dec25_20261130/reviewed_selection.json'
    prior_chart = read(channel_file)
    assert prior_chart['as_of_ms']==cutoff
    aliases = {o['observed_price']:r['display_price'] for r in prior_chart['reviewed_chart_levels']
               for o in r.get('observations',[]) if o.get('author_alias')}
    for r in prior_chart['reviewed_chart_levels']:
        if 'market_group_price' in r:
            aliases[r['market_group_price']]=r['display_price']
    chart = [aliases.get(p,p) for p in chart]
    assert set(prior_chart['working_channel_prices']).issubset(chart) and len(chart)==len(set(chart))
    assert variants['before']['discarded_robot_line'] and not variants['spacing_last']['discarded_robot_line']
    assert not any(v['kept_documented_author_line'] for v in variants.values())
    dated_context['gap_in_last_closed_D1_ATR'] = dated_context['gap_points']/full['atr']
    questions['pending'].remove(question)
    questions['resolved'].append(dict(question,status='answered',answer=reply['quote'],
                                     chart=source(PREVIOUS/question['chart'])['path'],source=source(OUT/'author_reply.json')['path']))
    inputs.append(channel_file)
    save(OUT/'source_preferences_v52.json',prefs)
    save(OUT/'questions.json',questions)
    save(OUT/'reviewed_selection.json',dict(decision=decision, separately_sourced_neighbor=dated_context,
          automatic_checks=variants, reviewed_chart_prices=chart, chart_scope='trial catalog with dated author corrections',
          source_of_other_roles=source(PREVIOUS/'december_origins.json'), other_lines_individually_approved=False,
          native_selection_modified=False,sources=[source(p) for p in inputs]))
    print('Verified',len(variants),'selection variants on',len(audit),'BTC candidates.')


if __name__=='__main__':
    main()
