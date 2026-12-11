"""Bounded same-side inventory. No discovery, selector, PN build or core writes."""
from collections import Counter
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
ACTIVE = T/'mirror_native_integration_20261023'
DAY = 86400000
BINDINGS = {}


def bind(path):
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def union(rows):
    result = []
    for row in rows:
        if row not in result:
            result.append(row)
    return result


sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
package = '_same_side_limit_inventory'
spec = importlib.util.spec_from_file_location(package, ACTIVE/'candidate/__init__.py',
    submodule_search_locations=[str(ACTIVE/'candidate')])
module = importlib.util.module_from_spec(spec)
sys.modules[package] = module
spec.loader.exec_module(module)
d = importlib.import_module(package+'.engine.level_discovery')
g = importlib.import_module(package+'.engine.level_structure')
s = importlib.import_module(package+'.engine.level_selection')
evidence = importlib.import_module(package+'.engine.level_evidence_strength')
mirror = importlib.import_module(package+'.engine.independent_mirror_certificate')
admission = importlib.import_module(package+'.engine.mirror_group_admission')
history = importlib.import_module(package+'.engine.level_history')
for name in ['level_discovery', 'level_structure', 'level_selection', 'level_evidence_strength',
             'independent_mirror_certificate', 'mirror_group_admission', 'level_history',
             'continuation_context', 'independent_limit_foundation']:
    bind(ACTIVE/f'candidate/engine/{name}.py')
bind(Path(__file__))


def own_view(bars, p, atrs, index, kind, price):
    profile = g.level_profile(bars, price, index, kind, mirror.own_geometry_params(p), atrs)
    ordinary, forbidden = mirror._ordinary(profile)
    chop = s.interaction_chopping(bars, price, profile['events'], atrs, d.DiscoveryParams())
    contexts = s.stopping_contexts(bars, price, profile['events'], d.DiscoveryParams(),
                                   chop['runs'], origin_index=index)
    return profile, ordinary, contexts, chop


def pair_group(bars, contacts, contexts, profile, chop, price, p):
    return evidence.separated_stopping_group(contacts, contexts, price, p.precision_atr,
        chop['runs'], bars=bars, events=profile['events'])


def prove_pair(bars, p, atrs, index, kind, other_index):
    """Same engine group and exact owners; diagnostics do not mutate native scope."""
    if type(index) is not int or type(other_index) is not int or not 0 <= index < len(bars) or not 0 <= other_index < len(bars):
        return None, 'participant_outside_closed_history'
    if index == other_index:
        return None, 'distinct_participants_required'
    price = getattr(bars[index], 'high' if kind == 'H' else 'low')
    if g.paranormal_bar(bars, index, atrs[index]):
        return None, 'PN_quote_endpoint_outside_non_PN_inventory'
    profile, ordinary, contexts, chop = own_view(bars, p, atrs, index, kind, price)
    contacts = [x for x in ordinary if x['kind'] == kind and x['index'] in (index, other_index)]
    if {x['index'] for x in contacts} != {index, other_index}:
        return None, 'own_LP_chop_or_nonordinary_participant'
    group = pair_group(bars, contacts, contexts, profile, chop, price, p)
    if not group:
        return None, 'no_existing_separated_stopping_group'
    known = group['known_index']
    prefix, pp, aa = bars[:known+1], mirror.closed_params(p, known+1), atrs[:known+1]
    fp, fc, fx, fr = own_view(prefix, pp, aa, index, kind, price)
    pair = [x for x in fc if x['kind'] == kind and x['index'] in (index, other_index)]
    repeated = pair_group(prefix, pair, fx, fp, fr, price, pp)
    if not repeated or repeated['indices'] != group['indices'] or repeated['known_index'] != known:
        return None, 'closed_prefix_does_not_reproduce_group'
    sources = []
    for contact in pair:
        owned, reason = mirror._foreign_sources(prefix, contact['index'], price, kind, pp, aa, g)
        if reason:
            return None, reason
        sources = union([*sources, *owned])
    scoped = admission.scoped_contacts_params(p, pair, sources, price, bars)
    native = g.level_profile(bars, price, index, kind, scoped, atrs)
    native_contacts, _ = mirror._ordinary(native)
    native_ids = {(x['index'], x['kind']) for x in native_contacts}
    if not all((x['index'], kind) in native_ids for x in pair):
        return None, 'current_extra_owner_or_current_own_role_guard'
    native_chop = s.interaction_chopping(bars, price, native['events'], atrs, d.DiscoveryParams())
    native_contexts = s.stopping_contexts(bars, price, native['events'], d.DiscoveryParams(),
                                         native_chop['runs'], origin_index=index)
    native_pair = [x for x in native_contacts if x['kind'] == kind and x['index'] in (index, other_index)]
    native_group = pair_group(bars, native_pair, native_contexts, native, native_chop, price, p)
    if not native_group:
        return None, 'current_scoped_stopping_context_unproved'
    return {
        'price': price, 'technical_quote_index': index, 'kind': kind,
        'unique_author_formative_bar_assigned': False,
        'quote_endpoint_is_PN': False,
        'formation_group': group, 'contacts': pair,
        'stopping_contexts': [{'index':x['index'], 'kind':kind, **fx[x['index'],kind]} for x in pair],
        'known_index': known, 'known_at_ms': bars[known].open_time+DAY,
        'closed_prefix_count': known+1, 'closed_prefix_reproduced': True,
        'current_scoped_group': native_group,
        'foreign_context_evidence': sources,
        'foreign_sources_preserved': True,
        'working_selection_claimed': False, 'numeric_strength_added': 0,
    }, None


