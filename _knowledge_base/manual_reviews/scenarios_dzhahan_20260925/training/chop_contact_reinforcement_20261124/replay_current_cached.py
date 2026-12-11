"""Fresh selection of all frozen discovery candidates; no discovery rerun claim."""
from pathlib import Path
from dataclasses import fields
import argparse, importlib, importlib.util, json, time

OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_replay_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
args=argparse.ArgumentParser();args.add_argument('--date',required=True);date=args.parse_args().date
dest=OUT/'replays'/date;dest.mkdir(parents=True,exist_ok=True)
assert not (dest/'report.json').exists(), 'completed replay is immutable'
folder=BASE/'prefixes'/date
baseline_snapshot=T/'same_area_evidence_20261124/replays'/date/'snapshot.json'
bindings={c.rel(p):c.sha(p) for p in [Path(__file__),BASE/'common.py',c.MARKET,
    folder/'snapshot.json',folder/'selection_params.json',folder/'preselection.json',baseline_snapshot,
    *sorted((OUT/'candidate').rglob('*.py'))]}
m=c.package(OUT/'candidate','_clock_replay_'+date.replace('-',''))
d=m['engine.level_discovery'];s=m['engine.level_selection'];h=m['engine.level_history']
old=c.read(baseline_snapshot);config=c.read(folder/'selection_params.json');raw=c.read(folder/'preselection.json')
full=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
      for b in c.read(c.MARKET)['bars'] if b['open_time_ms']+c.DAY<=old['as_of_ms']]
offset=config['working_offset'];bars=full[offset:]
values=config['params']
for key in ('excluded_contacts','automatic_origin_exclusions'):
    values[key]=tuple(tuple(x) for x in values[key])
p=d.DiscoveryParams(**values)
names={f.name for f in fields(d.Level)}
assert all(set(x)<=names for x in raw)
levels=[d.Level(**x) for x in raw]
print(json.dumps(dict(phase='selection',date=date,raw=len(raw))),flush=True)
# Only historical PN guards are reused; all selection calculations remain fresh.
from dataclasses import asdict
assert date=='current'
cache_base=T/'author_90422_rejection_20261123'
cache_review=BASE/'cache_review/report.json'
review=c.read(cache_review)
assert review['all_checks_passed'] and review['reuse_recommended']
c.validate(review['source_hashes'])
for path in ('engine/late_contact_attribution.py','engine/historical_PN_context.py','engine/level_discovery.py'):
    assert c.sha(OUT/'candidate'/path)==c.sha(BASE/'candidate'/path),path
cache_path=cache_base/'public_result/guarded_frames.json'
adapter_path=cache_base/'params_adapter.py'
for path in (cache_path,adapter_path,cache_review):bindings[c.rel(path)]=c.sha(path)
spc=importlib.util.spec_from_file_location('_clock_params_adapter',adapter_path)
adapter=importlib.util.module_from_spec(spc);spc.loader.exec_module(adapter)
p=adapter.params_from_dict(d,config['params'])
cache=c.read(cache_path);assert cache['source_market_sha256']==c.sha(c.MARKET)
frames={f['closed_count']:f['params'] for f in cache['frames']}
late=importlib.import_module(d.__package__+'.late_contact_attribution')
g=importlib.import_module(d.__package__+'.level_structure')
original_init=late.LateContactAttribution.__init__
reused=[]
def cached_init(self,owner,params):
    original_init(self,owner,params)
    if len(owner.full)!=701 or owner.offset!=152:return
    for count,values in frames.items():
        guarded=adapter.params_from_dict(d,values)
        assert asdict(late.clean_params(guarded))==asdict(self.params)
        self.guarded_discovery_params[count]=guarded
        self.prefixes[count]=(d.structure_params(guarded),g.atr_series(owner.full[:count],guarded.atr_period))
        reused.append(count)
late.LateContactAttribution.__init__=cached_init

started=time.monotonic();audit=[];attr={}
selected=s.select_working_levels(bars,levels,p,audit=audit,full_bars=full,working_offset=offset,attribution_audit=attr)
from dataclasses import asdict
c.save(dest/'selected_levels.json',h.rebase_bar_indices([asdict(x) for x in selected],offset))
audit=h.rebase_bar_indices(audit,offset)
old_by={x['price']:x for x in old['selection_audit']};new_by={x['price']:x for x in audit}
changes=[dict(price=price,old_decision=old_by[price]['decision'],new_decision=row['decision'],
    old_reasons=old_by[price]['reasons'],new_reasons=row['reasons'],
    changed_fields=[k for k in sorted(set(row)|set(old_by[price])) if row.get(k)!=old_by[price].get(k)],
    old_reactions=old_by[price]['reaction_episodes'],new_reactions=row['reaction_episodes'])
    for price,row in new_by.items() if row!=old_by[price]]
identity=lambda row:(row['price'],row['bsu_time'])
old_kept={identity(x) for x in old['selection_audit'] if x['decision']=='kept'}
new_kept={identity(x) for x in audit if x['decision']=='kept'}
def legacy_own_fields(value):
    """Exclude only the new top-level evidence field; retain all old fields."""
    return {key:item for key,item in value.items() if key!='chop_reinforcement_evidence'}

checks=dict(same_raw_identities=set(old_by)==set(new_by),
    legacy_own_fields_unchanged=all(legacy_own_fields(row['independent_strength'])==
        legacy_own_fields(old_by[price]['independent_strength']) for price,row in new_by.items()),
    all_reactions_known_by_cutoff=all(e['best']['known_index']<len(full) for r in audit for e in r['reaction_episodes']),
    delayed_reaction_not_backdated=all(e['best']['known_at_ms']<=old['as_of_ms']
        and e['best']['reaction_end_index']<=e['best']['known_index']
        for r in audit for e in r['reaction_episodes'] if e['best'].get('independent_mirror_delayed_admission')),
    inputs_unchanged=all(c.sha(c.ROOT/path)==sha for path,sha in bindings.items()))
report=dict(schema='frozen_discovery_fresh_selection_clock_replay_v1',date=date,
    comparison_baseline=c.rel(baseline_snapshot),
    closed_D1=len(full),raw_count=len(raw),working_before=len(old_kept),working_after=len(new_kept),
    working_identities_unchanged=old_kept==new_kept,added_working=sorted(new_kept-old_kept),removed_working=sorted(old_kept-new_kept),
    changes=changes,checks=checks,all_checks_passed=all(checks.values()),
    source_hashes=bindings,seconds=round(time.monotonic()-started,3),
    discovery_rerun=False,active_candidate_changed=False,PN_guard_frames_reused=reused,PN_cache_review=c.rel(cache_review))
c.save(dest/'selection_audit.json',audit)
c.save(dest/'attribution.json',attr)
c.save(dest/'working_selection.json',dict(as_of_ms=old['as_of_ms'],selection=[x for x in audit if x['decision']=='kept'],selection_count=len(new_kept)))
c.save(dest/'report.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','changes')}),flush=True)
print('changed_rows',len(changes),flush=True)
