"""One bounded omitted-seed inventory and semantic controls; no selector/PN replay."""
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'reaction_credit_scope_20261023'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def save(name, obj):
    (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


start = time.monotonic()
f = module('_mirror_inventory_fixture', T/'confirmed_limit_strength_20261019/mechanism_experiment.py')
source = inspect.getsource(f.fixture).replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",
                                           "T/'author_mar2_noise_20261023/source_preferences_v32.json'")
ns = dict(f.__dict__, BASE=BASE)
exec(compile(source, '<bounded_current_fixture>', 'exec'), ns)
c = ns['fixture'](BASE/'candidate')
g = importlib.import_module(c['d'].__package__+'.level_structure')
h = module('_independent_mirror_certificate', OUT/'independent_mirror_certificate.py')
bars, p = c['bars'], c['d'].structure_params(c['params'])
atrs = g.atr_series(bars, p.atr_period)
before = digest({'bars': [vars(b) for b in bars], 'params': asdict(p), 'rows': c['rows']})
print(json.dumps({'phase':'fixture_ready','seconds':time.monotonic()-start,'raw':len(c['rows']),'local_offset':c['offset']}),flush=True)
inventory = h.discover_independent_mirrors(bars, p, atrs,
    existing_prices=[x['price'] for x in c['rows']], geometry=g)
inventory['index_coordinates'] = 'current_discovery_local_window'
inventory['global_offset'] = c['offset']
inventory['observed_as_of_ms'] = c['snap']['as_of_ms']
inventory['local_closed_count'] = len(bars)
save('mirror_inventory.json', inventory)
print(json.dumps({'phase':'inventory_ready','seconds':time.monotonic()-start,
                  'seeds':inventory['seed_count'],'certificates':len(inventory['certificates'])}),flush=True)

# Source-specific evaluation is downstream of the generic inventory. These
# observed indices/prices are never detector conditions or discovery inputs.
i, j = 470-c['offset'], 504-c['offset']
default = next((x for x in inventory['certificates'] if x['price']==71805.2), None)
named, named_reason = h.certify_mirror_pair(bars, i, 'L', j, p, atrs, geometry=g)
early, early_reason = h.certify_mirror_pair(bars[:j], i, 'L', j, h.closed_params(p,j), atrs[:j], geometry=g)
prefix_named, _ = h.certify_mirror_pair(bars[:j+1],i,'L',j,h.closed_params(p,j+1),atrs[:j+1],geometry=g)
manual = replace(p, excluded_contacts=(*p.excluded_contacts,(bars[i].open_time,'L',bars[i].low)))
manual_result, _ = h.certify_mirror_pair(bars,i,'L',j,manual,atrs,geometry=g)
orphan = replace(p, automatic_origin_events=tuple(e for e in p.automatic_origin_events
    if not any(q['timestamp']==bars[i].open_time and q['kind']=='L' for q in e.get('suppressed_contacts',[]))))
orphan_result, _ = h.certify_mirror_pair(bars,i,'L',j,orphan,atrs,geometry=g)
bad_events = deepcopy(p.automatic_origin_events)
for e in bad_events:
    if e.get('index')==i and e.get('kind')=='L':e['origin_known_at_ms']=bars[i].open_time+1
bad_result, _ = h.certify_mirror_pair(bars,i,'L',j,replace(p,automatic_origin_events=bad_events),atrs,geometry=g)
future_events = deepcopy(p.automatic_origin_events)
for e in future_events:
    if e.get('index')==i and e.get('kind')=='L':e['origin_known_index']=i
future_result, _ = h.certify_mirror_pair(bars,i,'L',j,replace(p,automatic_origin_events=future_events),atrs,geometry=g)
lp2_events = deepcopy(p.automatic_origin_events)
for e in lp2_events:
    if e.get('index')==i and e.get('kind')=='L':e['role']='false_breakout_two_bar'
lp2_result, _ = h.certify_mirror_pair(bars,i,'L',j,replace(p,automatic_origin_events=lp2_events),atrs,geometry=g)

