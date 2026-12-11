"""Final independent source/code/output review; does not run the native selector."""
from pathlib import Path
import ast
import hashlib
import json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=OUT.parents[5]
BASE=T/'author_neighbor_chop_20261029'
checks={};bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8'))
def ck(k,v):checks[k]=bool(v)
def current(d):return all((ROOT/p).is_file() and sha(ROOT/p)==h for p,h in d['source_hashes'].items())

verify=read(OUT/'verification.json')
source=read(STAGE/'source_review/report.json')
public=read(STAGE/'public_report.json')
mechanism=read(STAGE/'mechanism_review/report.json')
before=read(BASE/'result/snapshot.json');after=read(STAGE/'result/snapshot.json')
raw_before=read(BASE/'result/preselection.json');raw_after=read(STAGE/'result/preselection.json')
working=read(STAGE/'result/working_selection.json')
evaluation=read(STAGE/'result/author_evaluation.json')
roles=read(STAGE/'role_evaluation/report.json')
pn_before=read(BASE/'result/historical_PN_context.json');pn_after=read(STAGE/'result/historical_PN_context.json')
bind(OUT/'verify.py');bind(Path(__file__).resolve())
ck('independent55_guard_checks_pass',verify['all_checks_passed'] and len(verify['checks'])==55 and all(verify['checks'].values()))
ck('independent_helper_hashes_current',current(verify))
ck('source_and_mechanism_reports_pass_current',source['all_checks_passed'] and current(source)
   and mechanism['all_checks_passed'] and current(mechanism))
ck('public_all_regressions_pass',public['all_regression_checks_passed'] and all(public['checks'].values()))
ck('public_bindings_current',current(public))
old_files={p.relative_to(BASE/'candidate').as_posix():p for p in (BASE/'candidate').rglob('*.py')}
new_files={p.relative_to(STAGE/'candidate').as_posix():p for p in (STAGE/'candidate').rglob('*.py')}
changed=sorted(k for k in set(old_files)|set(new_files)
               if k not in old_files or k not in new_files or sha(old_files[k])!=sha(new_files[k]))
ck('only_helper_and_selector_seam_changed',changed==['engine/enclosed_local_selection.py','engine/level_selection.py'])
for p in [new_files['engine/enclosed_local_selection.py'],new_files['engine/level_selection.py'],old_files['engine/level_selection.py']]:bind(p)
old_code=old_files['engine/level_selection.py'].read_text(encoding='utf-8')
new_code=new_files['engine/level_selection.py'].read_text(encoding='utf-8')
insertion=('    # A proved PN transition can bound a local held price together with its\n'
           '    # independently established, later mirrored opposite boundary. Keep this\n'
           '    # current-set relation separate from historical reactions and raw existence.\n'
           '    from .enclosed_local_selection import prune_enclosed_local_levels\n'
           '    selected=prune_enclosed_local_levels(bars,selected,records)\n')
ck('exact_final_monotone_seam_only',new_code.count(insertion)==1 and new_code.replace(insertion,'')==old_code)
helper=new_files['engine/enclosed_local_selection.py'].read_text(encoding='utf-8')
constants=[n.value for n in ast.walk(ast.parse(helper)) if isinstance(n,ast.Constant)]
ck('no_author_price_date_or_new_numeric_gap',not any(x in constants for x in
   [114710,111968,117896.7,88560.1,90025,'2025-07-25',3.5,.035]))
ck('687_raw_profiles_and_roles_exact',len(raw_after)==687 and raw_after==raw_before)
ck('fresh_PN_graph_exact_unchanged',pn_after==pn_before)
old_a={r['price']:r for r in before['selection_audit']};new_a={r['price']:r for r in after['selection_audit']}
ck('687_audit_identities_unchanged',len(new_a)==687 and set(old_a)==set(new_a)
   and all((old_a[p]['bsu_index'],old_a[p]['bsu_time'])==(new_a[p]['bsu_index'],new_a[p]['bsu_time']) for p in old_a))
