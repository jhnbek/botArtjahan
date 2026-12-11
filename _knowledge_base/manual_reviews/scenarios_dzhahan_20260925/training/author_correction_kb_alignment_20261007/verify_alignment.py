"""Check author attribution, focused retrieval and preservation of prior work."""
import ast
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from unittest.mock import patch

import correction_context as ctx

OUT,ROOT=ctx.OUT,ctx.ROOT
T=OUT.parent


def main():
    records,contexts,cases=ctx.datasets()
    source_hashes=ctx.validate_source_bytes([records,contexts])
    parsed={}
    quoted=0

    def pointer(path,value):
        if path not in parsed:
            parsed[path]=ctx.read(ROOT/path)
        node=parsed[path]
        for key in value.strip('/').split('/'):
            key=key.replace('~1','/').replace('~0','~')
            node=node[int(key)] if isinstance(node,list) else node[key]
        return node

    def walk(node,path=None):
        nonlocal quoted
        if isinstance(node,dict):
            path=node.get('path',path)
            location=node.get('json_pointer')
            text=node.get('quote',node.get('text'))
            if isinstance(path,str) and path.endswith('.json') and isinstance(location,str) and isinstance(text,str):
                source=pointer(path,location)
                if isinstance(source,str):
                    assert text in source,(path,location,'quote mismatch')
                    offsets=node.get('source_value_substring_offsets')
                    if offsets is not None:
                        assert source[offsets[0]:offsets[1]]==text,(path,location,'substring mismatch')
                    quoted+=1
            for value in node.values():
                walk(value,path)
        elif isinstance(node,list):
            for value in node:
                walk(value,path)
    walk(records)
    checks=[]
    result=ctx.query(scenario=195)
    groups=[r['record']['id'] for r in result['corrections'] if r['domain']=='entries']
    assert set(groups)=={'A21','A22'},groups
    unrelated=[]
    for item in result['corrections']:
        for source in item['record'].get('source_evidence',[]):
            for field in source.get('author_fields',[]):
                ids=field.get('scenario_ids',[])
                if ids and 195 not in ids:
                    assert field['evidence_role']=='related_case_context_not_instruction_for_requested_scenario'
                    unrelated.append(ids)
    checks.append(dict(id='195_attribution',passed=True,selected_entry_groups=groups,related_case_quotes=unrelated))
    assert not ctx.query(scenario=1)['corrections']
    assert ctx.query(scenario=1)['general_author_context']
    checks.append(dict(id='original_case_not_falsely_corrected',passed=True))
    for mapping,allowed in [(result['focused_primary_knowledge_context'],result['corrections']),
                            (result['general_primary_knowledge_context'],result['general_author_context'])]:
        keys={(r['domain'],r['record']['id']) for r in allowed}
        for row in mapping.values():
            assert all((ref['domain'],ref['id']) in keys for ref in row['referenced_by'])
    checks.append(dict(id='focused_and_general_KB_provenance_separated',passed=True))
    by_key={(r['domain'],r['record']['id']):r['record'] for r in records}
    old_level=by_key[('levels','LEVEL-J0097')]
    assert 'LEVEL-J0246' in json.dumps(old_level), '107432 author supersession lost'
    assert ctx.query(search='107432')['corrections']
    checks.append(dict(id='level_correction_chronology_preserved',passed=True))
    bad=deepcopy((records,contexts,cases))
    bad[0][0]['record']['kb_context_ids']=['missing_test_context']
    with patch.object(ctx,'datasets',return_value=bad):
        try:
            ctx.build_index()
        except ValueError as exc:
            assert 'unknown_primary_context' in str(exc)
        else:
            raise AssertionError('unknown KB ID silently accepted')
    checks.append(dict(id='unknown_KB_context_rejected',passed=True))
    real_sha=ctx.sha
    with patch.object(ctx,'sha',side_effect=lambda path:'0'*64 if path==OUT/ctx.FILES[0] else real_sha(path)):
        try:
            ctx.query(scenario=195)
        except ValueError as exc:
            assert 'index_stale' in str(exc)
        else:
            raise AssertionError('changed correction source accepted')
    checks.append(dict(id='stale_index_rejected',passed=True))
    previous=ctx.read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for name,digest in previous['artifacts_sha256'].items():
        p=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert ctx.sha(p)==digest,name
    for name,digest in previous['latest_continuation_code_sha256'].items():
        assert ctx.sha(ROOT/name)==digest,name
    for p in OUT.rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    index=ctx.read(OUT/'context_index.json')
    assert len(index['subjects'])==409
    assert sum(r['individual_author_correction_recorded'] for r in index['subjects'])==64
    entries=ctx.read(OUT/'entries/current_application_checks.json')
    direction=ctx.read(OUT/'direction/verification.json')
    levels=ctx.read(OUT/'levels/validation.json')
    assert entries['all_checks_passed'] and direction['all_checks_passed'] and not levels['source_failures']
    output=dict(utc=datetime.now(timezone.utc).isoformat(),all_checks_passed=True,
        navigation_checks=checks,author_quotes_verified=quoted,current_source_files_verified=len(source_hashes),
        source_sha256=source_hashes,scenario_coverage=409,individual_corrections=64,
        previous_artifacts_preserved=len(previous['artifacts_sha256']),
        previous_code_files_preserved=len(previous['latest_continuation_code_sha256']),
        entry_checks=len(entries['checks']),direction_fresh_checks=direction['fresh_checks'],
        level_registry_records=levels['registry_records'],runtime_modified=False,
        script_sha256=ctx.sha(Path(__file__)),navigation_code_sha256=ctx.sha(OUT/'correction_context.py'))
    (OUT/'verification.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in output.items() if k not in ['source_sha256','navigation_checks']},ensure_ascii=True))


if __name__=='__main__':
    main()