def scan(bars, p, atrs, seeds, existing_prices):
    decisions, certificates = [], []
    for index, kind in seeds:
        price = getattr(bars[index], 'high' if kind == 'H' else 'low')
        row = {'index':index, 'kind':kind, 'price':price, 'date':g.time_of(bars[index]), 'pair_attempts':[]}
        if price in existing_prices:
            row['status'] = 'already_current_raw_price'
        elif g.paranormal_bar(bars, index, atrs[index]):
            row['status'] = 'PN_quote_endpoint_outside_non_PN_inventory'
        else:
            profile, ordinary, contexts, chop = own_view(bars,p,atrs,index,kind,price)
            seed = next((x for x in ordinary if x['index']==index and x['kind']==kind),None)
            if not seed:
                row['status'] = 'own_seed_not_ordinary'
            else:
                partners = [x for x in ordinary if x['kind']==kind and x['index']!=index
                            and pair_group(bars,[seed,x],contexts,profile,chop,price,p)]
                for other in partners:
                    cert, reason = prove_pair(bars,p,atrs,index,kind,other['index'])
                    row['pair_attempts'].append({'other_index':other['index'],'reason':reason,'passed':bool(cert)})
                    if cert:
                        certificates.append(cert)
                row['status'] = ('proved_same_side_group' if any(x['passed'] for x in row['pair_attempts'])
                                 else 'foreign_or_current_guard_refusal' if partners
                                 else 'no_existing_same_side_stopping_group')
        decisions.append(row)
    return {'seed_count':len(seeds),'status_counts':dict(Counter(x['status'] for x in decisions)),
            'certificate_count':len(certificates),'unique_quote_count':len({x['price'] for x in certificates}),
            'certificates':certificates,'decisions':decisions}


