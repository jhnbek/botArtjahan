"""Descriptive selection coverage of strictly source-bound origin facts.

Unreviewed origins, type-only refusals and manual areas without an explicit BSU
never become binary negatives. Retained exact-origin coverage is not an author's
claim that all other origins in that same area are forbidden.
"""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent


def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    dest = OUT/'exact_origin_evaluation.json'
    assert not dest.exists()
    label_path = T/'level_origin_learning_20261014/label_eligibility.json'
    raw_path = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    facts = read(label_path)['facts']
    bars = read(raw_path)['bars']
    origins = {}
    for label in facts:
        info = label['identity']
        key = float(info['wick_price']), info['origin_date'], info['wick_kind']
        assert key not in origins
        origins[key] = label
    sources = {
        'qualified':T/'level_revision_20261013/qualified_experiment/snapshot.json',
        'PN_all':T/'level_foundation_roles_20261014/pn_experiment/snapshot.json',
        'confirmed_PN':OUT/'confirmed_PN_experiment/snapshot.json',
        'lineage':OUT/'lineage_experiment/snapshot.json',
        'mirror_lineage':OUT/'mirror_lineage_experiment/snapshot.json',
    }
    results = {}
    for name, path in sources.items():
        snapshot = read(path)
        selected = {}
        for row in snapshot['selection_audit']:
            if row['decision'] != 'kept': continue
            bar = bars[row['bsu_index']]
            kind = 'H' if float(bar['high']) == float(row['price']) else 'L'
            assert float(bar['high' if kind == 'H' else 'low']) == float(row['price'])
            key = float(row['price']), row['bsu_time'][:10], kind
            selected[key] = row
        positive = []; negative = []
        for key, fact in origins.items():
            if key not in selected: continue
            value = dict(identity=fact['identity'], fact_id=fact['id'], source_record_ids=fact['source_record_ids'])
            (positive if fact['label'] else negative).append(value)
        results[name] = dict(selected_count=len(selected), exact_retained_origins_observed=len(positive),
                             exact_rejected_origins_selected=len(negative),
                             selected_without_exact_binary_label=sum(k not in origins for k in selected),
                             retained_matches=positive, rejected_matches=negative)
    result = dict(schema='source_bound_exact_origin_selection_coverage_v1',
                  positive_source_facts=9, negative_source_facts=66,
                  results=results, whole_strategy_accuracy_claimed=False,
                  omitted_labels_are_not_negatives=True,
                  retained_origin_not_exclusive_price_or_BSU=True,
                  fixed_manual_neighborhood_not_exact_ground_truth=True,
                  production_promoted=False,
                  source_sha256={str(p.relative_to(T)):sha(p) for p in [label_path,raw_path,*sources.values()]})
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print(json.dumps({name:{k:v for k,v in value.items() if not isinstance(v,list)} for name,value in results.items()}))


if __name__ == '__main__': main()
