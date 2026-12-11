"""Replay the author chart target against previously computed automatic selections."""
import hashlib
import json
from datetime import datetime
from math import isclose
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p/'knowledge_bot').is_dir())
PRIOR = T/'working_ATR_clock_20261130'
PARENT = T/'author_C02_both_Dec25_20261130'


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def binding(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    answer = read(OUT/'author_reply.json')
    chart = answer['chart']
    prices = [r['price'] for r in chart['origins']]
    question_file = PRIOR/'questions.json'
    questions = read(question_file)
    question, = [q for q in questions['pending'] if q['id']==answer['question_id']]
    assert question['symbol']==chart['symbol'] and question['prices']==prices
    assert datetime.fromisoformat(question['as_of_UTC']).timestamp()*1000==chart['as_of_ms']
    parent_file = PARENT/'source_preferences_v50.json'
    prefs = read(parent_file)
    source_id = answer['id']
    source = binding(OUT/'author_reply.json')
    assert source_id not in prefs['sources'] and 'author_contextual_working_pairs' not in prefs
    prefs['parent_binding'] = binding(parent_file)
    prefs['sources'][source_id] = dict(**source, json_pointer='/quote', quote=answer['quote'],source_kind=answer['source_kind'])
    prefs['author_contextual_working_pairs'] = [dict(author_source_id=source_id, **chart,
        chart_prices_to_keep=prices, entry_context=answer['entry_context'], strict_pairwise_training_eligible=False)]
    prefs['version_note'] = 'v51. На срезе BTC 23 сентября 2026 обе линии остаются на графике. Одну из них автор может мысленно убрать при разборе конкретной ТВХ.'
    prefs['v51_extension'] = dict(source=source, parent=prefs['parent_binding'], question=binding(question_file))
    prefs['verification'] = dict(prefs['verification'], new_dated_contextual_working_pairs=1, new_dated_channel_decisions=0)
    assert prefs['author_asset_spacing_rules']==read(parent_file)['author_asset_spacing_rules']
    # The discarded 59 081 neighbor is a separately confirmed counterexample.
    previous = T/'author_one_ATR_spacing_20261026/author_confirmation.json'
    assert read(previous)['selection_decision']['working_selection'] is False
    assert read(previous)['selection_decision']['exact_native_price']==59081.4
    market = prefs['market_source']
    market_file = ROOT/market['path']
    assert binding(market_file)['sha256']==market['sha256']
    observed = {r['open_time_ms']:r for r in read(market_file)['bars']}
    for origin in chart['origins']:
        ms = round(datetime.fromisoformat(origin['bar_open_utc']).timestamp()*1000)
        assert ms+86400000<=chart['as_of_ms'] and observed[ms][origin['wick']]==origin['price']
    native = {}
    sources = [previous, question_file, market_file, OUT/'author_reply.json', parent_file]
    for version in ('before','after','spacing_last'):
        path = PRIOR/f'2026-09-23_{version}.json'
        frame = read(path)
        assert frame['as_of_ms']==chart['as_of_ms']
        decisions = {r['price']:r for r in frame['decisions']}
        for origin in chart['origins']:
            assert decisions[origin['price']]['origin']==origin['bar_open_utc']
        levels = frame['catalog']['native_working']
        missing = [price for price in prices if price not in levels]
        native[version] = dict(working_count=len(levels), missing_pair_members=missing,
                               both_automatically_selected=not missing)
        sources.append(path)
    assert native['before']['both_automatically_selected']
    assert native['spacing_last']['missing_pair_members']==[81787]
    assert isclose(frame['atr'], question['ATR']) and isclose((prices[1]-prices[0])/frame['atr'],question['gap_ATR'])
    # This is an annotated chart for this market and cutoff alone. No author label is fed to discovery.
    reviewed = list(levels)
    reviewed.extend(native['spacing_last']['missing_pair_members'])
    assert set(reviewed)-set(levels)=={81787} and len(reviewed)==len(set(reviewed))
    report = dict(author_source_id=source_id, chart=chart, gap_points=prices[1]-prices[0], gap_ATR=question['gap_ATR'],
                  ATR=frame['atr'], native_checks=native, reviewed_trial_chart=reviewed,
                  individually_confirmed_by_this_answer=prices, entry_context=answer['entry_context'],
                  candidate_promoted=False, sources=[binding(p) for p in sources])
    questions['pending'].remove(question)
    questions['pending'].append(read(OUT/'december_question.json'))
    questions['resolved'].append(dict(question, status='answered', chart=(PRIOR.name+'/'+question['chart']),
                                     answer=answer['quote'], source=source['path']))
    save(OUT/'source_preferences_v51.json',prefs)
    save(OUT/'reviewed_selection.json',report)
    save(OUT/'questions.json',questions)
    print('Active and trial working selections verified:',native)


if __name__=='__main__':
    main()
