"""Check persisted continuation pointers, complete artifact bindings and runtime."""
from prepare import OUT, T, ROOT, BASE, read, sha


def main():
    manifest=read(OUT/'artifact_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in manifest.items()), 'artifact_hash_mismatch'
    runtime=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in runtime.items()), 'runtime_changed'
    source=read(OUT/'source_bindings.json')
    assert all(sha(ROOT/p)==h for p,h in source.items()), 'prior_source_changed'
    published=read(OUT/'publication_verification.json')
    assert published['all_checks_passed'] and published['promoted_as_current_research_candidate']
    assert not published['production_promoted'] and not published['overall_goal_complete']
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        state=read(T/name);before=read(OUT/'source_checkpoint'/name)
        assert state['current_level_research_candidate']==f'{OUT.name}/candidate_march'
        assert (T/state['current_level_research_candidate']/'engine/channel_origin_role.py').is_file()
        assert state['current_level_working_selection']==f'{OUT.name}/result/working_selection.json'
        assert state['current_level_preference_source']==before['current_level_preference_source']
        assert state['current_level_role_supervision']==before['current_level_role_supervision']
        assert state['current_model']==before['current_model']
        assert state['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md')
        assert state['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
        assert [r.get('id') for r in state.get('tasks',[])]==[r.get('id') for r in before.get('tasks',[])]
    rows=read(OUT/'result/working_selection.json')['selection']
    previous=read(BASE/'result/working_selection.json')['selection']
    identity=lambda rs: {(r['price'],r['bsu_index'],r['bsu_time']) for r in rs}
    assert identity(rows)==identity(previous) and len(rows)==25
    print(dict(artifact_bindings_verified=len(manifest),unchanged_runtime_bindings=len(runtime),
               current_research_pointers_consistent=True,task_queues_preserved=True,
               selected_exact_origins_preserved=25,overall_goal_complete=False),flush=True)


if __name__=='__main__':main()
