"""Carry reviewed author areas forward through source-verified representatives.

These are evaluation mappings, not detector prices or new author BSU labels.
"""
from common import *


def main():
    old_working=read(T/'formation_catalog_20261029/working_coverage.json')
    old_catalog=read(BASE/'catalog_coverage.json')
    aliases=read(OUT/'same_area_review/collateral_alias_review.json')
    assert aliases['all_checks_passed']
    assert_bindings(aliases['source_hashes'])
    current=read(OUT/'public_result/snapshot.json')
    prior=read(BASE/'result/snapshot.json')
    selected={r['price'] for r in current['selection_audit'] if r['decision']=='kept'}
    substitutions={r['source_area_id']:r for r in aliases['pairs']}
    rows=[]
    for old in old_working['rows']:
        area=old['id']
        previous_catalog=next(r for r in old_catalog['rows'] if r['id']==area)
        row=dict(id=area,required=old['required'],author_area_approx=old['author_area_approx'],
            source_event_id=old['source_event_id'],new_unique_author_BSU_assigned=False)
        if not old['required']:
            row.update(represented_working=None,represented_catalog=None,basis='superseded_requirement')
        elif old['covered']:
            price=old['reviewed_quote']
            if area in substitutions:
                pair=substitutions[area]
                assert pair['old_price']==price
                price=pair['new_price']
                basis='independently_reviewed_same_area_source_contact_identity'
            else:
                basis='unchanged_previously_reviewed_source_representative'
            row.update(representative_price=price,represented_working=price in selected,
                represented_catalog=price in {r['price'] for r in current['formation_catalog']['native_working_records']},basis=basis)
        else:
            assert area=='M08'
            unchanged=current['formation_catalog']['proved_formation_records']==prior['formation_catalog']['proved_formation_records']
            row.update(represented_working=False,
                represented_catalog=unchanged and previous_catalog['represented_in_catalog'],
                basis='unchanged_source_verified_M08_catalog_certificate_not_a_working_entry')
        rows.append(row)
    required=[r for r in rows if r['required']]
    checks=dict(all19_historical_areas_evaluated=len(rows)==19,
        required16_unchanged=len(required)==16,
        all_required_catalog_areas_preserved=all(r['represented_catalog'] for r in required),
        same15_working_areas_preserved={r['id'] for r in required if not r['represented_working']}=={'M08'},
        aliases_reviewed_by_actual_sources=aliases['all_checks_passed'],
        no_author_BSU_invented=all(not r['new_unique_author_BSU_assigned'] for r in rows))
    paths=[Path(__file__),T/'formation_catalog_20261029/working_coverage.json',BASE/'catalog_coverage.json',
        OUT/'same_area_review/collateral_alias_review.json',OUT/'public_result/snapshot.json',BASE/'result/snapshot.json']
    save(OUT/'area_coverage.json',dict(schema='independent_strength_source_area_continuity_v1',
        all_checks_passed=all(checks.values()),checks=checks,rows=rows,
        required_count=len(required),working_represented=sum(r['represented_working'] for r in required),
        catalog_represented=sum(r['represented_catalog'] for r in required),
        source_hashes={rel(p):sha(p) for p in paths},
        scope='Reviewed19 historical manual areas,16 currently required. Not a claim of all385 semantic review or all historical availability clocks.'))
    print('Areas',all(checks.values()),'working15/catalog16 preserved')
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
