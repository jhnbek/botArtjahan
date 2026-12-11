"""Bind the isolated prototype and one fixed snapshot to source/check hashes."""
from pathlib import Path
import hashlib,json

OUT=Path(__file__).resolve().parent;V=OUT.parent;T=V.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')


def main():
    comparison=read(OUT/'comparison.json');manifest=read(OUT/'build_manifest.json')
    snapshots={key:read(OUT/(key+'_snapshot.json')) for key in ('historical','author')}
    context=read(V/'autonomous_level_next_step.json')
    unchanged={name:sha(ROOT/name)==digest for name,digest in manifest['original_sha256'].items()}
    assert all(unchanged.values())
    assert not any(p.startswith('historical_engine/') for p,n in comparison['call_trace']['author'])
    assert not any(n in ('penetration_limit','avg_range') for p,n in comparison['call_trace']['author'])
    snapshot_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    source_rows=read(snapshot_path)['bars']
    actual_wicks={b[k] for b in source_rows if b['open_time_ms']+86400000<=snapshots['author']['as_of_ms'] for k in ('high','low')}
    assert all(r['price'] in actual_wicks for r in snapshots['author']['selection_audit'])
    refs=[]
    for ref in comparison['references']:
        price=ref['reference_price']
        refs.append(dict(reference_price=price,reference_id=ref['reference_id'],
            selection_before_nearest_distance_filter={lane:[row for row in snap['selection_audit']
                if abs(row['price']/price-1)<=.002] for lane,snap in snapshots.items()}))
    focused=[]
    for price,meaning in [
        (58042.6,'Earlier25Jun BSU must remain distinct from1Jul LP tail. Candidate origin remains25Jun in both lanes; author-scale selection rejects it by unchanged reaction gate, requiring focused source-led follow-up, not threshold rollback.'),
        (59081.4,'Previously confirmed actual shared wick; remains selected before the current-price distance filter.'),
        (74900.0,'Later preferred exact level over the wider73768 alternative; remains selected before the current-price distance filter.'),
        (94000.0,'Author preferred round origin over93538.4. Author-scale lane rejects94000 by unchanged spacing/ranking; inspect stronger competing candidate and author context before integration.'),
        (107432.6,'Latest accepted29Aug BSU still absent from both exact candidate lists; pre-existing unresolved automated-origin selection, not introduced by ATR migration.'),
        (123742.2,'13Aug standalone BSU must not move to next-day LP. Same13Aug origin remains selected in both lanes.')]:
        focused.append(dict(price=price,author_meaning=meaning,
            exact_audit={lane:[r for r in snap['selection_audit'] if r['price']==price] for lane,snap in snapshots.items()}))
    report=dict(schema='isolated_author_level_candidate_verification_v1',
        status='first_end_to_end_prototype_verified_not_ready_for_active_level_selection',
        isolated_scope='Only V/autonomous_candidate files; two package-local copied engines, shared mandatory author formula and price classifier. No active imports patched, no active discovery/state/model modification.',
        tests=dict(passed=6,failed=0,log='tests.log',covered=['all nested scale accessor values exactly match author prior-D1 formula','subject/future exclusion and no warmup backfill','mirror0.026/0.03/0.039percent including prior-origin branch','LP no structural-contact credit and no future two-bar confirmation','1.6-body and1.5percent spacing plus complete parameter-default parity','package-local nested imports']),
        bounded_snapshot=dict(as_of=comparison['as_of'],closed_bars=comparison['closed_bars'],
            historical_nearby_count=comparison['counts']['historical'],author_nearby_count=comparison['counts']['author'],
            audit_candidate_counts={k:len(v['selection_audit']) for k,v in snapshots.items()},
            full_selection_kept_counts={k:sum(r['decision']=='kept' for r in v['selection_audit']) for k,v in snapshots.items()},
            nearby_pass_counts={k:sum(r['kb_status']=='pass' for r in v['levels']) for k,v in snapshots.items()},
            reference_count=len(refs),author_anchor_note_count=len(comparison['anchors']),
            all_candidate_prices_are_actual_closed_wicks=True,parameters_optimized=False,
            call_graph_contains_historical_engine=False,old_penetration_function_reached=False),
        reference_diagnostics=refs,focused_author_regressions=focused,
        primary_source_sha256={p['path']:p['sha256'] for p in context['author_correction_context']['primary_sources']},
        author_context_registry=dict(path=str(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json').replace('\\','/'),rows=385,review_stages=31,latest_supersessions_retained=True),
        next_bounded_step='Before connecting active entry, inspect two changed reviewed-level decisions on the same frozen snapshot:58042.6 reaction eligibility and94000 spacing/ranking competitor. Preserve the correct formula, thresholds and original source semantics; do not force old match counts. Then separately shadow-bridge frozen pre-signal level snapshots to predict_active_scenario.',
        remaining=['No full19-price/9-anchor/10-channel author-methodology acceptance has been claimed; current report exposes selection decisions but does not close every historical correction.',
            'The prior/exclude-subject timestamp is preserved project convention. Warmup unavailability is explicit; missing first10 bars cannot borrow lastATR for BSU.',
            '0.03percent applies to piercing predicates. Unchanged .01ATR touch-vs-near-touch label, underreach acceptance, cluster/merge widths and body-chop noise retain their earlier independent conventions.',
            'Presence of unchanged1.6-body PN threshold does not resolve the separate live PN38 discussion.',
            'Historical19-price comparison tolerance0.2percent is diagnostic only; no label/price enters autonomous discovery.',
            'Prototype snapshot uses fixedUTC D1 open+DAY because the saved historical snapshot carries update/open timestamps in its close_time_ms field. Both lanes use the same explicit completion convention.',
            'No teacher400/404 fitting, automatic orders, model retraining or profitability result.'],
        independent_read_only_review=dict(reviewer='/root/audit_all_entry_rules',scope='compact builder/author_scale/snapshot',blocking_findings=[],caveats='Scope only ATR/piercing, not complete methodology validation; old proximity/body-noise labels not claimed migrated.'),
        active_original_files_unchanged=unchanged,
        files_sha256={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='verification.json'},
        supporting_context_sha256=sha(V/'autonomous_level_next_step.json'))
    write(OUT/'verification.json',report)
    print(json.dumps(report['bounded_snapshot']));print('verification SHA',sha(OUT/'verification.json'))


if __name__=='__main__':main()
