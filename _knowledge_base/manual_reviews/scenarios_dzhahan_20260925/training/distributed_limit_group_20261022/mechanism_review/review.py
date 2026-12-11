"""Bounded saved-provenance and pure-contact review; no selector or PN replay."""
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent.parent
BASE = T / 'native_breakout_attribution_20261021'
OLD = T / 'author_origin_salience_20261022'
bindings = {}


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8'))


def main():
    snapshot = read(BASE / 'result/snapshot.json')
    raw = read(BASE / 'result/preselection.json')
    context = read(BASE / 'result/historical_PN_context.json')
    collateral = read(OLD / 'collateral_review/review.json')
    read(OLD / 'author_reply.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    rows = snapshot['selection_audit']
    raw_by_price = {r['price']: r for r in raw}
    bars_json = market['bars'][:snapshot['closed_D1_count']]
    bars = [SimpleNamespace(open_time=b['open_time_ms'], **{k: b[k] for k in ('open', 'high', 'low', 'close')}) for b in bars_json]
    source_files = ('engine/level_structure.py', 'engine/level_selection.py',
                    'engine/level_evidence_strength.py', 'engine/independent_limit_foundation.py')
    code = {}
    for rel in source_files:
        path = bind(BASE / 'candidate' / rel)
        tree = ast.parse(path.read_text(encoding='utf-8'))
        code[rel] = {n.name: [n.lineno, n.end_lineno] for n in tree.body if isinstance(n, ast.FunctionDef)}
    primary = []
    for item in collateral['primary_contexts']:
        path = bind(ROOT / item['path'])
        lo, hi = item['lines']
        lines = path.read_text(encoding='utf-8').splitlines()
        primary.append({'path': item['path'], 'lines': [lo, hi], 'text': '\n'.join(lines[lo-1:hi])})

    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    package = BASE / 'candidate'
    spec = importlib.util.spec_from_file_location('_distributed_scope_native', package / '__init__.py', submodule_search_locations=[str(package)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    geometry = importlib.import_module(spec.name + '.engine.level_structure')
    params = geometry.StructureParams()
    atrs = geometry.atr_series(bars, params.atr_period)
    price = 67307.3  # reviewed subject identity; not a detector condition
    target = raw_by_price[price]
    offset = next(r for r in rows if r['price'] == price)['bsu_index'] - target['bsu_index']
    cases = []
    for i in (482, 483, 516, 517):
        events = [e for e in target['structure']['events'] if e['index'] + offset == i]
        foreign = [e for e in context['full_history_resolution']['events'] if e['index'] == i and e['kind'] == 'L']
        clean = []
        for count in (i + 1, min(i + params.reaction_bars + 1, len(bars))):
            clean.append({'closed_count': count, 'contact': geometry.confirming_contact(
                bars[:count], i, price, 'L', params, atrs[:count])})
        cases.append({'index': i, 'date': bars_json[i]['open_time'][:10],
            'OHLC': {k: bars_json[i][k] for k in ('open', 'high', 'low', 'close')},
            'prior_author_ATR': atrs[i], 'wick_distance': bars[i].low - price,
            'wick_distance_percent': (bars[i].low-price)/price*100,
            'tail_ATR': (min(bars[i].open,bars[i].close)-bars[i].low)/atrs[i],
            'saved_native_events_local_indices': events,
            'foreign_sources': [{k: e.get(k) for k in ('index','kind','role','known_index','known_at_ms',
                'origin_index','origin_kind','origin_price','origin_known_index','origin_known_at_ms',
                'context_source','positive_strength_contribution')} for e in foreign],
            'own_chop_geometry': [r for r in geometry.chopping_runs(bars[:i+2],price,params,atrs[:i+2],max(0,i-3)) if i in r['indices']],
            'foreign_free_contact_geometry_diagnostic': clean})
    breaks = [i for i in range(498,517) if min(bars[i].open,bars[i].close)<price]

    # Parent's proposed alternative: enumerate existing proofs only, no contact recovery.
    mirror_proofs = []
    control_reviews = []
    for row in rows:
        q = raw_by_price[row['price']]
        off = row['bsu_index'] - q['bsu_index']
        e = row['origin_evidence']; witness = e.get('own_mirror_witness')
        kind = q.get('structure', {}).get('kind') or (witness or {}).get('origin_kind')
        own_event = next((v for v in q.get('structure', {}).get('events', [])
            if v['index'] + off == row['bsu_index'] and v['kind'] == kind and v.get('price') == row['price']
            and v.get('confirms_level') and not v.get('entry_context_only') and v.get('role') in ('touch','near_touch')), None)
        own = next((v for v in row['stopping_contacts'] if v['index'] == row['bsu_index'] and v['kind'] == kind), None)
        proof = None
        if (witness and own_event and own and own.get('basis') and not own.get('formation_chop')
                and not own.get('continuation_context') and own['known_index'] < len(bars)
                and witness.get('origin_index') == row['bsu_index'] and witness.get('origin_kind') == kind
                and witness.get('price') == row['price'] and witness.get('fresh_prefix_validated')):
            later = [v['best'] for v in row['reaction_episodes'] if v['best']['index'] > row['bsu_index']
                and v['best'].get('kind') in ('H','L') and v['best']['kind'] != kind
                and max(own['known_index'], witness['known_index']) <= v['best']['known_index'] < len(bars)]
            if later:
                best = min(later,key=lambda v:v['known_index'])
                proof = {'price':row['price'], 'origin_index':row['bsu_index'], 'kind':kind,
                    'own_context_basis':own['basis'], 'own_context_known_index':own['known_index'],
                    'mirror_indices':witness['indices'], 'mirror_known_index':witness['known_index'],
                    'opposite_reaction_index':best['index'], 'opposite_reaction_known_index':best['known_index'],
                    'known_index':max(own['known_index'],witness['known_index'],best['known_index']),
                    'baseline_decision':row['decision'], 'new_score':False, 'distributed_limit_type_claimed':False}
                mirror_proofs.append(proof)
        if row['price'] in (67307.3,64137.1,88539.9,83774.3,117896.7,97963.2):
            control_reviews.append({'price':row['price'], 'own_context':own, 'proposed_mirror_proof':proof,
                'already_confirmed_PN_route':e.get('confirmed_PN_research_route'),
                'already_confirmed_inflection':row['confirmed_inflection']})

    for name in list(sys.modules):
        loaded = getattr(sys.modules[name], '__file__', None)
        if loaded:
            p = Path(loaded).resolve()
            if ROOT in p.parents and p.suffix == '.py':
                bind(p)
    bind(Path(__file__))
    by_index = {c['index']:c for c in cases}
    foreign = [e for c in cases for e in c['foreign_sources']]
    proof67 = next(p for p in mirror_proofs if p['price'] == price)
    checks = {
        'saved598_inputs': len(rows)==len(raw)==598,
        'Feb16_and17_are_own_chop_not_foreign_projection': not by_index[482]['foreign_sources'] and bool(by_index[482]['own_chop_geometry']),
        'four_March_foreign_sources_preknown': len(foreign)==4 and all(e['origin_known_index']==501<e['index']==e['known_index'] for e in foreign),
        'March22_own_wick_within_existing_luft': abs(bars[516].low-price)/price < .0003,
        'March23_fails_close_wick_but_existing_delayed_held_route_possible': by_index[517]['foreign_free_contact_geometry_diagnostic'][0]['contact'] is None and by_index[517]['foreign_free_contact_geometry_diagnostic'][1]['contact']['known_index']==519,
        'March4_to22_not_one_continuously_held_side': breaks==[501,502,503],
        '67307_own_mirror_joint_known611_not_backdated': proof67['known_index']==611 and proof67['origin_index']==473 and proof67['mirror_known_index']==485,
        '88539_83774_64137_do_not_gain_new_mirror_proof': all(v['proposed_mirror_proof'] is None for v in control_reviews if v['price'] in (88539.9,83774.3,64137.1)),
        'bound_sources_unchanged': all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items()),
    }
    report = {'schema':'distributed_limit_source_and_consumer_scope_review_v1','checks':checks,
        'all_checks_passed':all(checks.values()),'source_hashes':bindings,'code_function_lines':code,
        'cases':cases,'body_breaks_between_March4_and22':breaks,'primary_contexts':primary,
        'foreign_scope_proposal': [
            'Do not activate broad foreign relaxation. Feb16/17 own0.03%-piercing and repeated sweep chop must remain; price67307.3 is not an exact author-assigned BSU for the manual region.',
            'For a future exact-line consumer only: reconstruct every automatic constraint owner and require actual parent/event clocks and OHLC. Explicit manual constraints, orphan sources, own LP/LP2/chop and any unsupported owner retain veto.',
            'Remove only verified foreign associations from that candidate consumer, retaining original parent roles in the ledger. Recompute own geometry at closed prefixes, including ownLP2/repeated sweeps; never relabel a foreignLP as globally ordinary.',
            'An independent prior own foundation or a jointly established held proof must precede its use. recovered contact availability=max(native geometry known, source known, complete proof known); no pre-proof score.',
            'March23 is not a close-wick contact at its close. The geometry-only existing held route can become known519; this run removed all foreign context for that diagnostic and does not certify full-context safe recovery.',
        ],
        'group_options_without_new_thresholds': [
            'Reuse existing ordinary held-contact support/clean_hold on a closed prefix. Permit separated days only while every intervening body holds the same side; do not join the brokenMarch4→22 episode.',
            'Describe dispersed ordinary confirmations as a typed group observation with their individual roles and clocks; do not silently declare a clean_limit_group or invent a maximum gap/minimum count.',
            'Prefer the separate existing own-stop plus later opposite ordinary-reaction mirror witness for a bounded salience-preservation trial. It proves current mirror support, not a distributed-limit classification.'
        ],
        'mirror_route_assessment': {'source':'44e0...unit0003:77–91 explicitly permits an earlier ordinary wick becoming a strong mirror after opposite-side confirmation.',
            'engineering_part':'Using the existing stopping_context basis plus an already-qualified later ordinary reaction as a conservative conjunctive witness is testable, not a literal universal author criterion.',
            'requirements':['Exact own origin/price/kind and own ordinary event; no ownLP/chop/continuation/formation-chop waiver.',
                'Existing prefix-validated own mirror with exact identity; later opposite episode is ordinary and already qualifies under unchanged rules.',
                'Use the maximum evidence clock and closed cutoff; no historical backdating, score bonus, raw-origin move, or double-counted reaction.',
                'Keep existing PN/inflection/held proofs independent; this supplemental route must not make PN mandatory for mirrors.'],
            'all_saved_matching_proofs':mirror_proofs,'controls':control_reviews},
        'impact_risks': {'88539':'Own formation chop and no own stopping basis persist. Broad group counting of distant older contacts could incorrectly restore the rejected origin.',
            '83774':'Own context lacks basis; Apr20/Dec1 later episodes alone must not supply a new own foundation. No broad LP/chop relaxation.',
            '117896_Sep18':'Existing independent_foreign_confirmation uses preknown ownPN and ordinary Sep18 wick. Preserve its existing narrow LP1 route; do not turn this case into a foreign-tail veto.',
            '97963':'Existing own confirmed inflection and own ordinary reaction are independent of typed historical mirror metadata. Its Nov13 ordinary-role refusal must not be silently rewritten.'},
        'full_PN_or_selector_or_discovery_run':False,'bounded_native_contact_calls':8,
        'candidate_or_state_modified':False,'research_promotion_allowed':False,'production_promotion_allowed':False}
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),
        'mirror_witness_count':len(mirror_proofs),'working_mirror_witness_prices':[p['price'] for p in mirror_proofs if p['baseline_decision']=='kept'],
        'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))


if __name__=='__main__':
    main()
