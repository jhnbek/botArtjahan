"""Freeze all prior research and the existing desktop before the UI-only edit."""
from common import OUT,T,ROOT,BASE,UI,read,save,assert_bindings

def main():
    assert not (OUT/'runtime_before.json').exists()
    protected={**read(BASE/'protected_inputs.json'),**read(BASE/'manifest.json')}
    runtime=read(BASE/'runtime_before.json')
    assert_bindings(protected);assert_bindings(runtime)
    save(OUT/'protected_inputs.json',protected);save(OUT/'runtime_before.json',runtime)
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',
                   T/'NEXT_MODEL_TASKS.json',UI]:
        target=OUT/'source_checkpoint'/source.name
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
    print('Prior research frozen; only desktop display is an intended existing-runtime edit.')

if __name__=='__main__':main()
