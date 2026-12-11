"""Regression checks for own closed-bar returns and the dated January origin."""
from pathlib import Path
import json
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p/'knowledge_bot').is_dir())
STAGE = T/'contact_LP_credit_20261202' if '--all-contacts' in sys.argv else OUT
sys.path[:0] = list(map(str, (STAGE, ROOT, T/'level_chop_context_20261014', T/'level_causal_lineage_20261014')))

from candidate.engine.level_discovery import Bar, DiscoveryParams, Level
from candidate.engine.independent_strength import IndependentStrengthComparator
from candidate.engine.origin_lp_return import independent_return
from candidate.engine.level_selection import ordinary_departures

DAY = 86400000


def synthetic_geometry():
    def bars(values, mirror):
        if mirror:
            values = [(200-o, 200-l, 200-h, 200-c) for o,h,l,c in values]
        return [Bar(i*DAY, o, h, l, c, 0.) for i,(o,h,l,c) in enumerate(values)]

    for mirror in (False, True):
        kind = 'H' if mirror else 'L'
        candles = [(102,105,100,103), (103,107,102,106), (106,107,102,104)]
        sweep = (104,105,99.9,103)
        role = dict(index=3, kind=kind, known_index=3, indices=[3], role='false_breakout', entry_context_only=True)
        def witness(data, event, limit=None, history=()):
            series = bars(data, mirror)
            return independent_return(series, 100, 0, kind, len(series) if limit is None else limit, [event], history)

        picture = candles+[sweep]
        actual = witness(picture, role)
        assert actual['return_approach_index']==2 and actual['known_at_ms']==4*DAY
        assert witness(picture,role,3) is None
        assert witness(picture,dict(role,origin_price=101)) is None
        assert witness(picture,dict(role,kind='L' if mirror else 'H')) is None
        assert witness(candles[:2]+[(105,108,102,107),sweep],role) is None
        assert witness(candles+[(104,105,99.99,103)],role) is None
        assert witness(picture,dict(role,role='chop')) is None
        assert witness(picture,dict(role,role='chop'),history=[dict(index=3,kind=kind)])==actual
        two = dict(role,role='false_breakout_two_bar',indices=[3,4],known_index=4)
        picture = candles+[(104,105,98.5,99),(99,104,98,103)]
        assert witness(picture,two,4) is None
        assert witness(picture,two)['known_at_ms']==5*DAY
        assert witness(picture[:-1]+[(99,101,98,99)],two) is None

        # A reaction that cleared the ordinary quality gate before the
        # return remains independently supported. A held series is separate.
        series = bars(candles+[sweep, (103,110,102,109)], mirror)
        contact = dict(index=0, indices=[0], kind=kind, known_index=0, atr=4.,
                       price=100., role='touch', contact_rule='close_wick', confirms_level=True)
        for basis in ('rejection_tail','clean_hold'):
            trace = []
            episodes = ordinary_departures(series,100.,[contact,role],DiscoveryParams(),minimum=1.,
                contexts={(0,kind):dict(basis=basis,known_index=0,formation_chop=[])},
                subject_origin_index=0,subject_origin_kind=kind,origin_credit_audit=trace)
            assert episodes and not trace


def observed_prefixes():
    folder = T/'Dec25_replay_20261127/selection/trial'
    bars = [Bar(**b) for b in json.loads((folder/'selector_context.json').read_bytes())['bars']]
    baseline = json.loads((T/'catalog_neighbor_contrasts_20261130/origin_credit.json').read_bytes())
    target = next(x for x in baseline['matched_episodes'] if x['price']==91151)
    index = target['origin_index']
    row = next(x for x in json.loads((folder/'preselection.json').read_bytes()) if x['price']==91151)
    calc = IndependentStrengthComparator()
    level = Level(row['price'], index, row['bsu_time'], 'support')
    results = []
    for observation in target['observations']:
        last = observation['through']
        view = calc.calculate(bars[:last+1], level, DiscoveryParams(), as_of_ms=bars[last].open_time+DAY)
        ordinary = [e['best']['index'] for e in view['reaction_episodes']]
        traces = view.get('departure_after_separate_LP', [])
        assert index not in ordinary
        for item in traces:
            w = item['independent_return']
            assert w['return_approach_index']==81 and w['first_index']==w['known_index']==83
            assert w['known_at_ms']<=bars[last].open_time+DAY
        results.append(dict(last_closed_index=last, previously_attributed=observation['origin_reaction'],
                            now_attributed=index in ordinary, separate_departure=bool(traces)))
    assert any(r['previously_attributed'] and r['separate_departure'] for r in results)
    if STAGE != OUT:
        neighbor = next(r for r in json.loads((folder/'preselection.json').read_bytes()) if r['price']==91166.6)
        full = calc.calculate(bars,Level(neighbor['price'],neighbor['bsu_index'],neighbor['bsu_time'],'support'),
                              DiscoveryParams(),as_of_ms=bars[-1].open_time+DAY)
        assert [x['best']['index'] for x in full['reaction_episodes']]==[104]
        assert full['profile']['mirror_pair']==[79,403]
        assert any(x['independent_return']['origin_index']==79 and x['independent_return']['first_index']==83
                   for x in full['departure_after_separate_LP'])
    return results


if __name__=='__main__':
    synthetic_geometry()
    results = observed_prefixes()
    (STAGE/'credit_checks.json').write_text(json.dumps(dict(support_and_resistance_geometry='pass',
        observations=results),indent=2)+'\n',encoding='utf-8')
    print('PASS',len(results),'closed market prefixes and mirror controls')
