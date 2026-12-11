"""Saved snapshot and adversarial reader tests; no native discovery/replay."""
from copy import deepcopy
from datetime import datetime,timezone
import json,importlib.util
from pathlib import Path

OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('_catalog_v2_check',OUT/'evaluate_catalog_coverage.py')
api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
T=api.T;ROOT=api.ROOT
source,aliases,market,contract,bindings=api.load_sources()
checks={};evaluations=[];negative=[]
paths=[
 ('original_ordinary_catalog',T/'formation_catalog_20261029/result/snapshot.json'),
 ('PN_schema_before_aliases',T/'held_PN_catalog_20261030/result/snapshot.json'),
 ('reviewed_alias_change',T/'own_strength_selection_20261120/result/snapshot.json'),
 ('previous_current_candidate',T/'author_91227_rejection_20261123/public_result/snapshot.json'),
 ('current',T/'author_90422_rejection_20261123/public_result/snapshot.json'),
 ('historical_PN_Dec18',T/'held_PN_catalog_20261030/prefix_replay/dec18/snapshot.json'),
 ('historical_pre_PN_Dec17',T/'held_PN_catalog_20261030/prefix_replay/dec17/snapshot.json')]

def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def evaluate(s):return api.evaluate(source,s,market,contract,aliases)
for label,path in paths:
    s=api.read(path);bindings[path.relative_to(ROOT).as_posix()]=api.sha(path)
    result=evaluate(s);legacy=api.old.evaluate(source,s,market,contract)
    save(label+'_coverage.json',result)
    evaluations.append({'case':label,'snapshot_path':path.relative_to(ROOT).as_posix(),'closed_bars':s['closed_D1_count'],
        'v2_valid':result['evaluation_valid'],'v2_catalog_missing':result['missing_catalog_area_ids'],
        'v2_working_missing':result['missing_working_area_ids'],'v1_catalog_missing':legacy['missing_catalog_area_ids'],
        'v1_record_validity':[(r['price'],r['valid']) for r in legacy['M08_record_reviews']],
        'v2_record_validity':[(r['price'],r['schema'],r['valid']) for r in result['proved_record_reviews']]})
    if 'formation_catalog' not in s:
        checks[label+'_snapshot_without_catalog_refused']=not result['evaluation_valid'] and not result['all_author_areas_represented_in_catalog']
        checks[label+'_available_alias_proof_does_not_fabricate_catalog']=all(x['valid'] for x in result['alias_reviews']) and len(result['missing_catalog_area_ids'])==16
    elif s['closed_D1_count']==701:
        checks[label+'_serialized_proofs_valid']=result['evaluation_valid']
        checks[label+'_catalog16_working15']=result['all_author_areas_represented_in_catalog'] and result['represented_catalog_area_count']==16 and result['missing_working_area_ids']==['M08']
    else:
        checks[label+'_serialized_proofs_valid']=result['evaluation_valid']
        checks[label+'_no_future_coverage_claim']=not result['all_author_areas_represented_in_catalog']

full=api.read(paths[4][1])
# Retain only selected audit rows for mutation tests. Rejected candidates cannot
# satisfy either old or new working-native source mapping, so projection itself
# must produce an identical result before negative controls use it.
base={**full,'selection_audit':[r for r in full['selection_audit'] if r['decision']=='kept']}
checks['mutation_projection_identical_to_full_evaluation']=evaluate(base)==evaluate(full)

def nat(s,p):return next(r for r in s['formation_catalog']['native_working_records'] if r['price']==p)
def aud(s,p):return next(r for r in s['selection_audit'] if r['price']==p)
def proved(s,schema):return next(r for r in s['formation_catalog']['proved_formation_records'] if r['certificate']['schema']==schema)
def bad(name,mutate,predicate):
    s=deepcopy(base);mutate(s);r=evaluate(s);passed=predicate(r)
    checks[name]=passed
    negative.append({'test':name,'caught':passed,'evaluation_valid':r['evaluation_valid'],
        'missing_catalog':r['missing_catalog_area_ids'],'missing_working':r['missing_working_area_ids'],
        'failed_integrity_checks':[k for k,v in r['checks'].items() if not v],
        'alias_failed_checks':[{'area':a['area_id'],'failed':[k for k,v in a['checks'].items() if not v]} for a in r['alias_reviews'] if not a['valid']]})

for pair in aliases['pairs']:
    p=pair['new_price'];area=pair['source_area_id'];required=pair['shared_own_ordinary'][0]
    def event(s):return next(e for e in aud(s,p)['independent_strength']['profile']['events'] if e['index']==required['index'] and e['kind']==required['kind'] and e['role']==required['role'])
    missing=lambda r:area in r['missing_catalog_area_ids']
    bad(area+'_removed_catalog_representation',lambda s:s['formation_catalog']['native_working_records'].remove(nat(s,p)),missing)
    bad(area+'_wrong_native_side',lambda s:nat(s,p).update(kind='L' if nat(s,p)['kind']=='H' else 'H'),lambda r:missing(r) and not r['evaluation_valid'])
    bad(area+'_pending_native_status',lambda s:nat(s,p).update(working_status='pending'),lambda r:missing(r) and not r['evaluation_valid'])
    bad(area+'_missing_required_ordinary_contact',lambda s:aud(s,p)['independent_strength']['profile']['events'].remove(event(s)),missing)
    bad(area+'_wrong_actual_contact_price',lambda s:event(s).update(price=event(s)['price']+1),missing)
    bad(area+'_LP_cannot_replace_ordinary',lambda s:event(s).update(role='false_breakout',confirms_level=False,entry_context_only=True),missing)
    bad(area+'_backdated_contact_known',lambda s:event(s).update(known_index=event(s)['known_index']-1),missing)
    bad(area+'_wrong_contact_date',lambda s:event(s).update(time='2026-01-01T00:00:00Z'),missing)
    bad(area+'_future_own_as_of',lambda s:aud(s,p)['independent_strength'].update(as_of_ms=s['as_of_ms']+api.DAY),missing)
    bad(area+'_missing_dated_group_proof',lambda s:aud(s,p)['origin_evidence'].update({k:None for k in pair['_reviewed_foundation_certificates']}),missing)
    bad(area+'_unknown_nearby_quote_not_alias',lambda s:[r.update(price=p+0.01) for r in [aud(s,p),nat(s,p)]],missing)

