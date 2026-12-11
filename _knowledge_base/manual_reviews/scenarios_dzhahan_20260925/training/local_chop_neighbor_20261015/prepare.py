"""Isolate a bounded local-chop neighbor selector; preserve prior artifacts."""
from pathlib import Path
import hashlib, json, shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'origin_channel_role_20261015'
Q=T/'level_chop_context_20261014'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    path=OUT/name
    if path.exists():raise FileExistsError(path)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']})
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [BASE/'author_instruction.json',BASE/'source_preferences_v7.json',BASE/'primary_contexts.json',
         BASE/'snapshot.json',BASE/'preselection.json',T/'neighbor_spacing_20261015/primary_context_audit.json']})
    contexts=read(BASE/'primary_contexts.json')
    for c in contexts:
        p=ROOT/c['path'];assert sha(p)==c['sha256']
        assert '\n'.join(p.read_text('utf8').splitlines()[c['line_start']-1:c['line_end']])==c['excerpt']
    write('primary_contexts.json',contexts)
    write('research_contract.json',dict(
        confirmed_author_scope='July10 PN foundation is stronger; July28 is a weak close boundary born in its chop. Both119844.9 and120321 are withdrawn.',
        proposed_operational_subset='Final working selection: lower-scored pure-limit origin directly inside an earlier selected independently confirmed PN foundation chop run, also its own channel boundary enclosing that foundation.',
        required_guards=['Own channel window starts after the parent origin and contains the child origin.',
            'Child has no own PN, inflection, mirror, reinforced-round or higher-timeframe foundation.',
            'Same H/L role, parent already selected, parent strictly stronger, all geometric evidence closed.',
            'Only remove from final working set; do not rerun spacing or alter foundation existence.',
            'Preserve ordinary reactions. A local origin may have a large ordinary reaction.'],
        no_new_numeric_threshold=True,no_price_or_date_veto=True,
        causal_scope='Current-as-of relation; maximum evidence known time is only a lower bound, not a proved early detection timestamp.',
        unconfirmed_generalization='This is an engineering subset under evaluation, not a universal author statement that every local level must be deleted.'))
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__'))
    print('Prepared isolated local-chop neighbor candidate and protected checkpoints.')

if __name__=='__main__':main()
