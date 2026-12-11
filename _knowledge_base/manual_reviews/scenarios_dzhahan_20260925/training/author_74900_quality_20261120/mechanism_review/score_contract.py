"""Reproduce two active scores and roundness from the actual existing AST.

This is a research contract, not a new scoring or round-number implementation.
No market discovery, PN replay, or runtime files are written.
"""
import ast
from copy import deepcopy
import hashlib
import json
from math import floor, log10, isclose
from pathlib import Path
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'held_PN_catalog_20261030'
ENGINE = BASE / 'candidate/engine'
HASHES = {}


def read(path, json_data=False):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    text = data.decode('utf-8-sig')
    return json.loads(text) if json_data else text


def function(namespace, tree, name):
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), '<existing-native-function>', 'exec'), namespace)
    return namespace[name]


def flatten_add(node):
    return flatten_add(node.left) + flatten_add(node.right) if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) else [node]


def evaluate(node, env):
    return eval(compile(ast.Expression(node), '<existing-native-score>', 'eval'), {}, env)


def main():
    structure = ast.parse(read(ENGINE / 'level_structure.py'))
    discovery = ast.parse(read(ENGINE / 'level_discovery.py'))
    selection = ast.parse(read(ENGINE / 'level_selection.py'))
    env = dict(floor=floor, log10=log10, isclose=isclose)
    function(env, structure, 'exact_price')
    round_context = function(env, structure, 'round_price_context')
    near_round = function(env, discovery, 'near_round_number')
    legacy_step = function(env, discovery, 'round_number_step')
    expr = next(n.value for n in ast.walk(selection) if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'score' for t in n.targets)
        and {'quality', 'confluence'} <= {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name)})
    terms = flatten_add(expr)
    round_term = next(n for n in terms if 'round_price_context' in ast.unparse(n))
    params_class = next(n for n in discovery.body if isinstance(n, ast.ClassDef) and n.name == 'DiscoveryParams')
    penalty = next(ast.literal_eval(n.value) for n in params_class.body
        if isinstance(n, ast.AnnAssign) and n.target.id == 'working_interaction_chop_penalty')
    raw = read(BASE / 'result/preselection.json', True)
    snapshot = read(BASE / 'result/snapshot.json', True)
    checks, cases = {}, []
    for price in (74900., 76053.9):
        row = next(x for x in raw if x['price'] == price)
        audit = next(x for x in snapshot['selection_audit'] if x['price'] == price)
        profile = row['structure']
        context = dict(quality=sorted((x['best']['quality'] for x in audit['reaction_episodes']), reverse=True),
            episodes=audit['reaction_episodes'], profile=profile, inflection=audit['confirmed_inflection'],
            level=SimpleNamespace(higher_timeframe_confirmed=row['higher_timeframe_confirmed']),
            evidence=audit['origin_evidence'], confluence=audit['type_confluence'])
        components = [dict(expression=ast.unparse(n), value=evaluate(n, context)) for n in terms]
        chop_penalty = penalty * audit['interaction_chopping']['fraction']
        reproduced = max(0., sum(x['value'] for x in components) - chop_penalty)
        round_contribution = evaluate(round_term, context)
        changed_profile = deepcopy(profile)
        changed_profile['round_price_context'] = False
        without_round = max(0., evaluate(expr, dict(context, profile=changed_profile)) - chop_penalty)
        checks[f'{price}_working_score_reproduced'] = isclose(reproduced, audit['strength_score'], rel_tol=1e-12)
        checks[f'{price}_native_round_feature_matches_profile'] = round_context(price) is profile['round_price_context']
        checks[f'{price}_default_discovery_uses_same_round_feature'] = near_round(price, 0.) is profile['round_price_context']
        checks[f'{price}_round_contribution_once'] = isclose(reproduced - without_round, round_contribution, abs_tol=1e-12)
        checks[f'{price}_no_channel_multiplier_for_this_case'] = audit.get('channel_context') is None
        cases.append(dict(price=price, working_score=audit['strength_score'], reproduced_score=reproduced,
            structural_score=profile['strength_score'], structural_score_not_added_to_working=True,
            round_price_context=profile['round_price_context'], round_number_tag='round_number' in row['basis_tags'],
            existing_round_working_contribution=round_contribution,
            existing_round_expression=ast.unparse(round_term),
            score_without_round_same_other_evidence=without_round,
            existing_default_roundness_method='three_significant_decimal_places_scale_heuristic',
            legacy_unused_round_number_step=legacy_step(price),
            components=components, interaction_chop_penalty=chop_penalty,
            native_reaction_episodes=audit['reaction_episodes'],
            native_origin_evidence=audit['origin_evidence'],
            native_stopping_contacts=audit['stopping_contacts'],
            decision=audit['decision'], reasons=audit['reasons'],
            raw_basis_tags=row['basis_tags'], confirmed_inflection=audit['confirmed_inflection'],
            precise_contact_count=profile['precise_contact_count'], exact_contact_count=profile['exact_price_contact_count']))
    checks['74900_already_round'] = round_context(74900.) is True
    checks['76053_9_not_round_under_existing_producer'] = round_context(76053.9) is False
    checks['nearby_quote_not_snapped'] = round_context(74900.1) is False
    checks['explicit_nondefault_step_not_silently_used'] = near_round(74900., 1000.) is False and near_round(74900., 0.) is True
    # The second .5 lives in a distinct structural score. The working expression
    # does not add structural strength_score, so there is no double credit.
    checks['working_formula_does_not_add_structural_score'] = not any(
        isinstance(n, ast.Constant) and n.value == 'strength_score' for n in ast.walk(expr))
    checks['existing_round_feature_is_boolean_not_new_formation'] = all(type(round_context(p)) is bool for p in (74900.,76053.9))
    checks['stronger_relation_already_correct'] = cases[0]['working_score'] > cases[1]['working_score']
    read(Path(__file__))
    result = dict(schema='active_native_round_and_strength_contract_v1',
        all_checks_passed=all(checks.values()), checks=checks, source_hashes=HASHES, cases=cases,
        no_runtime_or_candidate_changes=True, new_round_step=False, new_bonus=False, full_market_replay=False,
        limitation='Current code heuristics are reproduced, not declared universal author roundness rules. The source adds a positive qualitative round label for74900; its pre-existing numeric weight is not newly authorized or recalibrated.',
        recommendation='Keep the existing round producer and its single working contribution. Add this regression contract before any comparison/attribution change; do not add another round bonus to repair an unrelated causal decision.')
    (OUT / 'score_contract.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'], checks=len(checks),
        failed=[k for k,v in checks.items() if not v], scores=[(x['price'],x['reproduced_score'],x['existing_round_working_contribution']) for x in cases])))
    return 0 if result['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