ck('687_strength_scores_exact_unchanged',all(old_a[p]['strength_score']==new_a[p]['strength_score'] for p in old_a))
delta=sorted(p for p in old_a if old_a[p]!=new_a[p])
fields=sorted(k for k in set(old_a[114710])|set(new_a[114710]) if old_a[114710].get(k)!=new_a[114710].get(k))
ck('only114710_decision_and_relation_changed',delta==[114710.] and fields==['decision','enclosed_local_relation','reasons'])
old_kept={p for p,r in old_a.items() if r['decision']=='kept'};new_kept={p for p,r in new_a.items() if r['decision']=='kept'}
ck('19_to18_no_new_admissions',len(old_kept)==19 and len(new_kept)==18 and old_kept-new_kept=={114710.} and not new_kept-old_kept)
ck('accepted_controls_preserved',{100688.,94000.,71805.2,97963.2,85211.1,65770.,62216.4,90025.,107432.6}<=new_kept)
ck('old63770_and88560_exclusions_preserved',new_a[63770]['decision']=='rejected' and new_a[88560.1]['decision']=='rejected')
ck('working_export_matches_audit_asof',working['selection']==[r for r in after['selection_audit'] if r['decision']=='kept']
   and working['selection_count']==18 and working['as_of_ms']==after['as_of_ms']==before['as_of_ms'])
relation=new_a[114710]['enclosed_local_relation']
ck('global_relation_indices_match_independent_proof',relation==verify['actual_global'])
ck('geometry_and_current_availability_separate',relation['geometry_known_index']==330 and relation['known_index']==700
   and relation['historical_selection_at_geometry_time_claimed'] is False)
ck('v36_all_current_constraints_and_roles_pass',evaluation['passes_all_author_constraints'] is True and all(roles['checks'].values()))
ck('downstream_returned_levels_unchanged',after['levels']==before['levels'])

report=dict(schema='independent_enclosed_neighbor_review_v1',all_checks_passed=all(checks.values()),checks=checks,
    independent_guard_count=55,approved_for_research_candidate=all(checks.values()),
    universal_neighbor_rule_validated=False,production_promotion_reviewed=False,
    result=dict(raw_count=687,before_working=19,after_working=18,removed=[114710.],added=[],
        audit_changed=delta,changed_target_fields=fields,current_v36_passes=evaluation['passes_all_author_constraints'],
        all_historical_profiles_scores_roles_unchanged=True),
    substantive_assessment=[
        'The original nearest-older-only proposal lacked a shared structural relationship. The implemented helper additionally proves an independently confirmed other boundary before the PN, its preceding ordinary confirmation, a directional PN body crossing and a later opposite ordinary confirmation.',
        'The child exact index/kind/quote is native own chop of the PN parent; every physical bar of every credited child reaction must remain in closed own chop and straddle that parent. A later independent departure outside that scope invalidates the relation.',
        'Late native held support remains real and must stay strictly inside the same two prices. Independent PN/inflection/HTF/mirror-group/limit-recovery/own-channel/round foundations bypass this bounded filter.',
        'The filter observes adjacent current selected levels, checks that both witnesses are older, and removes a subset only. It neither reruns spacing nor revives a previously rejected alias.',
        'This conjunction plausibly tests the source distinction between a substantive boundary transition and a locally held price inside it. It remains an engineering hypothesis, not a verbatim universal author condition.'
    ],
    important_limits=[
        'Reviewer reproduced only the pure final postfilter on the saved19 and55 meaningful guards; the parent-owned fresh701-bar public replay is inspected and hash-bound, not independently rerun.',
        'Native profile/proof producers supply ordinary roles, PN/inflection confirmation and held support. The helper is not a general validator for fabricated external records.',
        'Geometric evidence closes at global330, while the actual selection relation is current-cutoff global700. No Jul25 working-availability claim and no renaming of historical C01 are made.',
        'Passing v36 and this current687/19 population does not establish behavior across all future markets or all accepted local-level families. Later standalone evidence should be reviewed through the existing protected routes and outside-chop departure escape.',
        '90025 over88560.1 is not newly solved by this pattern; its existing refusal is preserved. The code does not imply a universal PN-over-limit rank or a ban on every middle level.'
    ],source_hashes=bindings)
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),source_bindings=len(bindings),
    failures=[k for k,v in checks.items() if not v],sha256=sha(OUT/'review.json')),ensure_ascii=False))
if not report['all_checks_passed']:raise SystemExit(1)
