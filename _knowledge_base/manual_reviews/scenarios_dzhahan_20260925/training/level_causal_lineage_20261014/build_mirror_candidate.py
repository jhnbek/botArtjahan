"""Add only a freshly verified own-mirror admission path to the lineage lane."""
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent


def main():
    target=OUT/'mirror_lineage_candidate'
    assert not target.exists()
    shutil.copytree(OUT/'lineage_candidate',target)
    p=target/'engine/level_evidence_strength.py'
    text=p.read_text('utf8')
    old='    valid = original_valid or confirmed_PN_route'
    new='''    own_mirror = None
    if own and not original_valid and not confirmed_PN_route:
        from own_mirror_foundation import find_own_mirror
        from .level_discovery import structure_params
        from .level_structure import atr_series
        own_mirror = find_own_mirror(bars, level, profile, structure_params(p), atr_series(bars, p.atr_period))
    # Additive admission only: no new body credit, score, precision or BSU move.
    valid = original_valid or confirmed_PN_route or own_mirror is not None'''
    assert text.count(old)==1;text=text.replace(old,new,1)
    old="            'original_foundation_valid': original_valid,"
    new=old+"\n            'own_mirror_research_route': own_mirror is not None,\n            'own_mirror_witness': own_mirror,"
    assert text.count(old)==1;text=text.replace(old,new,1)
    p.write_text(text,'utf8')
    print('Built own-participating mirror admission ablation; scores unchanged at evidence stage.')


if __name__=='__main__': main()
