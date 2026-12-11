"""Bind this bounded subset's tests, source interpretations and complete graph."""
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent
F=T/'level_foundation_roles_20261014'


def read(path):return json.loads(path.read_text('utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):return path.relative_to(ROOT).as_posix()
def stamp(value):return datetime.fromtimestamp(value/1000,timezone.utc).isoformat()
def write(name,value):(HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')


def main():
    prior=read(F/'automatic_PN_origins_review.json')
    frozen=read(F/'automatic_PN_origins_diagnostic.json')['full_closed_chart']['result']
    actual=read(HERE/'pn_lineage_diagnostic.json')['full']
    tests=read(HERE/'pn_lineage_test_result.json')
    notes=read(T/'level_revision_20261013/historical_protection_review/source_notes.json')
    sources={k:sha(ROOT/k) for k in prior['source_sha256']}
    for p in [F/'automatic_PN_origins_review.json',F/'automatic_PN_origins_diagnostic.json',
              F/'foundation_source_contract.json',T/'level_revision_20261013/historical_protection_review/source_notes.json',
              ROOT/notes['author_anchor_review']['path']]:sources[rel(p)]=sha(p)
    code={**prior['code_sha256'],rel(F/'automatic_PN_origins.py'):sha(F/'automatic_PN_origins.py')}
    changed=[key for key,value in code.items() if sha(ROOT/key)!=value]
    assert not changed,changed
    for p in [HERE/'pn_causal_lineage.py',HERE/'test_pn_causal_lineage.py',Path(__file__)]:code[rel(p)]=sha(p)
    # Primary quotations are copied with exact source coordinates, not the
    # older lesson's superseded positive LP-strength interpretation.
    contexts=[]
    for item in prior['sources']:
        source=item['source'];path=ROOT/source['path'];lines=path.read_text('utf8').splitlines()
        assert sha(path)==source['sha256']
        contexts.append(dict(id=item['id'],source=source,
            direct_primary_excerpt='\n'.join(lines[source['line_start']-1:source['line_end']]),
            interpretation=item['interpretation'],limits=item['limits']))
    bars=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    baseline={(o['index'],o['kind'],o['price']) for o in frozen['origins']}
    inventory=[]
    for n in actual['nodes']:
        o=n['origin'];key=(o['index'],o['kind'],o['price'])
        inventory.append(dict(node_id=n['id'],origin_index=o['index'],kind=o['kind'],price=o['price'],
            bar_open_UTC=stamp(bars[o['index']]['open_time_ms']),source_local_confirmed=key in baseline,
            status=n['status'],reason=n['reason'],known_at_UTC=stamp(n['accepted_known_at_ms']) if n['accepted_known_at_ms'] else None,
            active_parent=n['active_parent'],attempts=n['attempts']))
    write('pn_lineage_origin_inventory.json',dict(original_local_origins=len(baseline),all_PN_edges=len(inventory),
        source97_outcomes=dict(Counter(n['status'] for n in inventory if n['source_local_confirmed'])),nodes=inventory))
    named=[]
    for index,kind in [(182,'H'),(261,'H'),(449,'L')]:
        n=next(n for n in actual['nodes'] if n['origin']['index']==index and n['origin']['kind']==kind)
        named.append(dict(node=n,contacts=[c for c in actual['contact_role_audit'] if c['node_id']==n['id']]))
    write('pn_lineage_named_contexts.json',dict(contexts=named,precision='Exact wick identity; diagnostic prices never fed as teacher constraints.'))
    outputs={rel(HERE/name):sha(HERE/name) for name in ['pn_lineage_tests.log','pn_lineage_tests_attempt1.log',
        'pn_lineage_test_result.json','pn_lineage_diagnostic.json','pn_lineage_origin_inventory.json','pn_lineage_named_contexts.json']}
    report=dict(schema='isolated_PN_causal_lineage_review_v1',all_checks_passed=tests['passed'] and not changed,
        tests={**tests,'command':'.venv/Scripts/python.exe -B -X utf8 '+rel(HERE/'test_pn_causal_lineage.py'),
               'attempt1':'One test picked the Jan14 HIGH while94509 is its LOW; fixed only the assertion. Attempt1 log retained.'},
        API='discover_PN_lineage(bars, *, as_of_ms, external_origin_events=())',
        counts=actual['diagnostics'],source97_outcomes=dict(Counter(n['status'] for n in inventory if n['source_local_confirmed'])),
        primary_contexts=contexts,latest_author_LP_scope=notes['author_anchor_review'],
        finite_proof=['At most one admission per finite PN node. Suppressed/pending nodes never emit scanner events.',
            'Each independently witnessed ordinary-contact proposal is tried once, or once more at the next close for unresolved LP2.',
            'Internal edges require retained parent known before the actual pierced wick; strict time ordering prevents cycles.',
            'External market facts are a separate admission veto. Retrospective role known by admission is not backdated to wick time.'],
        engineering_assumptions=['PN+later ordinary contact is a conservative research subset, not an author universal minimum.',
            'Dynamic historical boundary persists through ordinary crossings. Global retirement, dominance and competing origin types remain unresolved.',
            'An outward contact is pending for possible LP2 until the next closed bar; this protects lineage, not a new trade condition.',
            'Optional external pending evidence prevents admission without being called confirmed parentage.',
            'External late reclassification after admission blocks the whole combined output rather than implementing an unreviewed revocation algorithm.'],
        limitations=['Only the PN subset of this one frozen BTC chart is checked. Non-PN, limit and mirror foundations are not globally resolved.',
            'Current profile events propose witnesses; every witness is checked on its actual closed prefix. Exhaustive earliest availability is not claimed.',
            'Ordinary tolerance comes from frozen geometry; no new near-miss threshold or positive LP strength is introduced.',
            'Pending means missing eligible evidence, not an author rejection.',
            'Selection and full-chart author-level quality are evaluated separately by the parent agent. No promotion claim is made here.'],
        source_sha256=sources,code_sha256=code,output_sha256=outputs,frozen_dependency_changes=changed,
        production_promoted=False,global_foundation_scope_complete=False)
    write('pn_lineage_review.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],tests=tests,source97_outcomes=report['source97_outcomes'],
                         code_sha256=sha(HERE/'pn_causal_lineage.py'),report_sha256=sha(HERE/'pn_lineage_review.json'))))


if __name__=='__main__':main()
