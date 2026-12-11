"""Audit rebased proof identities/availability independently of selection."""
from pathlib import Path
import importlib.util, json, runpy
OUT = Path(__file__).resolve().parent; T = OUT.parent
spec = importlib.util.spec_from_file_location('_audit_common', T/'author_88560_group_20261124/common.py')
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
market = c.read(c.MARKET)['bars']
reports = {}
for date in ('2026-01-14','current'):
    path = OUT/'replays'/date/'selection_audit.json'
    audit = c.read(path)
    old = c.read(T/'same_area_evidence_20261124/replays'/date/'selection_audit.json')
    old_by = {row['price']:row for row in old}
    bad, facts, reinforced = [], [], []
    for row in audit:
        own = row['independent_strength']; evidence = own['chop_reinforcement_evidence']
        cutoff = own['observed_closed_at_ms']
        events = {(e['index'], e['kind']):e for e in own['profile']['events']}
        if evidence['facts']: reinforced.append(row['price'])
        for fact in evidence['facts']:
            i, known, kind = fact['index'], fact['known_index'], fact['kind']
            basis = fact['source_basis']; bar = market[i]
            body_side = 1 if kind == 'H' else -1
            event = events.get((i,kind), {})
            checks = dict(own_event_chop=event.get('role')=='chop',
                original_known_preserved=event.get('known_index')==known,
                own_level_identity=fact['price']==row['price'],
                wick_identity=fact['wick_price']==bar['high' if kind=='H' else 'low'],
                body_held=body_side*(bar['open']-row['price'])<0 and body_side*(bar['close']-row['price'])<0,
                known_clock=fact['known_at_ms']==market[known]['open_time_ms']+c.DAY<=cutoff,
                prior_basis_clock=basis['known_at_ms']==market[basis['known_index']]['open_time_ms']+c.DAY<=bar['open_time_ms'],
                prefix_clock=basis['prefix_closed_at_ms']<=bar['open_time_ms'],
                prior_basis_indices=all(j<i for j in [*basis['indices'], basis['origin_index'],
                    basis['reaction_index'], basis['reaction_confirmation_index'], basis['known_index']]),
                no_trade_or_geometry_credit=not any(fact[k] for k in ['ordinary_contact','LP_pattern','reaction_credit','entry_authorized','ends_chop']),
                no_native_admission_clock=basis['native_admission_clock'] is False)
            if not all(checks.values()): bad.append(dict(price=row['price'],index=i,checks=checks))
            facts.append(dict(price=row['price'],index=i,known_index=known,known_at_ms=fact['known_at_ms']))
    unchanged = all({k:v for k,v in row['independent_strength'].items() if k!='chop_reinforcement_evidence'}
        == old_by[row['price']]['independent_strength'] for row in audit)
    named = next(row for row in audit if row['price']==88560.1)['independent_strength']['chop_reinforcement_evidence']['facts']
    named = [f for f in named if f['index'] in (457,458)]
    checks = dict(all_proof_coordinates_and_clocks_valid=not bad, all_previous_own_fields_unchanged=unchanged,
        named_pair_at_correct_prefix=[f['index'] for f in named]==([457,458] if date=='current' else []))
    reports[date] = dict(checks=checks,all_checks_passed=all(checks.values()),
        reinforced_profiles=len(reinforced),fact_count=len(facts),prices=reinforced,bad=bad,named_pair=named,
        source_hashes={c.rel(p):c.sha(p) for p in [path,c.MARKET,Path(__file__)]})
    c.save(OUT/'replays'/date/'proof_audit.json', reports[date])
guard = T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py'
result = runpy.run_path(str(guard))['evaluate'](OUT/'replays/current/selection_audit.json')
c.save(OUT/'collateral_review/J0218_current_role_bridge.json',result)
c.save(OUT/'replay_proof_summary.json',dict(reports=reports,source_group_guard=result['status'],
    all_checks_passed=all(r['all_checks_passed'] for r in reports.values()) and result['status']=='PASS'))
print(json.dumps({date:{k:r[k] for k in ('checks','reinforced_profiles','fact_count')} for date,r in reports.items()}))
assert result['status']=='PASS' and all(r['all_checks_passed'] for r in reports.values())
