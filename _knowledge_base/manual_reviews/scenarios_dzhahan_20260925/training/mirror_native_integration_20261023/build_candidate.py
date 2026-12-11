"""Build an isolated additive mirror-admission candidate; never edit the baseline."""
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
BASE = T/'reaction_credit_scope_20261023'
SOURCE = T/'author_71805_mirror_20261023'

def change(path, old, new):
    text = path.read_text(encoding='utf8')
    assert text.count(old) == 1, (path, old)
    path.write_text(text.replace(old, new), encoding='utf8')

def main():
    candidate = OUT/'candidate'
    assert not candidate.exists(), 'Do not overwrite an already built candidate'
    shutil.copytree(BASE/'candidate', candidate, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    engine = candidate/'engine'
    shutil.copyfile(SOURCE/'mirror_experiment/independent_mirror_certificate.py', engine/'independent_mirror_certificate.py')
    shutil.copyfile(SOURCE/'confirmation_evidence/evidence.py', engine/'mirror_confirmation_evidence.py')
    shutil.copyfile(OUT/'integration/mirror_group_admission.py', engine/'mirror_group_admission.py')
    path = engine/'level_discovery.py'
    old = "    structural_tags = {'mirror_level', 'limit_level', 'two_bar_limit'}\n"
    change(path, old, "    from .mirror_group_admission import discover_mirror_groups\n"
           "    profiles.extend(discover_mirror_groups(bars, structural_params, structural_atrs,\n"
           "        existing_prices=[v.price for v in levels] + [v['price'] for v in profiles]))\n"+old)
    for name in ('level_discovery.py','level_selection.py'):
        change(engine/name, 'from .independent_limit_foundation import params_for_profile',
               'from .mirror_group_admission import params_for_profile')
    path = engine/'level_selection.py'
    old = "        if profile.get('independent_limit_foundation'):\n"
    change(path, old, "        if profile.get('independent_mirror_formation'):\n"
           "            details['independent_mirror_formation'] = profile['independent_mirror_formation']\n"
           "            details['postformation_confirmations'] = profile['postformation_confirmations']\n"
           "            details['later_ordinary_contact_certificates'] = profile['later_ordinary_contact_certificates']\n"
           "            details['later_ordinary_scoping_refusals'] = profile['later_ordinary_scoping_refusals']\n"+old)
    old="            if confined and not own_hold and not own_boundary and len(details['reaction_episodes']) < 2:\n"
    change(path,old,"            from .mirror_group_admission import mirror_group_reinforcement\n"
        "            group_support = mirror_group_reinforcement(bars, profiles[level.price], details)\n"
        "            if group_support is not None:\n"
        "                details['independent_mirror_group_reinforcement'] = group_support\n"
        "            if confined and not own_hold and not own_boundary and group_support is None and len(details['reaction_episodes']) < 2:\n")
    old="        review=weak_boundary_exception(profiles[level.price], details)\n"
    change(path,old,old+"        if review is not None:\n"
        "            from .mirror_group_admission import mirror_group_reinforcement\n"
        "            group_support = mirror_group_reinforcement(bars, profiles[level.price], details)\n"
        "            if group_support is not None:\n"
        "                details['independent_mirror_group_reinforcement'] = group_support\n"
        "                review = None\n")
    path = engine/'level_evidence_strength.py'
    old = "    valid = original_valid or confirmed_PN_route or own_mirror is not None\n"
    change(path, old, "    from .mirror_group_admission import known_formation\n"
           "    mirror_formation = known_formation(profile, bars)\n"
           "    current_mirror_formation = (mirror_formation if profile.get('mirror_pair_current_ordinary_scope', {}).get('all_endpoints_ordinary') else None)\n"
           "    valid = original_valid or confirmed_PN_route or own_mirror is not None or current_mirror_formation is not None\n")
    old = "            'original_foundation_valid': original_valid,\n"
    change(path, old, old+"            **({'independent_mirror_group_admission': current_mirror_formation,\n"
           "                'mirror_group_current_pair_available': current_mirror_formation is not None,\n"
           "                'mirror_group_supplies_body_credit': False} if mirror_formation else {}),\n")
    change(engine/'level_structure.py',
           '    # Explicit user rule: false breakouts are ENTRY context only. They cannot\n'
           '    # establish a level, add a confirmation, improve strength or form a channel.\n',
           '    # LP events supply no ordinary structural votes/body/channel credit here.\n'
           '    # A later own LP may qualitatively validate an already formed mirror\n'
           '    # through the separate typed confirmation consumer, without a new bonus.\n')
    print('isolated candidate built')

if __name__ == '__main__': main()
