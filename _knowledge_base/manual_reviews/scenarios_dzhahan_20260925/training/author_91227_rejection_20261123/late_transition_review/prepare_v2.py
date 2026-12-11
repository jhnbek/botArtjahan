"""Create isolated same-close current-group variant from frozen v1."""
from pathlib import Path
p=Path(__file__).resolve().parent
assert not (p/'current_mirror_reaction_quality_v2.py').exists()
s=(p/'retrospective_late_transition.py').read_text()
s=s.replace('from copy import deepcopy','from copy import deepcopy\nfrom dataclasses import asdict')
s=s.replace('current_mirror_late_contact_retrospective_second_cross_quality','current_mirror_reaction_retrospective_second_cross_quality')
s=s.replace('0<=origin<=known<i<evaluation_closed_count-1','0<=origin<=known<=i<evaluation_closed_count-1')
s=s.replace('not_current_postformation_ordinary_tail','not_current_formed_ordinary_tail')
s=s.replace('class RetrospectiveLateSubject:','class CurrentMirrorReactionSubject:')
(p/'current_mirror_reaction_quality_v2.py').write_text(s,encoding='utf-8')
t=(p/'check.py').read_text()
t=t.replace('retrospective_late_transition.py','current_mirror_reaction_quality_v2.py').replace('RetrospectiveLateSubject','CurrentMirrorReactionSubject')
t=t.replace("HERE/'result.json'","HERE/'result_v2.json'").replace("HERE/'blocked.json'","HERE/'blocked_v2.json'")
(p/'check_v2.py').write_text(t,encoding='utf-8')
