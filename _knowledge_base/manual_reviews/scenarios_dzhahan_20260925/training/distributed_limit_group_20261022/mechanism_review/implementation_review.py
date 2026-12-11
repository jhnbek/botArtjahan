"""Pure witness controls and static integration review; no heavy replay."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
NEW = OUT.parent
T = NEW.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'native_breakout_attribution_20261021'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8'))


def main():
    helper_path = NEW / 'candidate/engine/origin_salience.py'
    selector_path = NEW / 'candidate/engine/level_selection.py'
    spec = importlib.util.spec_from_file_location('_distributed_implementation', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    snapshot = read(BASE / 'result/snapshot.json')
    raw = {r['price']:r for r in read(BASE / 'result/preselection.json')}
    audit = {r['price']:r for r in snapshot['selection_audit']}
    count = snapshot['closed_D1_count']
    fixtures = {}
    for price in (67307.3,88539.9,83774.3,64137.1,117896.7,97963.2,107432.6,90025.0,114710.0):
        row, source = audit[price], raw[price]
        off = row['bsu_index'] - source['bsu_index']
        events = deepcopy(source['structure'].get('events',[]))
        for event in events:
            for key in ('index','known_index'):
                if type(event.get(key)) is int: event[key] += off
            if 'indices' in event: event['indices'] = [i+off for i in event['indices']]
        fixtures[price] = [deepcopy(row['origin_evidence']),
            {(c['index'],c['kind']):deepcopy(c) for c in row['stopping_contacts']},
            events,deepcopy(row['reaction_episodes']),count]
    before = deepcopy(fixtures)
    fn = helper.reinforced_own_mirror
    proof = fn(*fixtures[67307.3])
    checks = {
        'actual67307_proof_own473_mirror485_opposite601_known611': bool(proof and
            (proof['origin_index'],proof['mirror_known_index'],proof['confirmation_index'],proof['known_index'])==(473,485,601,611)),
        'actual88539_83774_64137_no_new_proof': all(fn(*fixtures[p]) is None for p in (88539.9,83774.3,64137.1)),
        'actual67307_pre_joint_known_cutoff_refused': fn(*[*fixtures[67307.3][:-1],611]) is None,
        'actual67307_joint_known_closed_cutoff_accepted': fn(*[*fixtures[67307.3][:-1],612]) is not None,
    }
    base = fixtures[67307.3]
    def negative(name, change):
        args = deepcopy(base); change(args)
        checks[name] = fn(*args) is None
    def mirror_change(**kw):
        return lambda a:a[0]['own_mirror_witness'].update(kw)
    negative('future_mirror_known_refused',mirror_change(known_index=count))
    negative('negative_origin_refused',mirror_change(origin_index=-1))
    negative('malformed_bool_origin_refused',mirror_change(origin_index=True))
    negative('mirror_known_before_origin_refused',mirror_change(known_index=472))
    negative('wrong_origin_kind_refused',mirror_change(origin_kind='H'))
    negative('wrong_exact_origin_price_refused',mirror_change(price=67307.4))
    negative('nonparticipant_mirror_refused',mirror_change(origin_is_participant=False))
    negative('unverified_prefix_refused',mirror_change(fresh_prefix_validated=False))
    negative('empty_mirror_contacts_refused',mirror_change(contacts=[]))
    negative('one_side_only_mirror_contacts_refused',lambda a:[c.update(kind='L') for c in a[0]['own_mirror_witness']['contacts']])
    negative('missing_current_mirror_participant_refused',lambda a:a[0]['own_mirror_witness']['contacts'][1].update(index=486))
    negative('missing_own_context_refused',lambda a:a[1].pop((473,'L')))
    negative('own_no_stop_basis_refused',lambda a:a[1][473,'L'].update(basis=None))
    negative('own_formation_chop_refused',lambda a:a[1][473,'L'].update(formation_chop=[{'indices':[471,472]}]))
    negative('own_continuation_refused',lambda a:a[1][473,'L'].update(continuation_context={'prior_index':472}))
    negative('future_own_context_refused',lambda a:a[1][473,'L'].update(known_index=count))
    negative('context_known_before_own_bar_refused',lambda a:a[1][473,'L'].update(known_index=472))
    def alter_own(args, **fields):
        next(e for e in args[2] if e['index']==473 and e['kind']=='L').update(fields)
    for role,entry in (('false_breakout',True),('false_breakout_two_bar',True),('chop',False)):
        negative('own_'+role+'_refused',lambda a,r=role,t=entry:alter_own(a,role=r,entry_context_only=t,confirms_level=False))
    negative('future_own_contact_refused',lambda a:alter_own(a,known_index=count))
    negative('wrong_later_reaction_kind_refused',lambda a:a[3][0]['best'].update(kind='L'))
    negative('reaction_not_later_than_origin_refused',lambda a:a[3][0]['best'].update(index=473))
    negative('future_reaction_known_refused',lambda a:a[3][0]['best'].update(known_index=count))
    negative('reaction_known_before_contact_refused',lambda a:a[3][0]['best'].update(known_index=600))
    negative('reaction_without_ordinary_context_refused',lambda a:a[1].pop((601,'H')))
    negative('opposite_confirmation_chop_refused',lambda a:a[1][601,'H'].update(formation_chop=[{'indices':[600,601]}]))
    reflected=deepcopy(base)
    swap=lambda k:'H' if k=='L' else 'L'
    w=reflected[0]['own_mirror_witness'];w['origin_kind']=swap(w['origin_kind'])
    for contact in w['contacts']:contact['kind']=swap(contact['kind'])
    reflected[1]={(i,swap(k)):c for (i,k),c in reflected[1].items()}
    for event in reflected[2]:event['kind']=swap(event['kind'])
    for episode in reflected[3]:episode['best']['kind']=swap(episode['best']['kind'])
    reflected_proof=fn(*reflected)
    checks['H_L_role_reflection_same_known_and_indices']=bool(reflected_proof and
        reflected_proof['known_index']==proof['known_index'] and reflected_proof['confirmation_index']==proof['confirmation_index'])
    checks['salience_witness_protects_only_after_known']=helper.review_origin_salience(
        base[0],False,None,base[1],base[2],count,mirror_salience=proof) is None
    future=deepcopy(proof);future['known_index']=count
    checks['future_supplied_salience_cannot_protect']=helper.review_origin_salience(
        base[0],False,None,base[1],base[2],count,mirror_salience=future) is not None
    for p in (117896.7,97963.2,107432.6,90025.0,114710.0):
        args=fixtures[p];row=audit[p]
        checks[f'existing_independent_route_{p}_preserved']=helper.review_origin_salience(
            args[0],row['confirmed_inflection'],row.get('independent_held_limit_basis'),args[1],args[2],count) is None
    checks['all_real_inputs_immutable']=fixtures==before

    original=ast.parse((BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8'))
    modified=ast.parse(selector_path.read_text(encoding='utf-8'))
    select=next(n for n in modified.body if isinstance(n,ast.FunctionDef) and n.name=='select_working_levels')
    start=next(i for i,n in enumerate(select.body) if isinstance(n,ast.ImportFrom) and n.module=='origin_salience')
    finish=next(i for i in range(start,len(select.body)) if isinstance(select.body[i],ast.Assign) and ast.unparse(select.body[i])=='selected = retained')
    checks['hook_after_all_existing_prunes']=ast.unparse(select.body[start-1]).startswith('selected = prune_nearby_selected_levels(')
    block=select.body[start:finish+1]
    checks['block_iterates_only_previously_selected_levels']=any(isinstance(n,ast.For) and ast.unparse(n.iter)=='selected' for n in block)
    del select.body[start:finish+1]
    checks['all_other_selector_AST_unchanged']=ast.dump(original)==ast.dump(modified)
    # The function is an internal consumer of a verified native mirror, not an external-proof verifier.
    opposite_forbidden=deepcopy(base)
    opposite_forbidden[2].append({'index':473,'indices':[473],'kind':'H','role':'false_breakout','entry_context_only':True,'known_index':473})
    whole_bar_conservative=fn(*opposite_forbidden) is None
    forged_indices=deepcopy(base);forged_indices[0]['own_mirror_witness']['indices']=[-1,count+1]
    trusted_metadata=fn(*forged_indices) is not None

    files=[Path(__file__),helper_path,selector_path,BASE/'candidate/engine/level_selection.py',
           BASE/'result/snapshot.json',BASE/'result/preselection.json',OUT/'review.json',NEW/'author_clarification.json']
    report={'schema':'reinforced_mirror_implementation_review_v1','checks':checks,
        'all_checks_passed':all(checks.values()),'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in files},
        'actual67307_proof':proof,'scope':{'pure_helper_and_AST_only':True,'fullselector_PN_discovery_repeated':False},
        'contracts_and_limits':[
            'Mirror contact provenance/indices/fresh-prefix validation and reaction quality are generated by the existing native producers. This helper validates current roles and clocks; it does not reconstruct OHLC or re-prove the mirror.',
            'The optional mirror_salience argument is supplied only by reinforced_own_mirror immediately above the call, not from an external saved ledger.',
            'Foreign LP/chop vetoes are not relaxed. The new forbidden mask is whole-bar and conservative: opposite-kind entry roles also suppress this supplemental witness.',
            'Joint known time prevents backdating. The witness is a current-asof salience supplement, not an assertion that the ordinary origin was already a working strong level at origin time.',
            'Clean_hold and own-context thresholds remain native engineering rules. This route does not classify a distributed limit group, waive own chop, invent a minimum number of spaced contacts, or add score.',
            'Known user decisions are external validation only. A native witness for another raw origin does not authorize resurrecting that previously rejected candidate.'
        ],
        'contract_probes':{'opposite_kind_same_bar_LP_conservatively_refused':whole_bar_conservative,
            'independently_forged_indices_not_revalidated_under_native_fresh_prefix_flag':trusted_metadata},
        'required_corrections_for_checked_native_contract':[],
        'public_replay_review_pending':True,'research_promotion_allowed':False,'production_promotion_allowed':False}
    verification_path=NEW/'result/verification.json'
    if verification_path.exists():
        verification=read(verification_path)
        report['root_result']={k:verification.get(k) for k in ('all_checks_passed','counts','removed','added','failed_author_constraints','passes_all_author_constraints')}
        report['source_hashes'][verification_path.relative_to(ROOT).as_posix()]=sha(verification_path)
        report['public_replay_review_pending']=False
    (OUT/'implementation_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),
        'failed':[k for k,v in checks.items() if not v],'sha256':sha(OUT/'implementation_review.json')},ensure_ascii=False))


if __name__=='__main__':main()
