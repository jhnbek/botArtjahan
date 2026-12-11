"""Read-only one-line contact audit; no engine patch, selector or PN replay."""
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'foundation_roles_resume_20261023'
HASHES={}
DAY=86400000


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def union(items):
    result=[]
    for item in items:
        if item not in result:result.append(item)
    return result


sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
package='_contact_62810_current'
spec=importlib.util.spec_from_file_location(package,BASE/'candidate_clock/__init__.py',
    submodule_search_locations=[str(BASE/'candidate_clock')])
m=importlib.util.module_from_spec(spec);sys.modules[package]=m;spec.loader.exec_module(m)
d=importlib.import_module(package+'.engine.level_discovery')
g=importlib.import_module(package+'.engine.level_structure')
s=importlib.import_module(package+'.engine.level_selection')
evidence=importlib.import_module(package+'.engine.level_evidence_strength')
certificate=importlib.import_module(package+'.engine.independent_mirror_certificate')
scope=importlib.import_module(package+'.engine.mirror_group_admission')
h=importlib.import_module(package+'.engine.level_history')
for name in ['level_structure','level_discovery','level_selection','level_evidence_strength',
             'independent_mirror_certificate','mirror_group_admission','level_history']:
    bind(BASE/f'candidate_clock/engine/{name}.py')


def probe(bars,p,atrs,price,first,last):
    if not 0<=first<last<len(bars):return {'passed':False,'refusal':'witness_not_closed'}
    prefix=bars[:last+1];pp=certificate.closed_params(p,last+1)
    own=g.level_profile(prefix,price,first,'L',certificate.own_geometry_params(pp),atrs[:last+1])
    ordinary,_=certificate._ordinary(own)
    pair=[e for e in ordinary if e['kind']=='L' and e['index'] in (first,last)]
    if {e['index'] for e in pair}!={first,last}:return {'passed':False,'refusal':'own_pair_not_ordinary'}
    chop=s.interaction_chopping(prefix,price,own['events'],atrs[:last+1],d.DiscoveryParams())
    contexts=s.stopping_contexts(prefix,price,own['events'],d.DiscoveryParams(),chop['runs'],origin_index=first)
    group=evidence.separated_stopping_group(pair,contexts,price,p.precision_atr,chop['runs'],bars=prefix,events=own['events'])
    if not group:return {'passed':False,'refusal':'existing_group_not_proved'}
    sources=[]
    for event in pair:
        owners,reason=certificate._foreign_sources(prefix,event['index'],price,'L',pp,atrs[:last+1],g)
        if reason:return {'passed':False,'refusal':reason}
        sources=union([*sources,*owners])
    scoped=scope.scoped_contacts_params(p,pair,sources,price,bars)
    current=g.level_profile(bars,price,first,'L',scoped,atrs)
    native,_=certificate._ordinary(current)
    if not all(any(e['index']==i and e['kind']=='L' for e in native) for i in (first,last)):
        return {'passed':False,'refusal':'current_additional_owner_or_own_role'}
    current_chop=s.interaction_chopping(bars,price,current['events'],atrs,d.DiscoveryParams())
    current_context=s.stopping_contexts(bars,price,current['events'],d.DiscoveryParams(),current_chop['runs'],origin_index=first)
    current_pair=[e for e in native if e['index'] in (first,last) and e['kind']=='L']
    current_group=evidence.separated_stopping_group(current_pair,current_context,price,p.precision_atr,
        current_chop['runs'],bars=bars,events=current['events'])
    episodes=s.ordinary_departures(bars,price,current['events'],d.DiscoveryParams(),contexts=current_context)
    return {'passed':current_group is not None,'refusal':None if current_group else 'current_stopping_group_missing',
        'price':price,'pair':pair,'prefix_group':group,'current_group':current_group,
        'known_index':group['known_index'],'known_at_ms':bars[group['known_index']].open_time+DAY,
        'foreign_sources':sources,'source_count':len(sources),
        'scoped_current_profile':current,'native_ordinary_reaction_episodes':episodes,
        'pair_stopping_contexts':[{'index':e['index'],'kind':'L',**current_context[e['index'],'L']} for e in current_pair],
        'native_whole_selector_called':False,'historical_working_availability_claimed':False}


