"""Read-only PN callsite inventory; separate current code from frozen artifacts."""
from pathlib import Path
import ast,hashlib,json,re

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
PATTERN=re.compile(r'paranormal|паранорм|\bPN\b|numeric_PN|prior_PN|pn_daily|pn_hourly',re.I)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def relative(p):return p.relative_to(ROOT).as_posix()


def inspect(p):
    text=p.read_text('utf-8-sig');lines=text.splitlines()
    hits=[dict(line=i+1,text=s.strip()) for i,s in enumerate(lines) if PATTERN.search(s)]
    if not hits:return None
    tree=ast.parse(text);functions=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    calls=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call):continue
        name=ast.unparse(n.func)
        if not re.search('paranormal|reviewed_daily_direction_facts|analyze_close_at_extreme',name,re.I):continue
        owners=sorted([f for f in functions if f.lineno<=n.lineno<=f.end_lineno],key=lambda f:f.end_lineno-f.lineno)
        owner=owners[0] if owners else None
        calls.append(dict(line=n.lineno,expression=ast.unparse(n),enclosing_function=owner.name if owner else None,
            enclosing_signature=ast.unparse(owner.args) if owner else None))
    defs=[dict(name=f.name,line=f.lineno,end_line=f.end_lineno,signature=ast.unparse(f.args)) for f in functions
          if any(f.lineno<=h['line']<=f.end_lineno for h in hits)]
    return dict(path=relative(p),sha256=sha(p),hits=hits,PN_related_calls=calls,functions=defs)


