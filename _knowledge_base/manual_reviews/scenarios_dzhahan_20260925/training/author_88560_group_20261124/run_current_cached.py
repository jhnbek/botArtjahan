"""Fresh closed-prefix discovery; no author prices are inputs to the detector."""
from common import *
from dataclasses import asdict
from datetime import datetime, timezone
import argparse, time, importlib


def main():
    args = argparse.Namespace(date='current')
    cache_review=read(OUT/'cache_review/report.json')
    assert cache_review['reuse_recommended'] and cache_review['all_checks_passed']
    validate(cache_review['source_hashes'])
    cutoff = (datetime.fromtimestamp(read(BASE/'public_result/snapshot.json')['as_of_ms']/1000, timezone.utc)
              if args.date == 'current' else datetime.strptime(args.date, '%Y-%m-%d').replace(tzinfo=timezone.utc))
    asof = int(cutoff.timestamp() * 1000)
    folder = OUT/'prefixes'/args.date
    assert not (folder/'snapshot.json').exists(), 'immutable completed run'
    bars = [b for b in read(MARKET)['bars'] if b['open_time_ms'] + DAY <= asof]
    candidate = OUT/'candidate'
    bindings = {rel(p): sha(p) for p in [Path(__file__), OUT/'common.py', MARKET, OUT/'cache_review/report.json',
        *sorted(candidate.rglob('*.py')),
        *sorted((T/'level_chop_context_20261014').glob('*.py')),
        *sorted((T/'level_causal_lineage_20261014').glob('*.py'))]}
    cache_path=BASE/'public_result/guarded_frames.json'
    bindings[rel(cache_path)]=sha(cache_path)
    adapter_path=BASE/'params_adapter.py'
    bindings[rel(adapter_path)]=sha(adapter_path)
    spec=importlib.util.spec_from_file_location('_LP2_param_adapter',adapter_path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    cache=read(cache_path);assert cache['source_market_sha256']==sha(MARKET)
    frames={f['closed_count']:f['params'] for f in cache['frames']}
    name='_LP2_cached_current'
    m = package(candidate, name)
    late=importlib.import_module(name+'.engine.late_contact_attribution')
    geometry=importlib.import_module(name+'.engine.level_structure')
    discovery=m['engine.level_discovery']
    original_init=late.LateContactAttribution.__init__
    reuse=[]
    def cached_init(self,owner,params):
        original_init(self,owner,params)
        if len(owner.full)!=701 or owner.offset!=152:return
        for count,values in frames.items():
            guarded=adapter.params_from_dict(discovery,values)
            assert asdict(late.clean_params(guarded))==asdict(self.params)
            self.guarded_discovery_params[count]=guarded
            self.prefixes[count]=(discovery.structure_params(guarded),geometry.atr_series(owner.full[:count],guarded.atr_period))
            reuse.append(count)
    late.LateContactAttribution.__init__=cached_init
    selection = m['engine.level_selection']
    original = selection.select_working_levels
    captured = {}

    def capture(local, levels, params, audit=None, **kwargs):
        captured['preselection'] = [asdict(x) for x in levels]
        captured['selection_params'] = asdict(params)
        captured['working_offset'] = kwargs.get('working_offset', 0)
        print(json.dumps(dict(phase='selection', date=args.date, raw=len(levels))), flush=True)
        return original(local, levels, params, audit=audit, **kwargs)

    selection.select_working_levels = capture
    print(json.dumps(dict(phase='discovery', date=args.date, closed_D1=len(bars))), flush=True)
    started = time.perf_counter()
    try:
        result = m['snapshot'].discover_author_daily_levels(bars, asof)
    finally:
        selection.select_working_levels = original
        late.LateContactAttribution.__init__=original_init
    save(folder/'snapshot.json', result)
    save(folder/'preselection.json', captured['preselection'])
    save(folder/'selection_params.json', dict(params=captured['selection_params'],
                                             working_offset=captured['working_offset']))
    kept = [r for r in result['selection_audit'] if r['decision'] == 'kept']
    save(folder/'working_selection.json', dict(as_of_ms=asof, selection=kept, selection_count=len(kept)))
    own_profiles = [r['independent_strength']['profile'] for r in result['selection_audit']]
    checks = dict(
        all_input_closed=all(b['open_time_ms'] + DAY <= asof for b in bars),
        correct_count=result['closed_D1_count'] == len(bars),
        correct_asof=result['as_of_ms'] == asof,
        all_events_available=all(e.get('known_index', e['index']) < len(bars)
            for p in own_profiles for e in p['events']),
        all_qualifications_available=all(p.get('qualified_index') is None or
            p['qualified_index'] < len(bars) for p in own_profiles),
        no_future_reaction=all(e['best']['known_index'] < len(bars)
            for r in result['selection_audit'] for e in r['reaction_episodes']),
        no_teacher_inputs=result['no_teacher_inputs'] is True,
        no_model_or_orders=result['active_model_connected'] is False and
            result['automatic_orders_allowed'] is False,
        source_hashes_unchanged=all(sha(ROOT/p) == h for p, h in bindings.items()))
    report = dict(schema='fresh_LP2_mirror_discovery_with_verified_guard_cache_v1', date=args.date,
        cutoff_utc=cutoff.isoformat(), checks=checks, all_checks_passed=all(checks.values()),
        closed_PN_frames_reused=reuse, cache_validation=rel(OUT/'cache_review/report.json'),
        closed_D1=len(bars), raw_count=len(captured['preselection']), working_count=len(kept),
        working_offset=captured['working_offset'], source_hashes=bindings,
        seconds=round(time.perf_counter()-started, 3), runtime_changed=False,
        all_author_constraints_evaluated=False)
    save(folder/'verification.json', report)
    save(folder/'manifest.json', {rel(p):sha(p) for p in folder.glob('*.json') if p.name != 'manifest.json'})
    print(json.dumps({k:v for k,v in report.items() if k != 'source_hashes'}), flush=True)
    assert report['all_checks_passed']


if __name__ == '__main__':
    main()
