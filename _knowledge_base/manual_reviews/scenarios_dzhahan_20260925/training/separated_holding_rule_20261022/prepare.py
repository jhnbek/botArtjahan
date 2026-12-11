"""Apply the explicit author correction without editing historical stages."""
from pathlib import Path
import json,hashlib,shutil
from copy import deepcopy
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'distributed_limit_group_20261022'
PARENT=T/'author_origin_salience_20261022/source_preferences_v29.json'
PREFS=OUT/'source_preferences_v30.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('active_inputs_before.json','runtime_before.json'):
        data=read(BASE/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        if name=='active_inputs_before.json':
            for p in [PARENT,*(BASE/'candidate').rglob('*.py'),*(BASE/'result').glob('*.json')]:data[rel(p)]=sha(p)
        write(OUT/name,data)
    if not (OUT/'candidate').exists():shutil.copytree(BASE/'candidate',OUT/'candidate')
    author=dict(verbatim='про непрерывное удержание - убери это правило ,я возможно не так выразился, я имел ввиду  удержание на разных днях, с промежутками и отскоками межлу ними (точно также как и говорится в базе данных)',
        source_kind='direct_user_message',interpretation=dict(
            continuous_holding_requirement_revoked=True,separated_days_gaps_rebounds_allowed=True,
            no_universal_adjacency_or_same_side_interval_requirement=True,
            individual_LP_chop_still_not_confirmation=True,no_new_numeric_threshold=True,
            short_clean_hold_is_optional_episode_not_universal_level_rule=True))
    write(OUT/'author_reply.json',author)
    prefs=deepcopy(read(PARENT));sid='A20261022_SEPARATED_HOLDING_NO_CONTINUITY_REQUIREMENT'
    prefs['sources'][sid]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        source_kind='direct_user_reply',json_pointer='/verbatim',quote=author['verbatim'],verified_verbatim_chat=True)
    prefs['parent_binding']=dict(path=rel(PARENT),sha256=sha(PARENT))
    prefs['version_note']='v30: revoke mandatory uninterrupted holding; ordinary confirmations on separated days and rebounds remain admissible.'
    prefs['author_separated_holding_policy']=dict(source_id=sid,**author['interpretation'])
    write(PREFS,prefs)
    assert all(prefs[k]==v for k,v in read(PARENT).items() if k not in ('sources','parent_binding','version_note'))
    write(OUT/'questions.json',read(BASE/'questions.json'))
    print('Prepared isolated candidate; exact author labels preserved in v30.')
if __name__=='__main__':main()