def main():
    production_files=sorted((ROOT/'knowledge_bot').rglob('*.py'))+sorted((ROOT/'knowledge_core').rglob('*.py'))+sorted(ROOT.glob('*.py'))
    test_files=sorted((ROOT/'tests').rglob('*.py'))
    production=[r for p in production_files if (r:=inspect(p))]
    tests=[r for p in test_files if (r:=inspect(p))]
    direct=[dict(path=r['path'],sha256=r['sha256'],**call) for r in production for call in r['PN_related_calls'] if call['expression'].startswith('is_paranormal_body(')]
    archives=[]
    for p in sorted((ROOT/'_knowledge_base/manual_reviews').rglob('*.py')):
        if OUT in p.parents:continue
        text=p.read_text('utf-8-sig')
        if PATTERN.search(text):archives.append(dict(path=relative(p),sha256=sha(p),matching_lines=[i+1 for i,s in enumerate(text.splitlines()) if PATTERN.search(s)],
            disposition='immutable_prior_stage_recipe_or_checkpoint_keep_historical_not_live_default'))
    proposed={
      'knowledge_bot/detector_prototype.py':{
        'scope':'shared classifier and older detector/CLI path','changes':['Introduce explicit is_paranormal_range(high,low,author_atr,minimum=1.8), inclusive boundary; do not silently reinterpret opening/closing parameters as high/low.','Change detect_false_breakout_reversal call to latest.high/low; expose range ratio/criterion evidence. Old body helper, if retained for historical reproduction, must be explicitly historical and unreachable from current calculations.'],
        'ATR_risk':'Detector consumes bars_by_tf-provided ATR; caller must provide/verify author formula provenance, not a renamed legacy TR number.'},
      'knowledge_bot/level_structure.py':{'scope':'level origin PN and round-origin strengthening','changes':['paranormal_bar must pass actual high/low to shared range classifier; retained lookback is incoming-context window, not PN size criterion.','Audit atr_series source separately: active discovery currently legacy priorTR14; use versioned author route or explicit author prior scale for PN, never merely range/oldTR.']},
      'knowledge_bot/level_discovery.py':{'scope':'is_paranormal wrapper, basis tags, explanation text','changes':['Wrapper inherits high-low classification through level_structure.','Update description/body threshold source to new author range>=1.8; do not retune inflection, spacing, precision or score weights.']},
      'knowledge_bot/level_selection.py':{'scope':'type-confluence qualification','changes':['Calls paranormal_bar for contact bars; inherits new shared classification and must use author ATR of each subject. No extra confluence vote/weight authorized.']},
      'knowledge_bot/approach_context.py':{'scope':'CLI approach_motion and build_approach_context','changes':['Pass latest.high/low. build_approach_context currently gets atr_at from strict backtest helper (legacyTR14); migrate PN scale to mandatory author prior interval formula.']},
      'knowledge_bot/scn002_strict_kb_backtest.py':{'scope':'runnable historical-style CLI still exposing current defaults','changes':['Update imported threshold/classifier, Params default, actual H/L call, report/help.','Preserve CLI research risk/entry filters; require>=1.8 if configurable stricter PN multiplier remains.','Its atr_at currently legacyTR14 feeds more than PN; isolate named author scale or stage broader scale migration deliberately. Do not claim updating helper alone fixes author ATR.']},
      'knowledge_bot/scn002_spec_driven_backtest.py':{'scope':'approach_features CLI','changes':['Update SpecParams threshold and H/L classifier call; underlying imported atr_at requires same author-scale resolution as strict CLI.']},
      'knowledge_bot/daily_false_breakout_pipeline.py':{'scope':'D1 signal PN and optional H1 widened-zone experiment','changes':['Change both direct calls to H/L. Add/rename range-prior-ATR diagnostic without deleting independently useful body ratio.','Current author path already supplies correct D1 scale and H1 closed_author_atr facade; historical legacy daily mode must remain clearly historical, not a current fallback.','The existence of PN does not activate experimental_pn_widen or authorize changing execution zone.']},
      'knowledge_bot/scenario_close_at_extreme.py':{'scope':'active D1 wick premise and PN accumulation exception','changes':['Classify PN from high-low using shared1.8 helper. Publish paranormal_minimum_range_ATR and full_range_prior_ATR.','Keep directional wick<=10% of real BODY unchanged; a PN bar still needs separate accumulation evidence. PN class and reversal vote are distinct.']},
      'knowledge_bot/scenario_no_reaction_review.py':{'scope':'independent diagnostic bypass at line162','changes':['Replace inline body_atr>=1.6 with shared H/L>=1.8 classification using available priorauthorATR. Rename prior_PN_numeric_1_6_ATR to explicit range criterion field/version.','Do not manufacture a withdrawn PN prerequisite from a new numeric class; retain explicit source-bound no-PN-vote context pending any later author supersession.']},
      'knowledge_bot/scenario_author_direction_review.py':{'scope':'uses extreme.paranormal to validate reviewed opposition','changes':['Inherits new classification through analyze_close_at_extreme; regression145/273/38 and reviewed PN-without-accumulation predicates. No blanket opposite-direction vote from PN alone.']},
      'knowledge_bot/scenario_training_rules.py':{'scope':'training contract metadata and source rule','changes':['Replace body1.6 constant/contract key/currentsource with range1.8 source; retain old contract/artifacts immutable.','Old period14 contract metadata is historical and cannot label current authorATR training as TR14. Separate continuous body-strength source from PN class.']},
      'knowledge_bot/desktop_app.py':{'scope':'visible current methodology text','changes':['Replace body1.6 displayed threshold at line820 with High-Low1.8authorATR. Generic PN buttons/modes remain unchanged.']},
    }
    continuous=[
      dict(path='knowledge_bot/scenario_author_model_features.py',finding='Current author features include signal_body_atr and signal_range_atr separately. No explicit PN1.6 binary feature or is_paranormal_body call found. Changing PN rule does not authorize replacing continuous body features by range features under the same schema.'),
      dict(path='knowledge_bot/scenario_prerequisites.py',finding='Frozen historical feature extractor has impulse_body_tr and separate range features, not PN1.6 classification. Keep frozen schema; do not globally replace1.6/1.8 unrelated values.'),
      dict(path='knowledge_bot/level_evidence_strength.py',finding='Progressive BODY ranking score2.5*r/(r+1.5) is independent of PN; retain unless separately authorized. Updating PN class must not turn this continuous body strength into range strength.'),
      dict(path='knowledge_bot/entry_context.py',finding='Consumes paranormal_bar_to_level, adds no numeric PN detector; inherits corrected upstream value. Distinguish PN class from contextual reversal entry permission.'),
      dict(path='knowledge_bot/train_unified_setup_candidate.py',finding='No direct PN classifier. Rebuild source-bound rule outputs/labels and assess model impact; do not assume retraining is unnecessary merely because feature names stay the same.'),
    ]
    report=dict(schema='global_PN_range18_read_only_inventory_v1',status='inventory_only_no_runtime_change',
      requested_rule=dict(scope='all_current_project_PN_calculations',range='High-Low',minimum_author_ATR=1.8,inclusive=True,
        supersedes='real_body_Open_Close>=1.6',source_at_creation='latest explicit user instruction relayed by root; primary source document to be linked by parent before activation',
        exact_global_user_quote='в будущем для определения пн бара используй информацию из базы и это правило применяться должно ко всем вычислениям, которые есть в проекте'),
      coverage=dict(production_python_files_scanned=len(production_files),test_python_files_scanned=len(test_files),
        production_PN_reference_files=len(production),test_PN_reference_files=len(tests),direct_old_helper_calls=len(direct),independent_inline_PN_computations=1,
        historical_stage_python_matches=len(archives),root_non_python_launchers_numeric_PN_matches=0),
      direct_old_classifier_calls=direct,
      inline_bypass=dict(path='knowledge_bot/scenario_no_reaction_review.py',line=162,expression='numeric_PN = body_atr >= 1.6 if body_atr is not None else None'),
      proposed_current_file_changes=proposed,
      continuous_features_and_indirect_consumers=continuous,
      current_production_references=production,current_test_references=tests,
      historical_reproduction_files=archives,
      immutable_artifact_policy=['Do not edit past model.json, labels, source screenshots, previous PN corrections or SHA-bound reports to make old results look current.','Create new criterion/version/provenance and rerun current checks. Old script/checkpoint copies remain explicitly historical.','V/autonomous_candidate is now an intermediate ATR/piercing prototype with body1.6 PN; keep it frozen and create a new W-derived1.8range candidate rather than rewrite its verified outputs.'],
      meaningful_tests_required=['Exact1.8range boundary, mirrored candle direction, small body/large wick classification, large body versus total-range separation.','No body-only or legacyTR classifier remains reachable in current paths; instrument direct callers with correct author scale.','Malformed/nonfinite/zero/inverted ranges and invalidATR fail closed with no accidental true PN.','Prior subject exclusion/futureOHLC poison; D1/H1 time alignment.','Wick10%-of-body condition unchanged; PN+accumulation can be classifiedPN without opposing reversal vote.','145/273/38 explicit accumulation context and withdrawn no-reaction-PN context remain distinct from numeric classification.','Level origin/round-origin/confluence and CLI reports use same new criterion; immutable historical tests isolated rather than silently reinterpreted.','Replay full current corpus; feature/schema hashes and model state unchanged until an explicitly versioned evaluation/training decision.'],
      active_runtime_modified=False,models_or_labels_modified=False)
    for record in continuous:
        record['sha256']=sha(ROOT/record['path'])
    OUT.mkdir(exist_ok=True,parents=True)
    target=OUT/'pn_inventory.json';target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps(report['coverage']));print('pn_inventory SHA',sha(target))


if __name__=='__main__':main()
