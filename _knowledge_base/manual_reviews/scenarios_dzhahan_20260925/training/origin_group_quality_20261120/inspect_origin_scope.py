"""Enumerate exact origin contacts before proposing any attribution change."""
from copy import deepcopy
from types import SimpleNamespace
import importlib
from common import *


def params_from_dict(discovery, values):
    values = deepcopy(values)
    for key in ('excluded_level_prices', 'excluded_contacts', 'automatic_origin_exclusions'):
        values[key] = tuple(tuple(x) if isinstance(x, list) else x for x in values[key])
    for key in ('automatic_origin_events', 'research_PN_lineage_origins', 'own_current_leg_evidence'):
        values[key] = tuple(values[key])
    return discovery.DiscoveryParams(**values)


def main():
    name = '_origin_scope_inventory'
    modules = package(TRIAL / 'candidate_scope', name)
    discovery = modules['engine.level_discovery']
    late_module = importlib.import_module(name + '.engine.late_contact_attribution')
    source = TRIAL / 'public_result'
    raw = read(source / 'preselection.json')
    snapshot = read(source / 'snapshot.json')
    rows = [r for r in read(MARKET)['bars']
            if r['open_time_ms'] + DAY <= snapshot['as_of_ms']]
    bars = [discovery.Bar(r['open_time_ms'], *(r[k] for k in ('open', 'high', 'low', 'close')), 0.) for r in rows]
    offset = snapshot['breakout_attribution']['working_offset']
    parameters = T / 'own_strength_selection_20261120/selector_input.json'
    params = params_from_dict(discovery, read(parameters)['params'])
    owner = SimpleNamespace(full=bars, rows=rows, offset=offset, lookup={}, refused={})
    late = late_module.LateContactAttribution(owner, params)
    audits = {(r['price'], r['bsu_index']): r for r in snapshot['selection_audit']}
    contacts = []
    for row in raw:
        origin = row['bsu_index'] + offset
        profile = row['structure']
        audit = audits[(row['price'], origin)]
        if profile.get('kind') not in ('H', 'L'):
            continue
        context = next((c for c in audit['stopping_contacts']
                        if c['index'] == origin and c['kind'] == profile['kind']), None)
        event = next((e for e in profile['events']
                      if e['index'] == row['bsu_index'] and e['kind'] == profile['kind']), None)
        if not (context and event and context.get('basis') == 'rejection_tail'
                and event.get('role') in ('touch', 'near_touch')
                and event.get('contact_rule') == 'close_wick'
                and event.get('confirms_level') is True and not event.get('entry_context_only')
                and event.get('known_index') == event['index']
                and context.get('known_index') == origin
                and 0 < origin < len(bars) - 1 and event.get('atr', 0) > 0):
            continue
        seeds = late.screen(origin, event['kind'], row['price'], event['atr'])
        contacts.append(dict(price=row['price'], origin_index=origin,
                             origin_time=event['time'], kind=event['kind'],
                             current_decision=audit['decision'], proposal_count=len(seeds),
                             proposal_seeds=seeds,
                             boundary_availability_proved=False,
                             causal_allocation_authorized=False))
    sources = [Path(__file__), OUT / 'common.py', MARKET, parameters,
               source / 'snapshot.json', source / 'preselection.json',
               *(TRIAL / 'candidate_scope').rglob('*.py')]
    report = dict(schema='origin_contact_scope_inventory_v1', candidate_count=len(raw),
                  closed_bar_count=len(rows), as_of_ms=snapshot['as_of_ms'],
                  raw_identity_count=len(audits), origin_contacts_screened=len(contacts),
                  origin_contacts_with_proposals=sum(bool(x['proposal_count']) for x in contacts),
                  proposed_cutoffs=sorted({x['origin_index'] for x in contacts if x['proposal_count']}),
                  rows=contacts, PN_recomputed=False, selection_recomputed=False,
                  no_quality_or_attribution_claim=True,
                  source_hashes={rel(p): sha(p) for p in sources})
    save(OUT / 'origin_scope_inventory.json', report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('rows', 'source_hashes')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
