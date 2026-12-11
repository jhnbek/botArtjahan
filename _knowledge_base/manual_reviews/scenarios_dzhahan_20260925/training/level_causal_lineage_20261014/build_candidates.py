"""Build two isolated ablations; no author prices or label inputs."""
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
BASE = OUT.parent/'level_revision_20261013/qualified_candidate'


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old,new,1)


def main():
    for name, transfer in [('confirmed_PN_candidate',False), ('lineage_candidate',True)]:
        root = OUT/name
        assert not root.exists()
        shutil.copytree(BASE, root)
        path = root/'engine/level_discovery.py'
        text = path.read_text('utf8')
        text = replace_once(text, '    automatic_origin_events: tuple = ()      # protected origin and known-close provenance',
            '    automatic_origin_events: tuple = ()      # protected origin and known-close provenance\n'
            '    research_PN_lineage_origins: tuple = ()  # local closed-prefix subset, not author labels')
        old = '''    p = replace(p, automatic_origin_exclusions=automatic_constraints,
                automatic_origin_events=tuple(automatic_events))'''
        new = '''    from pn_causal_lineage import discover_PN_lineage
    lineage = discover_PN_lineage(bars, as_of_ms=bars[-1].open_time + 86_400_000,
                                 external_origin_events=automatic_events)
    # A conservative additional admission route; not a universal PN retest rule.
    p = replace(p, research_PN_lineage_origins=tuple(lineage['retained_origins']))
'''
        if transfer:
            new += '''    # Persist historical roles across ordinary crossings in this PN-only
    # research lane. Independently replaced other types are not modeled here.
    automatic_constraints = tuple(sorted(set(automatic_constraints) | set(map(tuple, lineage['constraints']))))
    automatic_events = [*automatic_events, *lineage['events']]
'''
        new += old
        text = replace_once(text, old, new)
        # The historical scanner distinguishes both pattern participants from
        # only the pierced wick(s). Entry records must preserve that distinction.
        text = replace_once(text, "**({'context_source': 'prior_origin', 'candidate_level_price': price,",
                            "**({'context_source': event['context_source'], 'candidate_level_price': price,")
        text = replace_once(text, "if event.get('context_source') == 'prior_origin' else {}),",
                            "if event.get('protected_origin_time') else {}),")
        text = replace_once(text, "'bar_count': len(event['indices']),",
                            "'bar_count': len(event.get('participating_indices', event['indices'])),")
        text = replace_once(text, "for i in event['indices']],",
                            "for i in event.get('participating_indices', event['indices'])],")
        path.write_text(text,'utf8')
        path = root/'engine/level_evidence_strength.py'
        text = path.read_text('utf8')
        text = replace_once(text, '    valid = bool(own and (structural or own_reactions))', '''    original_valid = bool(own and (structural or own_reactions))
    witness = next((r for r in p.research_PN_lineage_origins
                    if r['index'] == level.bsu_index and r['kind'] == profile['kind']
                    and r['price'] == level.price and r['known_index'] < len(bars)), None)
    forbidden = {(j,e['kind']) for e in profile['events'] if e.get('entry_context_only') or e.get('role') == 'chop'
                 for j in e.get('indices', [e['index']])}
    confirmed_PN_route = bool(own and witness and (level.bsu_index,profile['kind']) not in forbidden)
    valid = original_valid or confirmed_PN_route''')
        text = replace_once(text, '    if valid and first:', '    if original_valid and first:')
        text = replace_once(text, "    return {'valid': valid, 'bsu_body_atr': body, 'dense_group': group,", """    return {'valid': valid, 'bsu_body_atr': body, 'dense_group': group,
            'original_foundation_valid': original_valid,
            'confirmed_PN_research_route': confirmed_PN_route,
            'PN_route_known_index': witness['known_index'] if confirmed_PN_route else None,
            'PN_route_is_subset_not_universal_rule': True,""")
        path.write_text(text,'utf8')
    print('Built isolated confirmed-PN admission and admission-plus-lineage candidates.')


if __name__ == '__main__': main()