def main():
    started = time.monotonic()
    data = read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    rows = read(ACTIVE/'integration/candidate/preselection.json')
    snap = read(ACTIVE/'integration/candidate/snapshot.json')
    lineage = read(ACTIVE/'integration/candidate/historical_PN_context.json')
    market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    bars = [d.Bar(**x) for x in data['bars']]
    full = [d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market
            if x['open_time_ms']+DAY<=data['as_of_ms']]
    p = g.StructureParams(**data['structure_params'])
    atrs = data['atrs']; offset = data['global_offset']
    by_time = {b.open_time:i for i,b in enumerate(bars)}
    seeds = sorted({(by_time[c[0]],c[1]) for c in p.automatic_origin_exclusions if c[0] in by_time})
    prices = {x['price'] for x in rows}
    local = scan(bars,p,atrs,seeds,prices)
    print(json.dumps({'local':{k:v for k,v in local.items() if k not in ('certificates','decisions')},'seconds':time.monotonic()-started}),flush=True)
    fr = lineage['full_history_resolution']
    rebased = history.rebase_bar_indices(asdict(p),offset)
    rebased['automatic_origin_events'] = union([*rebased['automatic_origin_events'],*fr['events']])
    rebased['automatic_origin_exclusions'] = union([*rebased['automatic_origin_exclusions'],*fr['constraints']])
    rebased['independent_confirmed_PN_origins'] = union([*rebased['independent_confirmed_PN_origins'],*fr['retained_origins']])
    full_p = g.StructureParams(**rebased)
    full_atrs = g.atr_series(full,p.atr_period)
    entire = scan(full,full_p,full_atrs,[(i+offset,k) for i,k in seeds],prices)
    for observation, shift in ((local,0),(entire,offset)):
        for cert in observation['certificates']:
            ids={(x['index']-shift,x['kind']) for x in cert['contacts']}
            representatives=[]
            for row in rows:
                existing={(x['index'],x['kind']) for x in row.get('structure',{}).get('events',[])
                          if x.get('confirms_level') and not x.get('entry_context_only')
                          and x.get('contact_rule')=='close_wick'}
                if ids<=existing:
                    representatives.append({'price':row['price'],'bsu_index_local':row['bsu_index'],
                                            'bsu_time':row['bsu_time']})
            cert['existing_raw_representatives_of_both_actual_contacts']=representatives
            cert['any_participant_exact_quote_already_raw']=[x['price'] for x in cert['contacts'] if x['price'] in prices]
            cert['global_participants']=[{'index':x['index']+(offset if shift==0 else 0),
                'date':x['time'],'kind':x['kind'],'price':x['price']} for x in cert['contacts']]
            cert['interpretation']=('already_represented_group_alternative_quote' if representatives
                else 'missing_same_side_confirmation_of_existing_raw_quote' if cert['any_participant_exact_quote_already_raw']
                else 'missing_current_window_group' if shift==0 else 'full_history_only_group_not_native_window_admission')
    positive=local['certificates'][0]
    ci, ck = positive['technical_quote_index'],positive['kind']
    cj=next(x['index'] for x in positive['contacts'] if x['index']!=ci)
    known=positive['known_index']; quote=positive['price']
    manual=replace(p,excluded_contacts=(*p.excluded_contacts,(bars[ci].open_time,ck,quote)))
    orphan=replace(p,automatic_origin_events=tuple(x for x in p.automatic_origin_events
        if not any(q['timestamp']==bars[ci].open_time and q['kind']==ck for q in x.get('suppressed_contacts',[]))))
    later=deepcopy(positive['foreign_context_evidence'][0]);later['known_index']=known+1
    later['known_at_ms']=bars[known+1].open_time+DAY
    extra=replace(p,automatic_origin_events=(*p.automatic_origin_events,later))
    bad=deepcopy(p.automatic_origin_events)
    for owner in bad:
        if owner in positive['foreign_context_evidence']:owner['origin_known_index']=owner['index']
    controls={
        'real_H_pair_proved':prove_pair(bars,p,atrs,ci,ck,cj)[0] is not None,
        'real_L_pair_proved':any(x['kind']=='L' for x in local['certificates']),
        'future_participant_refused':prove_pair(bars[:known],mirror.closed_params(p,known),atrs[:known],ci,ck,cj)[0] is None,
        'self_pair_refused':prove_pair(bars,p,atrs,ci,ck,ci)[0] is None,
        'manual_constraint_not_removed':prove_pair(bars,manual,atrs,ci,ck,cj)[0] is None,
        'orphan_constraint_not_removed':prove_pair(bars,orphan,atrs,ci,ck,cj)[0] is None,
        'future_additional_current_owner_not_removed':prove_pair(bars,extra,atrs,ci,ck,cj)[0] is None,
        'parent_known_on_contact_refused':prove_pair(bars,replace(p,automatic_origin_events=bad),atrs,ci,ck,cj)[0] is None,
    }
    save('controls.json',{'checks':controls,'all_checks_passed':all(controls.values()),
        'test_fixture':'first generic local result, no manual target used by scanner',
        'selector_called':False})
    result = {'scope':'bounded_inventory_not_native_admission_or_working_selection',
        'local_offset':offset,'current_raw_count':len(rows),'closed_history_count':len(full),
        'local_closed_count':len(bars),'requested_as_of_ms':data['as_of_ms'],
        'observed_closed_cutoff_ms':full[-1].open_time+DAY,
        'local_projected_context':local,'full_OHLC_and_retained_context_union':entire,
        'full_context_policy':'Full retained PN events/parents union rebased current local owners; no PN recomputation. Same 253 current-window seeds only.',
        'all_history_foundation_types_covered':False,'seconds':time.monotonic()-started,
        'checks':{'raw687':len(rows)==687,'excluded_seeds253':len(seeds)==253,
          'closed701':len(full)==701,'local549_offset152':len(bars)==549 and offset==152,
          'requested_asof_and_closed_context_cutoff_consistent':data['as_of_ms']==snap['as_of_ms'] and fr['as_of_ms']==full[-1].open_time+DAY<=data['as_of_ms'],
          'market_matches_local_OHLC':all((x.open_time,x.open,x.high,x.low,x.close)==(y.open_time,y.open,y.high,y.low,y.close) for x,y in zip(full[offset:],bars)),
          'existing_available_ATR_identical_for_window':all(x==y for x,y in zip(full_atrs[offset:],atrs) if y is not None),
          'ATR_warmup_difference_explicit':all(y is not None or i<10 for i,y in enumerate(atrs)),
          'all_certificates_missing_raw_non_PN':all(x['price'] not in prices and not x['quote_endpoint_is_PN'] for v in (local,entire) for x in v['certificates']),
          'all_closed_prefixes_reproduced':all(x['closed_prefix_reproduced'] for v in (local,entire) for x in v['certificates']),
          'full_event_coverage_retained':all(x in full_p.automatic_origin_events for x in fr['events']),
          'semantic_and_prefix_guards':all(controls.values()),
          'input_hashes_still_current':all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in BINDINGS.items())},
        'source_hashes':BINDINGS}
    result['all_checks_passed']=all(result['checks'].values())
    save('inventory.json',result)
    bind(OUT/'inventory.json');bind(OUT/'controls.json')
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    prefs=read(T/'author_mar2_noise_20261023/source_preferences_v32.json')
    journal_path=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
    journal=[json.loads(x) for x in journal_path.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    author=[]
    for price in sorted({x['price'] for x in entire['certificates']}):
        rr=[x for x in registry if x.get('target',{}).get('price')==price]
        author.append({'price':price,'exact_registry_records':[{'id':x['id'],'target':x['target'],
            'source':x.get('author_source'),'wording':x.get('author_text',{}).get('saved_wording')} for x in rr],
            'top_level_journal_records':[{'line':i+1,'record':x} for i,x in enumerate(journal) if x.get('price')==price],
            'no_label_inference_from_nearby_price':True})
    primary=[]
    for file,lines,meaning in [
      ('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md',[635,711],'Two hits establish limit type; gaps and rebounds remain valid, precision and repetition affect strength.'),
      ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0003.md',[97,139],'Separated imperfect contacts can show holding; source gives examples, not the engine numerical tolerance.')]:
        path=bind(ROOT/'knowledge/catalog/lectures'/file)
        primary.append({'path':path.relative_to(ROOT).as_posix(),'lines':lines,'meaning':meaning})
    for path in [T/'separated_holding_rule_20261022/author_reply.json',ACTIVE/'author_independent_foundations.json']:
        bind(path)
    report={'decision':'inventory_only_no_native_activation','all_checks_passed':result['all_checks_passed'],
      'checks':result['checks'],'counts':{'excluded_seeds':len(seeds),'current_raw':len(rows),
        'local_missing_quotes':local['unique_quote_count'],'local_pairs':local['certificate_count'],
        'full_history_missing_quotes':entire['unique_quote_count'],'full_history_pairs':entire['certificate_count']},
      'conclusion':'One wholly absent current-window pair94722.9/94749.9; one missing same-side contact group at existing raw62810;117884 is an already represented group. Two further groups require prewindow contacts and remain historical diagnostics.',
      'source_aware_exact_quote_review':author,
      'september18_preference_status':next({k:v for k,v in x.items() if k in ('id','status','pairwise_label','interpretation','constraints','strict_pairwise_training_eligible','exact_origin_learning_eligible')} for x in prefs['preferences'] if x.get('id')=='P117_SEP18'),
      'primary_contexts':primary,
      'author_scope_notes':['J45 exact94749.9 is an inflection-mode rejection for channel/noise; do not turn it into absence of a same-side limit group or automatic permission to select another quote of the pair.',
        'No exact top-price registry/journal label found for other five quotes in this bounded corpus;117884 has explicit unknown pairwise status and accepted contact role on117896.7.',
        'No new author BSU, working label, numerical limit tolerance, score, or LP bonus is assigned.'],
      'minimal_additive_route_proposal':{'type':'independent_same_side_limit_group',
        'seam':'discover native typed group profiles after existing foundation discovery; reserve every existing raw price and keep its original record unchanged',
        'proof':'Same-kind ordinary pair containing actual historical quote; existing separated_stopping_group; closed-prefix reproduction; all foreign sources validated; all current owners guarded.',
        'admission':'Separate existence_known clock and technical quote from author BSU; no PN/strong-origin requirement, no fake mirror tag. Preserve scoring and working guards; no automatic selection.',
        'scope':'Only current-window certificates for a first isolated integration. Full701-only pairs are excluded from native proposal because changing window policy is not authorized.',
        'expected_additions':local['unique_quote_count'],'expected_original_profiles_unchanged':len(rows),
        'risks':['Two coordinates of one94722.9/94749.9 group; preserve J45 scoped rejection and evaluate representative quality.',
          '117884 duplicates already represented group; no new author level inferred.',
          '62810.5 would expose a group missing at62810, but unchanged62810 record remains a separate existing-coordinate recovery gap.',
          'General foreignsame-side association remains engineering scope; unsupportedLP2/chop owners remain refused.'],
        'estimated_work':'One isolated copy/additive admission route plus bounded saved-PN replay; full public run only after collateral/quality review.'},
      'limitations':['Not a full history seed inventory: only253 current excluded endpoints scanned.',
        'No PN graph recomputation, selector replay, scoring change or working availability proof.',
        'Own geometry is diagnostic until exact foreign association/current owner guards pass; original sources remain intact.',
        'Current native stopping/group tolerances are inherited engineering parameters, not newly claimed author thresholds.',
        'Full history retains all savedPN events but that ledger is explicitly incomplete for every foundation type.',
        'Full-vs-localATR differs only first10 local warmup entries; all available localATR values match.',
        'The source-aware label scan is bounded to385registry records,246journal rows andv32; not exhaustive across all repository prose.'],
      'source_hashes':dict(BINDINGS)}
    save('report.json',report)
    print(json.dumps({'full':{k:v for k,v in entire.items() if k not in ('certificates','decisions')},'checks':result['checks'],'seconds':result['seconds']}),flush=True)


if __name__=='__main__':
    main()