# Small symmetric market fixture with a non-PN own wick and a foreign pending
# crossing. Reflect all OHLC/roles about300; numerical geometry is unchanged.
Bar = c['d'].Bar
synthetic = [Bar(1704067200000+n*86400000,115,120,112,117,0.) for n in range(23)]
for n,ohlc in {18:(115,120,110,117),19:(114,118,109,113),20:(113,114,95,102),21:(102,103,89,90),22:(90,95,88,91)}.items():
    synthetic[n]=Bar(synthetic[n].open_time,*ohlc,0.)


def synthetic_params(bs, kind, price):
    e={'index':20,'indices':[20],'kind':kind,'role':'chop','known_index':20,
       'time':g.time_of(bs[20]),'context_source':'prior_origin','origin_index':18,
       'origin_known_index':18,'origin_time':g.time_of(bs[18]),'origin_price':price,
       'origin_status':'pending','suppressed_contacts':[{'index':20,'kind':kind,
          'timestamp':bs[20].open_time,'price':bs[20].low if kind=='L' else bs[20].high}]}
    q=e['suppressed_contacts'][0]
    return g.StructureParams(automatic_origin_events=(e,),automatic_origin_exclusions=((q['timestamp'],kind,q['price']),))


sp=synthetic_params(synthetic,'L',110)
sl,_=h.certify_mirror_pair(synthetic,20,'L',22,sp,g.atr_series(synthetic,14),geometry=g)
reflected=[Bar(b.open_time,300-b.open,300-b.low,300-b.high,300-b.close,0.) for b in synthetic]
rp=synthetic_params(reflected,'H',190)
sr,_=h.certify_mirror_pair(reflected,20,'H',22,rp,g.atr_series(reflected,14),geometry=g)
own_bad=deepcopy(synthetic)
own_bad[22]=Bar(own_bad[22].open_time,90,99,88,91,0.)
own_bad_cert,_=h.certify_mirror_pair(own_bad,20,'L',22,sp,g.atr_series(own_bad,14),geometry=g)

prefix_reviews=[]
for certificate in inventory['certificates']:
    endpoint=certificate['technical_price_endpoint']; group=certificate['formation_group']
    end=group['known_index']+1
    other=next(x['index'] for x in group['contacts']
               if (x['index'],x['kind'])!=(endpoint['index'],endpoint['kind']))
    fresh,reason=h.certify_mirror_pair(bars[:end],endpoint['index'],endpoint['kind'],other,
        h.closed_params(p,end),atrs[:end],geometry=g)
    prefix_reviews.append({'price':certificate['price'],'closed_count':end,
                           'certificate_reproduced':fresh==certificate,'refusal':reason})

checks={
    'baseline_598_and_offset152':len(c['rows'])==598 and c['offset']==152,
    'raw_candidate_rows_and_geometry_inputs_immutable':before==digest({'bars':[vars(b) for b in bars],'params':asdict(p),'rows':c['rows']}),
    'all_new_prices_absent_from_baseline':all(x['price'] not in {r['price'] for r in c['rows']} for x in inventory['certificates']),
    'no_score_working_or_PN_authority_granted':all(x['existence_admission'] and not x['strength_change_authorized'] and not x['working_selection_authorized'] and not x['native_PN_graph_changed'] for x in inventory['certificates']),
    '71805_generic_certificate_exists':default is not None,
    'author_named_pair_independently_certified':named is not None and [x['index']+c['offset'] for x in named['formation_group']['contacts']]==[470,504],
    'named_pair_unavailable_before_second_closed_bar':early is None,
    'named_pair_closed_prefix_equals_full_observation':prefix_named==named,
    'explicit_manual_constraint_blocks':manual_result is None,
    'orphan_constraint_blocks':orphan_result is None,
    'inconsistent_clock_blocks':bad_result is None,
    'future_parent_blocks':future_result is None,
    'foreign_LP2_not_silently_waived':lp2_result is None,
    'H_L_reflection_symmetric':sl is not None and sr is not None and sl['formation_group']['known_index']==sr['formation_group']['known_index'] and sl['formation_group']['crossing_index']==sr['formation_group']['crossing_index'],
    'own_piercing_not_ordinary':own_bad_cert is None,
    'source_pair_does_not_need_PN_or_departure':named is not None and not g.paranormal_bar(bars,i,atrs[i]) and g.ordinary_held_departure(bars,i,bars[i].low,'L',h.own_geometry_params(p),atrs) is None,
    'later_Mar23_Mar25_not_used_for_formation':named is not None and named['formation_group']['known_index']<517-c['offset'],
    'all_inventory_certificates_reproduced_on_their_closed_prefix':all(x['certificate_reproduced'] for x in prefix_reviews),
}
global_certificates=c['h'].rebase_bar_indices(deepcopy(inventory['certificates']),c['offset'])
evaluation={'scope':'Source identity evaluation only; no author date or price is used by the generic inventory.',
    'global_offset':c['offset'],'default_algorithmic_certificate':default,
    'author_named_pair_certificate':named,'author_named_pair_refusal':named_reason,
    'default_algorithmic_certificate_global':c['h'].rebase_bar_indices(deepcopy(default),c['offset']) if default else None,
    'author_named_pair_certificate_global':c['h'].rebase_bar_indices(deepcopy(named),c['offset']) if named else None,
    'manual_BSU_assigned':False,'earlier_algorithmic_witness_is_not_an_additional_author_label':True}
