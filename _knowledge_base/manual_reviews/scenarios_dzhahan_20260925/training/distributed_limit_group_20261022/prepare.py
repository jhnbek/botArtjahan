"""Preserve inputs and prepare an isolated, source-backed mirror experiment."""
from pathlib import Path
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
PREV=T/'author_origin_salience_20261022'
PREFS=PREV/'source_preferences_v29.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        dest=OUT/'source_checkpoint'/p.name
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
    for name in ('active_inputs_before.json','runtime_before.json'):
        data=read(PREV/name)
        assert all(sha(ROOT/p)==h for p,h in data.items())
        write(OUT/name,data)
    if not (OUT/'candidate').exists():
        shutil.copytree(PREV/'candidate_monotonic',OUT/'candidate')
    write(OUT/'author_clarification.json',dict(
        verbatim='я не говорил не прерывного удержания, я имел ввиду тоже самое что и написано в базе',
        interpretation=dict(continuous_holding_not_author_requirement=True,
            separated_limit_contacts_allowed=True,mirror_confirmations_separate_from_held_groups=True,
            source='direct_user_message',new_numeric_threshold=False,new_exact_price_label=False),
        clarification_scope='Correct attribution of the code restriction; preserve all v29 labels.'))
    print('Isolated candidate and input checkpoint ready.')

if __name__=='__main__':main()
