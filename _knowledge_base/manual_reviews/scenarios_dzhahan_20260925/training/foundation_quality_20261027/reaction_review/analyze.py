"""Nonmutating diagnostic: preserve prior closed own-LP reaction exclusions.

No selector/PN replay, engine mutation, or new numerical criterion.
"""
import ast
from copy import deepcopy
from datetime import datetime,timezone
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
BASE=T/'full_contact_context_20261026'
HASHES={}
DAY=86400000
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def save(name,x):(OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def own(e,price):
    return all(v==price for v in (e.get('origin_price'),e.get('protected_origin_price')) if v is not None)
def thin(e):
    return {k:e[k] for k in ['index','indices','known_index','known_at_ms','kind','price','role','origin_price','protected_origin_price','entry_context_only','confirms_level'] if k in e}

def main():
    inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    raw=read(BASE/'result/preselection.json');snap=read(BASE/'result/snapshot.json')
    old=read(T/'author_62810_accumulation_20261026/reaction_scope_review/review.json')
    scoped=read(T/'limit_group_quality_20261023/contact_62810/evidence.json')['local_probe']
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    package='_preserved_closed_LP_diagnostic'
    spec=importlib.util.spec_from_file_location(package,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
    m=importlib.util.module_from_spec(spec);sys.modules[package]=m;spec.loader.exec_module(m)
    mods={n:importlib.import_module(package+'.engine.'+n) for n in ['level_discovery','level_structure','level_selection','level_history','independent_mirror_certificate']}
    proposal_spec=importlib.util.spec_from_file_location(package+'.engine._termination_proposal',bind(OUT/'termination_proposal.py'))
    proposal=importlib.util.module_from_spec(proposal_spec);proposal_spec.loader.exec_module(proposal)
    d,g,s,h,c=(mods[k] for k in ['level_discovery','level_structure','level_selection','level_history','independent_mirror_certificate'])
    bars=[d.Bar(**x) for x in inputs['bars']];atrs=inputs['atrs'];offset=inputs['global_offset'];p=d.DiscoveryParams()
    gp=g.StructureParams(**inputs['structure_params']);ownparams=c.own_geometry_params(gp)
    source=bind(Path(s.__file__)).read_text(encoding='utf-8-sig');tree=ast.parse(source)
    fn=deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ordinary_departures'))
    # Add separate reaction exclusions to existing entry pattern accounting.
    # Actual ordinary contacts, roles, contexts, thresholds and loops are intact.
    at=next(i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='result' for t in n.targets))
    fn.body[at:at]=ast.parse("for _pattern in _historical_patterns:\n    forbidden.update(_pattern)\n    if _pattern not in patterns:\n        patterns.append(_pattern)").body
    ns=dict(s.__dict__,_historical_patterns=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<historical-own-LP-only>','exec'),ns)
    mask_trial=ns['ordinary_departures']
    terminal_fn=deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ordinary_departures'))
    loop=next(n for n in ast.walk(terminal_fn) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='i')
    # Preserve only an already causal termination witness. Do not reclassify
    # chop as an entry pattern or remove displacement of a solitary old LP.
    loop.body[:0]=ast.parse("""if _termination_at(_witnesses, patterns, event['index'], i, context, pattern_known_indices=_pattern_known_indices) is not None:
    break
""").body
    terminal_ns=dict(s.__dict__,_witnesses=[],_termination_at=proposal.prior_entry_termination_at)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[terminal_fn],type_ignores=[])),'<preserve-prior-terminal-only>','exec'),terminal_ns)
    trial=terminal_ns['ordinary_departures']
    cache={}
    def history_for(price,profile,bs):
        result=[]
        for e in profile.get('events',[]):
            i=e['index'];known=e.get('known_index')
            if e.get('role')!='chop' or not own(e,price) or type(known) is not int or not i<known<len(bs):continue
            if e.get('known_at_ms',bs[known].open_time+DAY)!=bs[known].open_time+DAY:continue
            key=(price,i,e['kind'])
            if key not in cache:
                prefix=bs[:i+1]
                events=g.level_events(prefix,price,c.closed_params(ownparams,i+1),atrs[:i+1])
                match=next((x for x in events if x['index']==i and x['kind']==e['kind'] and x.get('role')=='false_breakout'
                            and x.get('entry_context_only') is True and x.get('known_index')==i and x.get('indices')==[i] and own(x,price)),None)
                cache[key]=None if match is None else dict(index=i,kind=e['kind'],historical_role='false_breakout',historical_known_index=i,
                    historical_known_at_ms=bs[i].open_time+DAY,current_role='chop',current_known_index=known,
                    current_known_at_ms=bs[known].open_time+DAY,prefix_closed_count=i+1,prefix_event=thin(match),current_event=thin(e))
            if cache[key] is not None:result.append(cache[key])
        return result
    by={x['price']:x for x in raw};aud={x['price']:x for x in snap['selection_audit']}
    prices=sorted({x['price'] for x in old['24_interaction_intersections']}|{62810.,64250.,65666.,67679.,65770.,94000.,100688.,59081.4,90025.,117896.7})
    examples=[];witness_checks=[]
    for price in prices:
        profile=by[price]['structure'];row=aud[price]
        ctx={(e['index']-offset,e['kind']):h.rebase_bar_indices({k:v for k,v in e.items() if k not in ['index','kind']},-offset) for e in row['stopping_contacts']}
        minimum=1.5 if profile.get('clean_limit_group') or profile.get('reinforced_round_origin') else p.working_min_reaction_atr
        before=s.ordinary_departures(bars,price,profile.get('events',[]),p,minimum,contexts=ctx)
        expected=h.rebase_bar_indices(row['reaction_episodes'],-offset)
        history=history_for(price,profile,bars)
        ns['_historical_patterns']=[{x['index']} for x in history]
        terminal_ns['_witnesses']=proposal.prior_closed_own_lp_witnesses(bars,price,profile.get('events',[]))
        terminal_ns['_pattern_known_indices']=[e.get('known_index') for e in profile.get('events',[]) if e.get('entry_context_only')]
        witness_checks.append({(x['index'],x['kind']) for x in history}=={(x['index'],x['kind']) for x in terminal_ns['_witnesses']})
        after=trial(bars,price,profile.get('events',[]),p,minimum,contexts=ctx)
        mask_after=mask_trial(bars,price,profile.get('events',[]),p,minimum,contexts=ctx)
        examples.append(dict(price=price,current_decision=row['decision'],reasons=row.get('reasons'),baseline_reproduced=before==expected,
            changed=before!=after,before=h.rebase_bar_indices(before,offset),after=h.rebase_bar_indices(after,offset),mask_variant_after=h.rebase_bar_indices(mask_after,offset),
            historical_exclusions=h.rebase_bar_indices(history,offset),fixture='active_native_profile'))
    profile=scoped['scoped_current_profile']
    chop=s.interaction_chopping(bars,62810.,profile['events'],atrs,p)
    ctx=s.stopping_contexts(bars,62810.,profile['events'],p,chop['runs'],origin_index=446)
    before=s.ordinary_departures(bars,62810.,profile['events'],p,contexts=ctx)
    history=history_for(62810.,profile,bars);ns['_historical_patterns']=[{x['index']} for x in history]
    terminal_ns['_witnesses']=proposal.prior_closed_own_lp_witnesses(bars,62810.,profile['events'])
    terminal_ns['_pattern_known_indices']=[e.get('known_index') for e in profile['events'] if e.get('entry_context_only')]
    witness_checks.append({(x['index'],x['kind']) for x in history}=={(x['index'],x['kind']) for x in terminal_ns['_witnesses']})
    after=trial(bars,62810.,profile['events'],p,contexts=ctx)
    examples.append(dict(price=62810.,current_decision='diagnostic_restored_own_contact_not_active',baseline_reproduced=before==scoped['native_ordinary_reaction_episodes'],
        changed=before!=after,before=h.rebase_bar_indices(before,offset),after=h.rebase_bar_indices(after,offset),historical_exclusions=h.rebase_bar_indices(history,offset),fixture='frozen_scoped_62810'))
    prefix=[]
    for end in range(508,517):
        bs=bars[:end+1]
        prof=g.level_profile(bs,62810.,446,'L',c.closed_params(ownparams,end+1),atrs[:end+1])
        chop=s.interaction_chopping(bs,62810.,prof['events'],atrs[:end+1],p)
        contexts=s.stopping_contexts(bs,62810.,prof['events'],p,chop['runs'],origin_index=446)
        history=history_for(62810.,prof,bs);ns['_historical_patterns']=[{x['index']} for x in history]
        terminal_ns['_witnesses']=proposal.prior_closed_own_lp_witnesses(bs,62810.,prof['events'])
        terminal_ns['_pattern_known_indices']=[e.get('known_index') for e in prof['events'] if e.get('entry_context_only')]
        witness_checks.append({(x['index'],x['kind']) for x in history}=={(x['index'],x['kind']) for x in terminal_ns['_witnesses']})
        before=s.ordinary_departures(bs,62810.,prof['events'],p,contexts=contexts)
        after=trial(bs,62810.,prof['events'],p,contexts=contexts)
        pick=lambda es:[e for e in es if e['index']<=508<=e['end_index']]
        prefix.append(dict(end_global=end+offset,closed_at_ms=bars[end].open_time+DAY,
            date=datetime.fromtimestamp(bars[end].open_time/1000,timezone.utc).date().isoformat(),
            own_roles=h.rebase_bar_indices([thin(e) for e in prof['events'] if e['index']>=508],offset),
            historical_exclusions=h.rebase_bar_indices(history,offset),before=h.rebase_bar_indices(pick(before),offset),after=h.rebase_bar_indices(pick(after),offset)))
    for mod in mods.values():bind(Path(mod.__file__))
    for f in ['level_evidence_strength.py','reaction_credit_context.py','continuation_context.py','independent_limit_clock.py']:bind(BASE/'candidate/engine'/f)
    bind(Path(__file__))
    checks=dict(all_saved_native_controls_reproduced=all(x['baseline_reproduced'] for x in examples),
        native_single_bar_conditions_match_closed_prefix_detector_for_all41_fixtures=all(witness_checks) and len(witness_checks)==41,
        scoped62810_old_episode_removed=bool(examples[-1]['before']) and not examples[-1]['after'],
        no_Aug13_episode_reappears_after_LP_to_chop=all(not x['after'] for x in prefix),
        all_historical_exclusion_clocks_closed=all(x['historical_known_at_ms']<=row['closed_at_ms'] and x['current_known_at_ms']<=row['closed_at_ms'] for row in prefix for x in row['historical_exclusions']),
        physical59081_reaction_preserved=next(x for x in examples if x['price']==59081.4)['before']==next(x for x in examples if x['price']==59081.4)['after'])
    report=dict(schema='closed_own_LP_reclassification_reaction_diagnostic_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        example_count=len(examples),changed_prices=sorted({x['price'] for x in examples if x['changed']}),examples=examples,closed_prefix62810=prefix,
        hypothesis='Preserve prior closed repeated-entry TERMINATION of the same ordinary contact when an own single-LP later becomes chop. Retain historical own-LP identity only for the existing repeated-pattern termination test, not general positive-displacement masking.',
        no_native_code_edits=True,no_selector_or_PN_replay=True,working_selection_effect_unproven=True,no_activation_recommended_from_episode_metric_alone=True)
    save('diagnostic.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks,examples=len(examples),changed=[dict(price=x['price'],fixture=x['fixture'],before=[(y['best']['index'],y['best']['distance_atr']) for y in x['before']],after=[(y['best']['index'],y['best']['distance_atr']) for y in x['after']]) for x in examples if x['changed']]),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
