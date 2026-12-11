"""Create a separate bounded selector-only hypothesis; never touch runtime."""
from trace import *
from hashlib import sha256
import shutil

def main():
    dest=OUT.parent/'candidate_march'
    if dest.exists():raise RuntimeError('variant_already_exists')
    shutil.copytree(BASE/'candidate',dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copyfile(OUT/'channel_origin_role.py',dest/'engine/channel_origin_role.py')
    path=dest/'engine/level_selection.py'
    text=path.read_text(encoding='utf-8')
    replacements=[
      ("        # Classify only an independently eligible own origin. No missing basis,",
       "        own_channel = None\n        if not reasons and not inflection and own_leg is None:\n            from .channel_origin_role import channel_origin_role\n            own_channel = channel_origin_role(bars, level, profile, p, params, atrs)\n        own_role = own_leg or own_channel\n        # Classify only an independently eligible own origin. No missing basis,"),
      ("        if own_leg and not reasons and not inflection:\n            inflection = True\n            level.inflection_check = {**own_leg, 'scope': 'own_role_only_no_foreign_veto'}",
       "        if own_role and not reasons and not inflection:\n            inflection = True\n            level.inflection_check = {**own_role, 'scope': 'own_role_only_no_foreign_veto'}"),
      ("        if held_limit is not None:\n            details['independent_held_limit_basis'] = held_limit",
       "        if own_channel and not reasons:\n            details['own_channel_origin_evidence'] = own_channel\n            details['ordinary_strength_before_channel_role'] = admission_scores[level.price]\n            details['origin_evidence_before_channel_role'] = admission_evidence\n            details['own_role_origin_strength_delta'] = (\n                evidence['strength_bonus'] - admission_evidence['strength_bonus'])\n        if held_limit is not None:\n            details['independent_held_limit_basis'] = held_limit"),
      ("                           and not details.get('own_current_leg_evidence'))]",
       "                           and not details.get('own_current_leg_evidence')\n                           and not details.get('own_channel_origin_evidence'))]"),
    ]
    for old,new in replacements:
        if text.count(old)!=1:raise RuntimeError('selector_patch_context_not_unique')
        text=text.replace(old,new)
    path.write_text(text,encoding='utf-8')
    bindings={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*.py')}
    (OUT/'variant_build.json').write_text(json.dumps(dict(source=str((BASE/'candidate').relative_to(ROOT)),
        destination=str(dest.relative_to(ROOT)),modified_modules=['engine/level_selection.py','engine/channel_origin_role.py'],
        no_native_detector_or_PN_graph_changes=True,bindings=bindings),indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
