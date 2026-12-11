"""Compare the disputed turn to a confirmed turn and find explicit local-level labels."""
from collections import Counter
from hashlib import sha256
import json
import re
from frames import DAY, ENGINE, HERE, MARKET, TRAINING, date_of, read, save


def turns():
    audit = read(ENGINE/'validation_plan/final_current/selection_audit.json')
    bars = read(MARKET)['bars']
    rows = []
    for price, author in [(111950., 'limit_and_mirror'), (107432.6, 'confirmed_inflection')]:
        r = next(row for row in audit if row['price']==price)
        proof = r['own_current_leg_evidence']
        ctx, reaction = proof['context'], proof['current_leg_reaction']
        time_ms = bars[proof['confirmation_index']]['open_time_ms']+DAY
        assert proof['status']=='confirmed' and proof['closed_ordinary_departure_validation']['known_at_ms']==time_ms
        assert ctx['known_index']<=proof['confirmation_index'] and proof['mirror_confirmation']['contact_known_at_ms']<=time_ms
        rows.append(dict(price=price,origin=r['bsu_time'][:10],author=author,
                         available_UTC=date_of(time_ms),native_turn=r['confirmed_inflection'],
                         ordinary_reaction_ATR=reaction['ordinary_reversal_atr'],incoming_ATR=proof['incoming_atr'],
                         new_closing_extreme=ctx['new_leg_close_extreme'],next_close_extends=ctx['next_close_extends_leg'],
                         previous_mirror_day=proof['mirror_confirmation']['time'][:10],
                         wider_range_diagnostic=ctx['broader_range_diagnostic']['reason']))
    assert rows[0]['ordinary_reaction_ATR']>rows[1]['ordinary_reaction_ATR']
    return rows


def local_search():
    collection = TRAINING.parent
    source = collection/'visual_analysis/scenario_analysis.jsonl'
    column_names = ('daily_pattern','hourly_entry','annotations','ambiguity')
    pattern = re.compile(r'слаб\w* (?:дневн\w* )?(?:уров|лини)|внутренн\w* (?:уров|лини)|'
                         r'внутри (?:дневн\w* )?(?:канал|диапазон)|локальн\w* (?:дневн\w* )?(?:уров|лини)|'
                         r'(?:уров\w*|лини\w*) (?:на [\w ]+)?локальн',re.I)
    descriptions = [json.loads(s) for s in source.read_text('utf-8-sig').splitlines()]
    market = {r['scenario_id']:r for r in (json.loads(s) for s in
              (TRAINING/'market_v2/cases.jsonl').read_text('utf-8-sig').splitlines())}
    hits = []
    for r in descriptions:
        sid = r['scenario_id']
        if sid not in market:
            continue
        fields = {k:r[k] for k in column_names if pattern.search(str(r[k]))}
        if fields:
            hits.append(dict(scenario=sid,fields=fields,market=market[sid]['market_symbol']))
    case=market[145]
    for file, checksum in case['source_images_sha256'].items():
        assert sha256((collection/file).read_bytes()).hexdigest()==checksum
    author = next(q for q in read(HERE.parent/'questions.json') if q['id']=='ZEC_145_local_or_working_D1')
    return dict(source=source.relative_to(collection).as_posix(),archived_records=len(descriptions),
        eligible_records=len(market),non_BTC_records=sum(r['market_symbol']!='BTCUSDT' for r in market.values()),
        queried_fields=column_names,pattern=pattern.pattern,hits=hits,
        limits='Text search of saved descriptions, not visual relabelling of every chart. '
               'A bar inside a range does not identify the trading line as a weak local level.',
        case145=dict(market=case['market_symbol'],day=date_of(case['signal_d1_open_time_ms']),
            estimated_price=case['level'],original_images=case['source_images_sha256'],
            verified='Internal blue daily line and H1 false breakout entry.',
            author_role=author['role'],source_question=author['id']))


if __name__=='__main__':
    save(HERE/'context.json',dict(turns=turns(),local_search=local_search()))
