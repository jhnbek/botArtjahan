"""Verify persisted pointers and hashes after research publication."""
from prepare import OUT,T,ROOT,BASE,read,sha

def main():
    bindings=read(OUT/'artifact_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in bindings.items()),'artifact_hash_mismatch'
    runtime=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in runtime.items()),'runtime_changed'
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()),'prior_input_changed'
    pub=read(OUT/'publication_verification.json')
    assert pub['all_checks_passed'] and pub['research_candidate_promoted']
    assert not pub['production_promoted'] and not pub['active_model_changed'] and not pub['overall_goal_complete']
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        value=read(T/name);old=read(OUT/'source_checkpoint'/name)
        assert value['current_level_research_candidate']==f'{OUT.name}/candidate'
        assert (T/value['current_level_research_candidate']/'engine/independent_limit_foundation.py').is_file()
        assert value['current_level_working_selection']==f'{OUT.name}/result/working_selection.json'
        for key in ['current_model','current_level_preference_source','current_level_role_supervision','current_level_required_evaluators']:
            assert value[key]==old[key],key
        assert value['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md')
        assert value['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
        assert [x.get('id') for x in value.get('tasks',[])]==[x.get('id') for x in old.get('tasks',[])]
    ident=lambda rows:{(x['price'],x['bsu_index'],x['bsu_time']) for x in rows}
    rows=read(OUT/'result/working_selection.json')['selection']
    assert len(rows)==25 and ident(rows)==ident(read(BASE/'result/working_selection.json')['selection'])
    assert read(OUT/'november_research/review.json')['all_checks_passed']
    assert read(OUT/'result/summary.json')['old_Jan14_ordinary_contact_roles_match'] is False
    print(dict(artifact_bindings_verified=len(bindings),unchanged_runtime_bindings=len(runtime),
        current_research_pointers_consistent=True,task_queues_preserved=True,
        final_selection_exact_origins_preserved=25,overall_goal_complete=False),flush=True)

if __name__=='__main__':main()
