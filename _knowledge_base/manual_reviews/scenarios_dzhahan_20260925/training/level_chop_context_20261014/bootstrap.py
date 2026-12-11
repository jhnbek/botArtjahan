from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

D=Path(__file__).resolve().parent; T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
P=T/'level_causal_lineage_20261014'; N=T/'level_revision_20261013'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
assert not (D/'author_instruction.json').exists()
(D/'source_checkpoint').mkdir(exist_ok=True)
for p,n in [(R/'AGENTS.md','AGENTS.md'),(R/'TRAINING_HANDOFF.md','TRAINING_HANDOFF.md'),(R/'.gitignore','gitignore.before.txt'),(T/'TRAINING_STATE.json','TRAINING_STATE.json'),(T/'NEXT_MODEL_TASKS.json','NEXT_MODEL_TASKS.json')]:
    shutil.copyfile(p,D/'source_checkpoint'/n)
text='''выбрать нужно не бар от 30 июня, а бар от 25 июня (а бар от 30 июня не дошел до уровня).  По поводу ложного пробоя 30 июня - 1 июля уровня 59 081, здесь мой ответ такой: тут нету ложного пробоя двумя барами. Т.к. бары 28 и 29 июня 2026 касаются уровня 59 081. А я тебе уже говорил, если минимум два бара подряд проходят через уровень, то это уже распил. Чтобы был ложный пробой двумя барами, надо чтобы до этого минимум один бар не проходил через уровень, в нашем случае это бар от 29 июня (а он проходит через уровень, значит это не ложный пробой, а распил)'''
write(D/'author_instruction.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),source='direct_user_message',verbatim=text,
    rules=dict(selected_BSU='2026-06-25',selected_price=58042.6,June30='underreach_not_selected_BSU',
      June30_July1_at59081='chop_not_two_bar_false_breakout',preceding_bar_required_for_LP2='one immediately preceding closed bar does not cross the level',
      minimum_consecutive_crossing_bars_for_chop=2),
    supersedes=['previous claim that June30–July1 is LP2 at59081.4','question based on that incorrect classification'],
    does_not_confirm=['a general cross-level LP transfer exception','removal of every underreach confirmation','permission to change entry direction or stops']))
sources=[]
for f,a,b,meaning in [
 ('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',145,195,'A fully separated bar is distinct from a bar whose wick continues crossing the level.'),
 ('83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37/source_unit-0003.md',221,245,'Bars can individually resemble false breaks while the combined context is chopping; no LP-positive strength is imported from this older lecture.')]:
    p=R/'knowledge/catalog/lectures'/f;lines=p.read_text('utf8').splitlines()
    sources.append(dict(path=p.relative_to(R).as_posix(),sha256=sha(p),line_start=a,line_end=b,context='\n'.join(lines[a-1:b]),interpretation=meaning))
write(D/'source_chop_context.json',dict(primary_sources=sources,author_source='author_instruction.json',
  author_sha256=sha(D/'author_instruction.json'),interpretation='The latest author explicitly supplies the minimum two bars and the LP2 prebar guard. It corrects pattern context before any cross-level policy.',
  scope_limits=['Exact wick touches/luft are not redefined as confirmed price piercing. A strict wholly separated prebar is used conservatively for the new LP2 guard.',
  'No change to ATR, PN, selected BSU, reaction thresholds, or entry expiry.']))
shutil.copytree(P/'mirror_lineage_candidate',D/'candidate',ignore=shutil.ignore_patterns('__pycache__'))
for f in ['pn_causal_lineage.py','own_mirror_foundation.py']:
    shutil.copyfile(P/f,D/f)
shutil.copyfile(T/'level_foundation_roles_20261014/automatic_PN_origins.py',D/'automatic_PN_origins.py')
shutil.copyfile(N/'historical_protection.py',D/'historical_protection.py')
def replace(path,old,new):
    s=path.read_text('utf8');assert old in s,(path,old);path.write_text(s.replace(old,new),'utf8')
replace(D/'automatic_PN_origins.py',"FROZEN = HERE.parent/'level_origin_structure_20261014/candidate'","FROZEN = HERE/'candidate'")
replace(D/'automatic_PN_origins.py',"HERE.parent/'level_revision_20261013/historical_protection.py'","HERE/'historical_protection.py'")
replace(D/'automatic_PN_origins.py','_PN_origin_frozen_geometry','_chop_PN_geometry')
replace(D/'automatic_PN_origins.py','_PN_origin_historical_scanner','_chop_PN_scanner')
replace(D/'pn_causal_lineage.py',"F = HERE.parent/'level_foundation_roles_20261014'","F = HERE")
replace(D/'pn_causal_lineage.py','_lineage_frozen_PN_origin_producer','_chop_lineage_PN_origin_producer')
replace(D/'own_mirror_foundation.py',"FROZEN = HERE.parent / 'level_revision_20261013/qualified_candidate'","FROZEN = HERE / 'candidate'")
replace(D/'own_mirror_foundation.py','_own_mirror_frozen_qualified','_chop_own_mirror_geometry')
replace(D/'own_mirror_foundation.py',"path=HERE.relative_to(ROOT).as_posix() + '/source_107432_origin.json'","path=(HERE.parent/'level_causal_lineage_20261014/source_107432_origin.json').relative_to(ROOT).as_posix()")
write(D/'origin_manifest.json',dict(previous_stage_sha256=sha(P/'final_verification.json'),
  previous_stage='level_causal_lineage_20261014',
  copied_from_sha256={p.relative_to(R).as_posix():sha(p) for p in [*list((P/'mirror_lineage_candidate').rglob('*.py')),P/'pn_causal_lineage.py',P/'own_mirror_foundation.py',T/'level_foundation_roles_20261014/automatic_PN_origins.py',N/'historical_protection.py']}))
print('Archived state; saved exact author correction and primary context; copied isolated candidate.')
