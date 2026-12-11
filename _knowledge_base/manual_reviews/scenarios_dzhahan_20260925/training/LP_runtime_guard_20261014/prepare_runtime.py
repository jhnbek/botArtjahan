"""Isolate only the author's LP-prebar change from current production code."""
from pathlib import Path
import hashlib
import json
import shutil

D=Path(__file__).resolve().parent; T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
P=T/'level_chop_context_20261014'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
assert not (D/'origin_manifest.json').exists()
for folder in ['source_checkpoint','candidate_runtime','frozen_runtime']:(D/folder).mkdir(exist_ok=True)
for p in (R/'knowledge_bot').rglob('*.py'):
 if '__pycache__' in p.parts:continue
 for folder in ['candidate_runtime','frozen_runtime']:
  dest=D/folder/p.relative_to(R/'knowledge_bot');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
for p,name in [(R/'AGENTS.md','AGENTS.md'),(R/'TRAINING_HANDOFF.md','TRAINING_HANDOFF.md'),(R/'.gitignore','gitignore.before.txt'),
 (T/'TRAINING_STATE.json','TRAINING_STATE.json'),(T/'NEXT_MODEL_TASKS.json','NEXT_MODEL_TASKS.json'),(T/'ACTIVE_SCENARIO_MODEL.json','ACTIVE_SCENARIO_MODEL.json')]:
 shutil.copyfile(p,D/'source_checkpoint'/name)
for f in ['author_instruction.json','author_followup.json','source_chop_context.json']:shutil.copyfile(P/f,D/f)
guard=(P/'chop_context.py').read_text('utf8').replace('from knowledge_bot.scenario_author_piercing import classify_level_piercing',
 'try:\n    from .scenario_author_piercing import classify_level_piercing\nexcept ImportError:\n    from scenario_author_piercing import classify_level_piercing')
(D/'candidate_runtime/false_breakout_context.py').write_text(guard,'utf8')
C=D/'candidate_runtime'
def edit(f,old,new):
 p=C/f;s=p.read_text('utf8');assert s.count(old)==1,(f,old,s.count(old));p.write_text(s.replace(old,new),'utf8')
for f in ['level_structure.py','level_origin_context.py','level_discovery.py','detector_prototype.py']:
 p=C/f;s=p.read_text('utf8');lines=s.splitlines(keepends=True)
 at=next(i for i,line in enumerate(lines) if line.startswith(('import ','from ')) and not line.startswith('from __future__'))
 lines.insert(at,'try:\n    from .false_breakout_context import separated_prebar, continues_crossing, qualifying_two_bar_return\nexcept ImportError:\n    from false_breakout_context import separated_prebar, continues_crossing, qualifying_two_bar_return\n')
 p.write_text(''.join(lines),'utf8')
edit('level_structure.py',
 "    if index and sign*(bars[index-1].open-price) < 0 < sign*(bars[index-1].close-price) and sign*(bar.close-price) < 0:",
 "    if index and qualifying_two_bar_return(bars, index-1, price, kind == 'H', index+1):")
edit('level_structure.py',
 "            if end_side > 0:\n                if start_side >= 0 or i+1 >= len(bars) or sign*(bars[i+1].close-price) >= 0:",
 "            if continues_crossing(bars, i, price) and start_side < 0 and wick_is_piercing(bars,i,price,kind,atr,p,atrs):\n                role = 'chop'\n            elif end_side > 0:\n                if (not separated_prebar(bars, i, price) or start_side >= 0\n                        or i+1 >= len(bars) or sign*(bars[i+1].close-price) >= 0):")
edit('level_structure.py',"                role = 'chop' if (i, kind) in repeated else 'false_breakout'",
 "                if not separated_prebar(bars, i, price):\n                    continue\n                role = 'chop' if (i, kind) in repeated else 'false_breakout'")
