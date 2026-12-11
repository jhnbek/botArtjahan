"""Compose the frozen bounded observer as the last monotone selection filter."""
from common import *

source=OUT/'reaction_review/side_channel_quality.py'
expected='ddd2fe9d6ce21dd7589bccaa999e59a35d7ad5c079641953d0178c1301943421'
assert sha(source)==expected
target=OUT/'candidate/engine/side_channel_quality.py';assert not target.exists();target.write_bytes(source.read_bytes())
p=OUT/'candidate/engine/level_selection.py';s=p.read_text(encoding='utf-8');before=sha(p)
old="    base_scores={price:channel_views[price]['native_admission_score'] for price in scores}\n"
new=old+'''    # Retain actual channel availability/visits and the pre-channel admissible
    # universe for the final current-quality review. No new ranking is fitted.
    pre_channel_eligible_prices=frozenset(level.price for level in eligible)
    full_recorded_channels=[c for profile in profiles.values() for c in profile.get('channels', [])]
'''
assert s.count(old)==1;s=s.replace(old,new)
old='''    selected=prune_enclosed_local_levels(bars,selected,records)
    for level in levels:level.selection=records[level.price]'''
new='''    selected=prune_enclosed_local_levels(bars,selected,records)
    # This final rejection is monotone: no old neighbour is reconsidered and
    # no contact, physical reaction, own score or foundation is changed.
    from .side_channel_quality import review_side_channel_quality
    retained=[]
    for level in selected:
        details=records[level.price]
        quality_details=channel_review_details(details,channel_views[level.price])
        review=review_side_channel_quality(bars,level,profiles[level.price],quality_details,
            channels=full_recorded_channels,records=records,profiles=profiles,
            base_scores=base_scores,eligible_prices=pre_channel_eligible_prices)
        if review is None:
            retained.append(level)
        else:
            details.update(decision='rejected',reasons=[*details['reasons'],review['reason']],
                same_side_channel_quality_review=review)
    selected=retained
    for level in levels:level.selection=records[level.price]'''
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf-8')
save(OUT/'integration_binding.json',dict(source=rel(source),source_sha256=sha(source),target=rel(target),target_sha256=sha(target),
    selector=rel(p),selector_before_sha256=before,selector_after_sha256=sha(p),
    composition='final monotone current channel-quality filter after existing selection and enclosing-boundary filter',
    pre_channel_eligible_and_quality_scores_retained=True,actual_channel_clock_and_visits_retained=True,
    earlier_rejected_neighbors_not_reopened=True,manual_price_or_date_rules_added=False))
print('Isolated final quality filter integrated; full run waits for independent boundary review')
