"""Freeze prior stages and prepare a relational-only quality hypothesis."""
import shutil
from common import *

assert not (OUT/'runtime_before.json').exists()
runtime=read(PREV/'runtime_before.json')
protected=read(PREV/'protected_inputs.json')
assert_bindings(runtime)
for path in PREV.rglob('*'):
    if path.is_file() and '__pycache__' not in path.parts:protected[rel(path)]=sha(path)
assert_bindings(protected)
save(OUT/'runtime_before.json',runtime)
save(OUT/'protected_inputs.json',protected)
for path in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
    (OUT/'source_checkpoint').mkdir(exist_ok=True)
    shutil.copy2(path,OUT/'source_checkpoint'/path.name)
ignore=ROOT/'.gitignore'
content=ignore.read_text(encoding='utf-8')
line='!/'+rel(OUT)+'/**/*.py'
if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
candidate=OUT/'candidate_channel'
assert not candidate.exists()
shutil.copytree(BASE/'candidate',candidate,ignore=shutil.ignore_patterns('__pycache__'))
path=candidate/'engine/level_selection.py'
source=path.read_text(encoding='utf-8')
needle='    base_scores={price:admission_scores[price] for price in scores}\n'
assert source.count(needle)==1
source=source.replace(needle,'''    # Existing channel weakness policy receives a separate causal stop view.
    # Contacts, actual departures, native foundations and own strength stay intact.
    from .channel_stop_quality import channel_stop_quality
    channel_views = {}
    for level in levels:
        channel_views[level.price] = channel_stop_quality(
            bars, level, profiles[level.price], records[level.price], p)
        if channel_views[level.price].get('excluded_stop_contacts'):
            records[level.price]['channel_standalone_stop_quality'] = channel_views[level.price]
    base_scores={price:channel_views[price]['native_admission_score'] for price in scores}
''')
start=source.index('    for level in eligible:\n        details=records[level.price]\n        internal=')
end=source.index('    eligible = [v for v in eligible if records[v.price]',start)
block=source[start:end]
block=block.replace("        details=records[level.price]\n", "        details=records[level.price]\n        quality_episodes=channel_views[level.price]['reaction_episodes']\n")
block=block.replace("details['reaction_episodes']",'quality_episodes')
# Group evidence remains the native source record; no certificate is rebuilt
# from the masked view and no missing foundation is waived.
source=source[:start]+block+source[end:]
path.write_text(source,encoding='utf-8')
print('Protected inputs frozen; isolated channel-quality consumer prepared',flush=True)
