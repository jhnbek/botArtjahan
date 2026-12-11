"""Require a recorded boundary visit for the existing weak-interior exemption."""
from prepare import *
def main():
    helper='''"""Qualify an existing channel exception with its recorded boundary witness.

Visits are compressed geometric waves, not all contacts. Failure means this
exception is unproved; it does not delete the line or require continuous holding.
No author prices, dates, labels or new numeric thresholds are used.
"""
from math import isclose


def own_boundary_reaction(profile, episodes):
    for channel in profile.get('channels', []):
        price = profile['price']
        side = ('H' if isclose(price, channel['upper'], rel_tol=1e-12, abs_tol=1e-9)
                else 'L' if isclose(price, channel['lower'], rel_tol=1e-12, abs_tol=1e-9)
                else None)
        if side is None:
            continue
        visits = {(v['index'], v['side']) for v in channel.get('visits', [])}
        for episode in episodes:
            best = episode['best']
            if (best.get('kind') == side
                    and channel['start_index'] <= best['index'] <= channel['end_index']
                    and (best['index'], side) in visits):
                return True
    return False
'''
    (OUT/'candidate/engine/channel_reaction_evidence.py').write_text(helper,encoding='utf8')
    p=OUT/'candidate/engine/level_selection.py';text=(BASE/'candidate_typed/engine/level_selection.py').read_text(encoding='utf8')
    old='''            own_boundary = any(
                c['start_index'] <= e['best']['index'] <= c['end_index']
                for c in profiles[level.price].get('channels', [])
                for e in details['reaction_episodes'])'''
    assert text.count(old)==1
    text=text.replace(old,"            from .channel_reaction_evidence import own_boundary_reaction\n"
        "            own_boundary = own_boundary_reaction(profiles[level.price], details['reaction_episodes'])")
    p.write_text(text,encoding='utf8')
    source=(PREVIOUS/'run_experiment.py').read_text(encoding='utf8')
    source=source.replace("helper=importlib.import_module(c['d'].__package__+'.continuation_context')",
        "helper=importlib.import_module(c['d'].__package__+'.channel_reaction_evidence')")
    source=source.replace('original=helper.prior_wick_continuation',
        "original=helper.own_boundary_reaction\n    def legacy(profile,episodes):\n        return any(ch['start_index']<=e['best']['index']<=ch['end_index'] for ch in profile.get('channels',[]) for e in episodes)")
    source=source.replace("helper.prior_wick_continuation=(lambda *a:False) if mode=='control' else original",
        "helper.own_boundary_reaction=legacy if mode=='control' else original")
    source=source.replace('helper.prior_wick_continuation=original','helper.own_boundary_reaction=original')
    source=source.replace('(64137.1,64136.,107432.6,90025.,117896.7,70066.)','(70066.,107432.6,90025.,117896.7,97963.2,67307.3)')
    (OUT/'run_experiment.py').write_text(source,encoding='utf8')
    print('Prepared causal boundary-witness exception, with no new numeric threshold.')
if __name__=='__main__':main()