save('source_pair_evaluation.json',evaluation)
save('inputs.json',{'global_offset':c['offset'],'as_of_ms':c['snap']['as_of_ms'],
                    'bars':[vars(b) for b in bars],'structure_params':asdict(p),'atrs':atrs,
                    'native_candidate_count':len(c['rows'])})
paths=[Path(__file__),OUT/'independent_mirror_certificate.py',OUT/'mirror_inventory.json',OUT/'source_pair_evaluation.json',OUT/'inputs.json',
       BASE/'source_review.json',T/'author_mar2_noise_20261023/source_preferences_v32.json',
       T/'confirmed_limit_strength_20261019/mechanism_experiment.py',
       ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md']
paths += list((BASE/'candidate').rglob('*.py'))
paths += [BASE/'result'/name for name in ('preselection.json','snapshot.json','historical_PN_context.json','working_selection.json')]
for name in ('author_reply.json','group_supervision.json'):
    if (OUT.parent/name).exists():paths.append(OUT.parent/name)
hashes=dict(c['bindings'])
hashes.update({p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
report={'schema':'independent_mirror_existence_bounded_inventory_v1','scope':{
    'native_full_discovery_or_PN_recomputed':False,'selector_replayed':False,
    'fixture_work':'Reconstructed ordinary pending-origin parameters with saved PN context; stopped before native structural discovery.',
    'baseline_raw_count':len(c['rows']),'existing_profiles_changed':False,'production_or_active_candidate_changed':False,
    'candidate_copy_created':False,'strength_or_working_selection_promoted':False,
    'formation_group_not_unique_author_BSU':True},
    'counts':{'excluded_seed_endpoints':inventory['seed_count'],'new_existence_certificates':len(inventory['certificates']),
              'refusals':len(inventory['refusals']),
              'skipped_existing_or_duplicate_prices':inventory['seed_count']-len(inventory['certificates'])-len(inventory['refusals'])},
    'global_certificates_summary':[{'price':x['price'],'technical_price_endpoint':x['technical_price_endpoint'],
        'formation_group':x['formation_group']} for x in global_certificates],
    'source_pair_evaluation':evaluation,
    'closed_prefix_reviews':prefix_reviews,
    'checks':checks,'all_checks_passed':all(checks.values()),'source_hashes':hashes,
    'elapsed_seconds':time.monotonic()-start,
    'limitations':['Typed existence evidence only: new candidates have not passed the full native discovery/working-selection pipeline.',
        'The ordinary own-line profiles are diagnostic. They are not authorized replacements for native strength/event roles.',
        'Foreign LP1/nonreturning chop provenance is retained; LP2, orphan/manual, own-piercing, invalid and future provenance are not waived.',
        'The automatic earlier mirror pair is separate from the explicitly named author sufficient pair; no earliest historical full-engine availability is claimed.',
        'Successful own LP validation/strength is a separate typed consumer and receives no scalar bonus here.'],
    'next_step':'Review collateral existence additions and causal downstream consumers before considering native integration. Active candidate remains unchanged.'}
save('report.json',report)
print(json.dumps({'phase':'complete','all_checks_passed':report['all_checks_passed'],'failed':[k for k,v in checks.items() if not v],
                  'counts':report['counts'],'seconds':report['elapsed_seconds']}),flush=True)
assert report['all_checks_passed'],checks