def main():
    data=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    raw=read(BASE/'clock_experiment/result/preselection.json')
    snap=read(BASE/'clock_experiment/result/snapshot.json')
    pn=read(BASE/'clock_experiment/result/historical_PN_context.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    prefs=read(T/'author_mar2_noise_20261023/source_preferences_v32.json')
    feedback=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
    journal=[json.loads(x) for x in feedback.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    # These are the requested audit identities, not detector admission conditions.
    row=next(x for x in raw if x['price']==62810.0)
    first=row['bsu_index'];offset=data['global_offset'];bars=[d.Bar(**x) for x in data['bars']]
    last=next(i for i,b in enumerate(bars) if b.low==62810.5)
    p=g.StructureParams(**data['structure_params']);atrs=data['atrs']
    before=next(x for x in snap['selection_audit'] if x['price']==row['price'])
    local=probe(bars,p,atrs,row['price'],first,last)
    alias=probe(bars,p,atrs,bars[last].low,first,last)
    full=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market if x['open_time_ms']+DAY<=snap['as_of_ms']]
    rebased=h.rebase_bar_indices(asdict(p),offset);fr=pn['full_history_resolution']
    rebased['automatic_origin_events']=union([*rebased['automatic_origin_events'],*fr['events']])
    rebased['automatic_origin_exclusions']=union([*rebased['automatic_origin_exclusions'],*fr['constraints']])
    rebased['independent_confirmed_PN_origins']=union([*rebased['independent_confirmed_PN_origins'],*fr['retained_origins']])
    fp=g.StructureParams(**rebased);fa=g.atr_series(full,p.atr_period)
    complete=probe(full,fp,fa,row['price'],first+offset,last+offset)
    source=local['foreign_sources'][0]
    original_event=next(e for e in row['structure']['events'] if e['index']==last and e['kind']=='L')
    actual=next(e for e in local['scoped_current_profile']['events'] if e['index']==last and e['kind']=='L')
    exact_labels={str(price):[{'id':x['id'],'target':x['target'],'source':x.get('author_source'),
        'text':x.get('author_text',{}).get('saved_wording')} for x in registry if x.get('target',{}).get('price')==price]
        for price in (62810.0,62810.5,63232.7,62846.8)}
    manual=replace(p,excluded_contacts=(*p.excluded_contacts,(bars[last].open_time,'L',bars[last].low)))
    orphan=replace(p,automatic_origin_events=tuple(e for e in p.automatic_origin_events if e!=source))
    unsupported=deepcopy(source);unsupported['role']='false_breakout_two_bar'
    lp2=replace(p,automatic_origin_events=tuple(unsupported if e==source else e for e in p.automatic_origin_events))
    future=deepcopy(source);future['known_index']=last+1;future['known_at_ms']=bars[last+1].open_time+DAY
    extra=replace(p,automatic_origin_events=(*p.automatic_origin_events,future))
    tests={'own_pair_passes_local':local['passed'],'same_price_pair_passes_full_retained_context':complete['passed'],
      'alias_is_same_pair_not_new_author_level':alias['passed'] and alias['prefix_group']['indices']==local['prefix_group']['indices'],
      'two_geometries_same_clock':complete['known_at_ms']==local['known_at_ms'],
      'no_PN_origin_required':not g.paranormal_bar(bars,first,atrs[first]),
      'own_Aug13_not_piercing':not g.wick_is_piercing(bars,last,row['price'],'L',atrs[last],p,atrs),
      'foreign_Aug13_is_LP1':source['role']=='false_breakout' and g.separated_prebar(bars,last,source['origin_price']),
      'foreign_parent_known_before_contact':source['origin_known_index']<last and source['origin_known_at_ms']<=bars[last].open_time,
      'native_old_exception_requires_missing_PN':g.independent_foreign_confirmation(bars,row['price'],source,p,atrs) is None,
      'foreign_role_has_not_been_deleted_from_input':source in p.automatic_origin_events and source in row['structure']['automatic_origin_events'] if 'automatic_origin_events' in row['structure'] else source in p.automatic_origin_events,
      'preclose_witness_refused':not probe(bars[:last],certificate.closed_params(p,last),atrs[:last],row['price'],first,last)['passed'],
      'manual_constraint_refused':not probe(bars,manual,atrs,row['price'],first,last)['passed'],
      'orphan_constraint_refused':not probe(bars,orphan,atrs,row['price'],first,last)['passed'],
      'unsupported_foreign_LP2_refused':not probe(bars,lp2,atrs,row['price'],first,last)['passed'],
      'additional_current_future_owner_retained':not probe(bars,extra,atrs,row['price'],first,last)['passed'],
      'no_exact_author_label_for_two_quotes':not exact_labels['62810.0'] and not exact_labels['62810.5'],
      'all701_closed_same_asof':len(full)==701 and fr['as_of_ms']==full[-1].open_time+DAY<=snap['as_of_ms']}
    sep=read(T/'foreign_contact_scope_20261014/author_instruction.json')
    accumulation=read(T/'author_channel_accumulation_20261022/author_reply.json')
    continuation=read(T/'weak_68839_continuation_20261020/author_reply.json')
    for path in [T/'mirror_native_integration_20261023/author_independent_foundations.json',
                 T/'separated_holding_rule_20261022/author_reply.json',
                 T/'author_71805_mirror_20261023/author_reply.json']:
        bind(path)
    primary=[]
    for relative,start,end,meaning in [
      ('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md',635,711,'Two hits establish limit type; gaps/rebounds remain limit evidence, but precision/count/proximity affect strength.'),
      ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0003.md',97,139,'Separated near-price hits and rebounds may show holding; not a universal numerical tolerance.'),
      ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,95,'Additional same-line contacts strengthen different foundation types; PN is an example, not a universal prerequisite.'),
      ('06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',471,503,'Historical origin, subsequent confirmation and actual reaction have distinct roles. Current author allows formations without one unique strong bar.')]:
        path=bind(ROOT/'knowledge/catalog/lectures'/relative)
        primary.append({'path':path.relative_to(ROOT).as_posix(),'line_start':start,'line_end':end,'meaning':meaning})
    dates=[first,source['origin_index'],source['origin_known_index'],last-2,last-1,last,last+1,last+2]
    observations={'local_probe':local,'alias_probe':alias,'full_history_probe':complete,
        'native_before':row,'native_before_selection':before,
        'OHLC':[{'global_index':i+offset,'local_index':i,'date':g.time_of(bars[i]),
            'OHLC':asdict(bars[i]),'prior_author_ATR':atrs[i]} for i in sorted(set(dates))]}
    (OUT/'evidence.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    bind(OUT/'evidence.json');bind(Path(__file__))
    report={'all_checks_passed':all(tests.values()),'checks':tests,'source_hashes':HASHES,
      'scope':'read_only_contact_provenance_and_closed_prefix_review_not_selection_replay',
      'findings':{'existing_quote':row['price'],'technical_origin_global':first+offset,'late_contact_global':last+offset,
        'actual_gap':bars[last].low-row['price'],'actual_gap_percent':100*(bars[last].low-row['price'])/row['price'],
        'gap_is_underreach_not_piercing':True,'native_masked_role':original_event['role'],'own_scoped_role':actual['role'],
        'own_contact_known_at_ms':local['known_at_ms'],'group_formation_known_index_global':local['known_index']+offset,
        'foreign_parent':{'price':source['origin_price'],'kind':source.get('origin_kind'),
            'global_index':source['origin_index']+offset,'known_index_global':source['origin_known_index']+offset},
        'current_all_owner_count':local['source_count'],'full_all_owner_count':complete['source_count'],
        'before_reasons':before['reasons'],'before_score':before['strength_score'],
        'scoped_native_episode_count':len(local['native_ordinary_reaction_episodes']),
        'scoped_native_episodes_global':h.rebase_bar_indices(local['native_ordinary_reaction_episodes'],offset),
        'next_bar_own_roles':[{'index':e['index']+offset,'kind':e['kind'],'role':e['role'],'confirms_level':e['confirms_level']}
            for e in local['scoped_current_profile']['events'] if e['index'] in (last+1,last+2)]},
      'code_gap':{'path':(BASE/'candidate_clock/engine/level_structure.py').relative_to(ROOT).as_posix(),
        'line_start':149,'line_end':218,
        'explanation':'The existing foreign LP1 exception loops over exact preknown PN foundations. The June12 non-PN quote cannot use it, although its August13 wick is independently ordinary and the separated same-side pair reproduces on the closed prefix. Later-contact restoration in mirror_group_admission is restricted to a proved mirror certificate, not an existing non-PN limit candidate.'},
      'exact_author_labels':exact_labels,
      'label_scan_scope':{'registry_records':len(registry),'journal_rows':len(journal),'preference_file':str(T/'author_mar2_noise_20261023/source_preferences_v32.json'),
        'no_top_price_journal_label':[price for price in (62810.0,62810.5,63232.7) if not any(x.get('price')==price for x in journal)],
        'nearby_negative_not_transferred':'J154/J217/J225 andS0090 concern62846.8 High10Jun, not these two lows. Existing price participation inside that older rejected profile is not an author origin assignment.'},
      'direct_source_control':{'path':str(T/'foreign_contact_scope_20261014/author_instruction.json'),
        'quote':sep['exact_user_answer'],'scope':'Sep18 contact117884 confirms117896.7 despiteforeignLP; a valid own contact and an LP relative to another line are distinct roles. This does not approve62810 working selection.'},
      'known_later_movement_context':{
        'channel_reply':{'path':str(T/'author_channel_accumulation_20261022/author_reply.json'),'verbatim':accumulation['verbatim']},
        'continuation_reply':{'path':str(T/'weak_68839_continuation_20261020/author_reply.json'),'verbatim':continuation['verbatim']},
        'scope':'The restored Aug13 contact starts a native Aug13–21 episode of13.92058ATR. It extends into already described accumulation/continuous growth; this diagnostic is not proof that the whole move belongs to62810. The other price decisions are not transferred.',
        'working_strength_validated':False,'own_LP_Aug14_positive_step':False},
      'primary_contexts':primary,
      'proposal':{'admission_only':'For an already existing raw quote, allow a typed independently proved same-side ordinary contact/group with closed-prefix proof and all current owner checks; keep original foreign LP on its parent.',
        'avoid_alias':'Use existing62810 coordinate rather than manufacture62810.5 as a new author level. Both coordinates describe the same observed pair.',
        'no_scoring_promise':'Keep ownLP/chop and later ordinary reaction/path guards. The13.92058ATR diagnostic after restoring the contact is an unresolved attribution risk, not permission to credit the entire movement. No automatic working keep or scalarLP bonus follows from this contact correction.',
        'native_engine_edited':False,'selector_executed':False},
      'question_needed_now':False,
      'question_reason':'The own-contact/foreign-role distinction and separated-group rule are already answered. Correcting or auditing that role needs no repeated question; exact working quality remains unlabelled and may be reviewed only if a later isolated change actually selects this line.',
      'limitations':['No earliest historical full-engine availability claim; proof is reconstructed for this specified quote on closed prefixes.',
        'Full saved PN ledger is retained but does not cover every foundation type.',
        'Per-profile episodes are diagnostic native reactions without a whole-selection replay or new attribution search.',
        'The same-side group is geometric evidence, not a proof of a profitable trade or a globally preferred working level.',
        'Exact label absence is scoped to the385 registry/246 journal and activev32 review, not every possible unindexed author conversation.']}
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':tests,'all_checks_passed':report['all_checks_passed'],'findings':report['findings']},ensure_ascii=False))


if __name__=='__main__':main()
