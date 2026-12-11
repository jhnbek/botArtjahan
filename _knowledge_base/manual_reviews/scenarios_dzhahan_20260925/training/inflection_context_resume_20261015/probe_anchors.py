"""Compare bounded context/ordinary-reaction hypotheses before full selection."""
from dataclasses import replace
import importlib
import importlib.util
import sys
from prepare import OUT, T, ROOT, Q, BASE, read, write

sys.path[:0] = [str(ROOT), str(Q)]
NAME = '_current_leg_research'
spec = importlib.util.spec_from_file_location(NAME, OUT/'candidate/__init__.py',
    submodule_search_locations=[str(OUT/'candidate')])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
discovery = importlib.import_module(NAME+'.engine.level_discovery')
snapshot = importlib.import_module(NAME+'.snapshot')
selector = importlib.import_module(NAME+'.engine.level_selection')


def main():
    context = read(T/'origin_followthrough_20261015/current_context_inputs.json')
    bars = [discovery.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
            for r in context['daily']]
    results = {}
    for mode in ['disabled', 'raw_large', 'ordinary_large', 'ordinary_strong']:
        p = replace(discovery.DiscoveryParams(), current_leg_inflection=mode != 'disabled',
                    current_leg_reaction_mode=mode)
        anchors = discovery.inflection_anchors(bars, p)
        records = [{'index': i, 'kind': k, 'origin_time': discovery.bar_time(bars[i]), **a}
                   for (i, k), a in anchors.items()]
        results[mode] = records
        print(mode, len(anchors), [(r['origin_time'][:10], r['kind'], r['price'],
            r['confirmation_time'][:10], round(r['current_leg_reaction']['ordinary_reversal_atr'], 3))
            for r in records if 'current_leg_reaction' in r], flush=True)
    write('anchor_ablation.json', {
        'scope': 'Full closed history in the current549-bar discovery window; raw inflection stage before automatic-origin constraints.',
        'modes': results, 'production_promoted': False,
        'ordinary_strong_threshold': 'Existing StructureParams.strong_reaction_atr=1.5; engineering subset, not a new author threshold.',
    })


if __name__ == '__main__':
    main()