bad('unknown_proved_schema_refused',lambda s:proved(s,api.PN_SCHEMA)['certificate'].update(schema='unknown_schema'),lambda r:not r['evaluation_valid'])
bad('PN_owner_price_forgery_refused',lambda s:proved(s,api.PN_SCHEMA)['certificate']['foreign_context_evidence'][0].update(origin_price=1),lambda r:not r['evaluation_valid'])
bad('PN_known_clock_backdating_refused',lambda s:proved(s,api.PN_SCHEMA)['certificate'].update(known_at_ms=1),lambda r:not r['evaluation_valid'])
bad('PN_missing_ordinary_member_refused',lambda s:proved(s,api.PN_SCHEMA)['certificate']['ordinary_contacts'].pop(),lambda r:not r['evaluation_valid'])
bad('PN_entry_permission_refused',lambda s:proved(s,api.PN_SCHEMA).update(automatic_orders_allowed=True),lambda r:not r['evaluation_valid'])
bad('M08_ordinary_signature_forgery_refused',lambda s:proved(s,api.ORDINARY_SCHEMA)['certificate']['ordinary_contacts'][0].update(price=1),lambda r:not r['evaluation_valid'] and 'M08' in r['missing_catalog_area_ids'])
def move_to_pending(s):
    rec=proved(s,api.ORDINARY_SCHEMA);s['formation_catalog']['proved_formation_records'].remove(rec)
    s['formation_catalog']['pending_candidates'].append(rec)
bad('M08_complete_proof_in_pending_list_not_representation',move_to_pending,lambda r:r['evaluation_valid'] and 'M08' in r['missing_catalog_area_ids'])
bad('M08_forged_proved_status_refused',lambda s:proved(s,api.ORDINARY_SCHEMA).update(formation_status='pending'),lambda r:not r['evaluation_valid'] and 'M08' in r['missing_catalog_area_ids'])
bad('closed_count_cannot_include_unfinished_D1',lambda s:s.update(closed_D1_count=702),lambda r:not r['evaluation_valid'])
bad('native_evaluation_clock_backdated_refused',lambda s:nat(s,aliases['pairs'][0]['new_price']).update(evaluated_after_close_ms=1),lambda r:not r['evaluation_valid'])
bad('explicit_conflicting_inflection_kind_refused',lambda s:nat(s,125849.7).update(kind='L'),lambda r:not r['evaluation_valid'] and 'M19' in r['missing_catalog_area_ids'])
bad('unknown_duplicate_proof_id_refused',lambda s:s['formation_catalog']['proved_formation_records'].append(deepcopy(s['formation_catalog']['proved_formation_records'][0])),lambda r:not r['evaluation_valid'])

checks['all_source_and_snapshot_bindings_unchanged']=all(api.sha(ROOT/p)==h for p,h in bindings.items())
bindings[Path(__file__).relative_to(ROOT).as_posix()]=api.sha(Path(__file__))
report={'schema':'catalog_reader_v2_saved_snapshot_and_negative_control_review_v1',
 'created_UTC':datetime.now(timezone.utc).isoformat(),'all_checks_passed':all(checks.values()),'checks':checks,
 'source_hashes':bindings,'saved_snapshot_reviews':evaluations,'negative_controls':negative,
 'diagnosis':[
  'Legacy non-M08 coverage demanded the historical exact quote/origin even where the frozen reviewed source mapping permits a different dated representative of the same group. Current M04/M05 therefore appeared missing despite preserved ordinary participants and native formation proofs.',
  'Legacy proof reviews applied the M08 ordinary certificate schema to every proved record. Later PN-held-limit records are a different validated schema and have no automatic M08/author-area assignment. v2 dispatches schemas before source mapping.',
  'Existing native inflection-only records may carry kind=null. v2 resolves only a uniquely exact real dated wick; an explicitly wrong kind is rejected. Current last-closed proof time is distinct from requested as_of time, which can lie inside the next unfinished day.'
 ],
 'coverage_semantics':'Current catalog16/16; working15/16 with M08 catalog-only. Presence, comparative quality, current working selection and entry permission are separate.',
 'scope_limits':[
  'No source contract, frozen report, candidate, level selection, model or runtime changed. Reader output cannot authorize a level or trade.',
  'Only already reviewed aliases are admitted by source signature and preserved dated formation proof. No general price-nearness rule or M04/M05 success whitelist.',
  'All source-confirmation clocks refer to current serialized evidence, not a newly proved earliest historical working/trade availability.',
  'This does not claim all385 historical scenarios/groups have semantic review.'
 ]}
save('report.json',report)
print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'negatives':len(negative),
 'failed':[k for k,v in checks.items() if not v],'report_sha256':api.sha(OUT/'report.json')},ensure_ascii=False))
assert all(checks.values())