edit('level_origin_context.py',"            if closed > 0:\n                if (current < origin.get('two_bar_earliest_index', index+1)",
 "            if (continues_crossing(bars, current, price) and opened < 0\n                    and wick_is_piercing(bars,current,price,kind,local_atr,p,atrs)):\n                role = 'chop'\n            elif closed > 0:\n                if (not separated_prebar(bars, current, price)\n                        or current < origin.get('two_bar_earliest_index', index+1)")
edit('level_origin_context.py',"                role = 'chop' if current in repeated else 'false_breakout'",
 "                if not separated_prebar(bars, current, price):\n                    current += 1\n                    continue\n                role = 'chop' if current in repeated else 'false_breakout'")
edit('level_origin_context.py',"            if role == 'chop' and current-1 not in repeated:",
 "            if role == 'chop' and current-1 not in repeated and not continues_crossing(bars,current,price):")
edit('level_discovery.py','    if first + 1 >= min(len(bars), end):',
 '    if first + 1 >= min(len(bars), end) or not separated_prebar(bars, first, price):')
edit('level_discovery.py','        meaningful_tail = (',
 '        sweep = sweep and separated_prebar(bars, i, price)\n        meaningful_tail = (')
edit('detector_prototype.py','    strong_return = bool(raw_config.get("strong_return")) or returned_beyond_level and close_at_direction_extreme(latest, direction)',
 '    prebar_clear = separated_prebar(candles, len(candles)-1, level_price)\n    raw_sweep_detected = sweep_detected\n    sweep_detected = sweep_detected and prebar_clear\n    returned_beyond_level = returned_beyond_level and prebar_clear\n    strong_return = prebar_clear and (bool(raw_config.get("strong_return")) or returned_beyond_level and close_at_direction_extreme(latest, direction))')
edit('detector_prototype.py','    manual_review_needed = ["level_strength", "sweep_meaningfulness", "hidden_accumulation"]',
 '    manual_review_needed = ["level_strength", "sweep_meaningfulness", "hidden_accumulation"]\n    if raw_sweep_detected and not prebar_clear:\n        hard_rejects.append("LP_requires_preceding_non_crossing_bar")')
edit('detector_prototype.py','            "sweep_detected": sweep_detected,',
 '            "prebar_non_crossing": prebar_clear,\n            "sweep_detected": sweep_detected,')
edit('unified_setup_pipeline.py',"AUTHOR_ATR_SCHEMA = 'joint_closed_context_author_ATR_003percent_v2'",
 "AUTHOR_ATR_SCHEMA = 'joint_closed_context_author_ATR_LP_prebar_v3'")
edit('scenario_author_model_features.py',"CONTEXT_FEATURE_SCHEMA = 'closed_D1_H1_author_ATR5_geometry_v2'",
 "CONTEXT_FEATURE_SCHEMA = 'closed_D1_H1_author_ATR5_LP_prebar_geometry_v3'")
edit('scenario_training_rules.py',
 '"two_bar": "First bar closes beyond the level, next bar returns and closes on the original side.",',
 '"two_bar": "A preceding non-crossing closed bar is required; first pattern bar closes beyond the level, next returns to the original side.",\n            "prebar_requirement": "Both LP1 and LP2 require a preceding non-crossing bar. Consecutive crossings are chop; exact touches and allowed luft are not crossings.",')
changed=[p.relative_to(C).as_posix() for p in C.rglob('*.py') if not (D/'frozen_runtime'/p.relative_to(C)).exists() or sha(p)!=sha(D/'frozen_runtime'/p.relative_to(C))]
write(D/'origin_manifest.json',dict(changed_runtime_files=changed,
 original_runtime_sha256={p.relative_to(R).as_posix():sha(p) for p in (R/'knowledge_bot').rglob('*.py') if '__pycache__' not in p.parts},
 candidate_runtime_sha256={p.relative_to(C).as_posix():sha(p) for p in C.rglob('*.py')},
 source_stage_manifest_sha256=sha(P/'final_verification.json'),production_edited=False))
print(json.dumps(dict(changed_runtime_files=changed,production_edited=False)))
