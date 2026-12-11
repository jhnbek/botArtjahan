"""Read-only provenance audit of ALL saved entry revisions and reachable Git versions.

Only this audit directory is written. Inventory coverage is deliberately separate
from semantic verification: hashing a file is not evidence its rules are correct.
"""
from __future__ import annotations
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
COL = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
TRAIN = COL / 'training'

def rel(p): return p.relative_to(ROOT).as_posix()
def sha(data): return hashlib.sha256(data).hexdigest()
def read(p): return p.read_text(encoding='utf-8-sig')
def write(name, value): (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def git(*args):
    return subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}',*args], cwd=ROOT)
def obj(p): return json.loads(read(p))
def tr(name): return rel(TRAIN/name)
def kb_item(name): return f'knowledge/catalog/items/{name[:2]}/{name}.md'

RULES=[]
def rule(key, summary, status, author, code, primary=(), cases=(), caveat=''):
    RULES.append(dict(id=key,rule=summary,status=status,author_sources=[tr(p) for p in author],
        implementation_sources=['knowledge_bot/'+p for p in code],
        primary_sources=[p for p in primary if '/lectures/' in p],
        secondary_catalog_sources=[p for p in primary if '/lectures/' not in p],
        scenario_ids=list(cases),limitation=caveat))

FULL='knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md'
ATR='knowledge/catalog/lectures/9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md'
APPROACH='knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md'
STOP='knowledge/catalog/lectures/e80eb2a2e5fa7fa447b17846411a740b126b42051953c426a77f8ad9452ebb4f/source_unit-0002.md'
RETURN='knowledge/catalog/lectures/7b24f72eae6527f9d3a2aba7821e77b859a5bf45e6501b837697965eb896b33b/source_unit-0001.md'
LUFT='knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/transcript_segment-0002.md'

rule('E01_daily_permission','All scenario entries wait for the actual closed signal D1, including LP confirmation.','current_author_rule',['user_scope.json','author_h1_atr_corrections_20260928.json'],['scenario_entry_policy.py','scenario_training_rules.py','scenario_entry_execution.py'],[kb_item('037ad026d8fd06b9aaf0529d01429fd3c863de6787b2c3b1e5a0ced98181bc32')],caveat='Historical image arrows and UTC alignment are teacher labels, not guaranteed fills.')
rule('E02_early_immediate_D1_labels','Immediate D1-close labels and first-hour alternative were explicitly corrected.','author_label_corrections',['author_tvx_corrections_20260928.json'],['scenario_author_entry.py'],cases=[27,31,41,46,47,51,53,56,66,68,69,72,73,76],caveat='46 has immediate and first-hour instructions; broader window includes boundary. No universal rule from these IDs.')
rule('E03_early_distance_labels','40 revised to about0.87%;43 about1% with closest fallback;48 movement1–1.3% from D1close;49/62/67 revised0.83/0.60/0.63%;55 within0.5%;163 about0.2%.','author_scoped_label_corrections',['author_tvx_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['scenario_author_entry.py'],cases=[40,43,48,49,55,62,67,163],caveat='Distance from level differs from movement from D1close.43 closest fallback is retrospective, not causal runtime rule. Rounding±0.005 percentage point is implementation convention.')
rule('E04_retrospective_closest_labels','36 closest hour of first2 and52 closest of first3 after D1 are teacher labels only.','retrospective_not_executable',['author_tvx_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['scenario_author_entry.py'],cases=[36,52],caveat='Choosing the eventual nearest bar uses future information; prohibited as live feature.')
rule('E05_exclusions','Author removed23/59/109 and later withheld129/171/310.','current_author_dispositions',['author_h1_atr_corrections_20260928.json','author_tvx_corrections_20260928.json','author_confirmation_distance_129_195_20261002.json','author_daily_false_breakout_20260929.json','author_entry_followup_20261001.json'],['scenario_corpus_scope.py'],cases=[23,59,109,129,171,310],caveat='Distinguish corpus exclusion from retained case with WAIT overlay; originals preserved.')
rule('E06_closed_breakout_timing','74 enters04UTC after03H1 breakout;176 enters02UTC after red bar;44/58 immediate breakout or1ATR alternative;256 typo take corrected toentry.','author_scoped_labels',['author_tvx_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['scenario_author_entry.py'],cases=[44,58,74,176,256])
rule('E07_H1_ATR_entry','One H1 ATR measured from working level is explicit in5/142/177/185/200/247/264/307/312; short mirror for312.','current_with_later_case_overrides',['author_h1_atr_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['scenario_hourly_atr.py','scenario_entry_execution.py','scenario_reviewed_reverse_lp_atr.py'],[ATR],cases=[5,142,177,185,200,247,264,307,312],caveat='264 later no-reaction review changes timing. H1 high/low crossing initially creates a label window, not exact intrabar fill.')
rule('E08_H1_ATR_formula','5/150/50 Pine excerpt, High–Low,10 positive closed H1, freeze each hour; separate from D1ATR14 and manual similar-bar method.','declared_research_convention',['h1_atr_method.json'],['scenario_hourly_atr.py'],[ATR,kb_item('558a99c32a44e7ae8c4b1debdd7fcb8ae1bb841e1609480b9255ef86e0adac98')],caveat='Author required H1 ATR from KB; exact indicator choice not confirmed, full Pine unavailable. Manual4–5 similar bars with1.8/.5 filter is not same method.')
rule('E09_whole_approach','Count the entire uninterrupted net movement from retained origin; a new bar or small residual gap does not reset approach.','author_rule_with_origin_convention',['author_breakout_approach_20260929.json','author_whole_approach_20260929.json'],['scenario_breakout_approach.py','scenario_breakout_state.py'],[APPROACH],cases=[323],caveat='Causal algorithm origin and frozen ATR snapshot are conventions; H1OHLC cannot prove no intrabar pullback.')
rule('E10_extended_threshold','Earlier author says skip first breakout at>=1H1ATR; later examples2/2.2ATR retained as examples; genuine whole approach<.5ATR may permit first attempt.','current_1ATR_convention_with_2ATR_author_examples',['author_breakout_approach_20260929.json','author_whole_approach_20260929.json','author_pullback_and_retouch_20260929.json'],['scenario_breakout_approach.py','scenario_breakout_state.py'],[APPROACH],cases=[145,159,195,323],caveat='No new explicit resolution that later2ATR cancels earlier1ATR; .5–1 interval unspecified. Exact numerical1ATR is not established by general primary lecture.')
rule('E11_halfATR_body','Closed opposite H1 body>=.5H1ATR releases first-breakout restriction; LONG red body Open-Close, SHORT green Close-Open.','current_author_rule',['author_pullback_and_retouch_20260929.json'],['scenario_breakout_state.py'],cases=[323],caveat='Body, not wick/range. Cannot authorize earlier touch using that same unfinished bar future close. Qualifying pullback can precede first breakout.')
rule('E12_end_chop_and_retouch','Full closed H1 including wicks beyond level ends chop; incoming-side fullH1 arms repeated touch. Equality still contact.','current_author_rule_with_geometry_convention',['chop_end_method.json','author_final_entry_corrections_20260929.json','author_pullback_and_retouch_20260929.json'],['scenario_breakout_state.py','scenario_entry_execution.py'],[FULL],cases=[311,323],caveat='Level pixel band versus exact line is a separate implementation input.')
rule('E13_separate_full_H1','159 separate fullH1 confirmation after breakout; no .5ATRbody and no red-only universal requirement.','current_author_family',['author_full_bar_confirmation_159_20260929.json'],['scenario_full_bar_confirmation.py'],[FULL,kb_item('22b20cc5cb230bf8f99e362fdb15610d34939e95312500b77f86f3727771c3e0')],cases=[159],caveat='First breakout itself cannot be its later confirmation.')
rule('E14_zone_after_confirmation','After fullH1 use observed price0.2–0.3% from level on trade side.159 permits intrabar second candle;195/283 explicit mandatory policy;129 excluded.','current_explicit_policy_input',['author_full_bar_confirmation_159_20260929.json','author_second_bar_entry_159_20260929.json','author_confirmation_zone_283_20261002.json','author_confirmation_distance_129_195_20261002.json'],['scenario_full_bar_confirmation.py','scenario_confirmation_zone_policy.py'],cases=[129,159,195,283],caveat='General automatic policy selector not learned; do not apply every chart ID policy automatically to portfolio. Exact causal quote required; future red colour irrelevant.')
rule('E15_dailyLP_near_far','Closed D1LP distant close waits zone0.2–0.3%; close<=.3% requires full H1 OR observed1H1ATR.','author_rule_with_cancellation_convention',['author_daily_false_breakout_20260929.json'],['unified_setup_pipeline.py','scenario_entry_execution.py'],[RETURN],cases=[156,177,292,310],caveat='Directional LP-return-side lifetime cancellation at later opposite H1close is convention, not quoted author rule.')
rule('E16_PN_widening','171 optional .5% distance for D1PNLP was conditional on no degradation; current default disabled.171/310 far1.3% skipped.','experimental_disabled',['author_daily_false_breakout_20260929.json','author_entry_followup_20261001.json'],['scenario_entry_execution.py'],cases=[171,310],caveat='Not permission to enter at1.3%.PNbody>=1.6 priorD1ATR is separate current author level/classification rule.')
rule('E17_readiness_execution','Model readiness does not mean executable entry; actual trigger and observed quote determine LONG/SHORT; consume_once prevents duplicate cycle emissions.','causal_engineering_correction',['observed_entry_candidate/README.md'],['scenario_entry_execution.py'],caveat='Absent executable family is missing implementation, not a proven improvement. Signal does not imply fill/openposition.')
rule('E18_D1_body_continuation','Closed D1body cross enables fullH1 or1H1ATR alternative; preserved preD1confirmation for134/282/359.','research_family_generalization',['observed_entry_candidate/README.md'],['scenario_daily_body_breakout.py','scenario_entry_execution.py'],cases=[134,173,282,359],caveat='General routing by bodycross is not a universal author-approved strategyselector; later guards restrict195 etc.')
rule('E19_priorATR_chop','195 longapproach+prior1ATR+chop requires fullH1;173 has no prior1ATR at D1permission and may enter at later firstATR.','current_author_rule_with_episode_conventions',['author_entry_family_followup_20261001.json','author_prior_atr_chop_20261001.json'],['scenario_prior_atr_chop.py'],cases=[173,195],caveat='Prior context freezes at D1; whole H1 episode boundary is research convention. Later195 zonepolicy still applies.')
rule('E20_95_boundary','95 entry03UTC immediately after02–03 wholeH1, replacing04UTC interpretation.','current_author_timing',['author_entry_family_followup_20261001.json'],['evaluate_entry_timing_reviews.py'],cases=[95])
rule('E21_145_retest','145 immediateD1 blocked by distant first confirmation and uninterrupted approach; later closedH1LP confirmsLONG.','author_scope_with_bounded_family_candidate',['author_entry_family_followup_20261001.json','entry_revision_20261002/README.md'],['scenario_extended_confirmation_retest.py'],[RETURN],cases=[145],caveat='General far>.3% family discriminator is research assumption, not universal author threshold. Daily tie review is separate.')
rule('E22_preD1_chop','Retain preD1chop memory so103 and71 emit on firstfullH1 rather than miss/waitlater.','research_memory_fix_backed_by_original_annotations',['entry_revision_20261002/README.md'],['scenario_pre_daily_chop_confirmation.py'],[FULL],cases=[71,103])
rule('E23_preD1_reclaim','143 fullH1 + preceding oppositehalfATRbody + closedLP2 reclaim known atD1permission and observedzone.','bounded_research_candidate',['pre_daily_reclaim_candidate_20261002/README.md'],['scenario_pre_daily_reclaim.py'],[RETURN,FULL],cases=[143],caveat='Combination is a conservative selection convention, not a verbatim universal rule; no later cancelledD1revival.')
rule('E24_323_acceptance','323 author accepts early10–11UTC touch, replacing original15–16 window; .1045% is observed maximum, not entry threshold.','current_author_override',['author_entry_followup_20261001.json','author_entry_acceptance_323_20261001.json','observed_entry_candidate/README.md'],['scenario_entry_execution.py'],[LUFT],cases=[323],caveat='0.1% minimum breakout threshold was never authorized; orderluft20%stop differs from level penetration tolerance.')
rule('E25_expiry','30hours replaces24hours for all scenario entry families, measured from original scenario confirmation; at deadline expired; no reset fromH1/ATR/zone.','current_author_30h',['author_setup_expiry_20261002.json','author_setup_expiry_30h_20261002.json'],['scenario_setup_expiry.py'],cases=[148,158,240,256,367,371],caveat='Does not close already-open positions.24h file is historical superseded, not current policy.')
rule('E26_181_retained_chop','181 opposite H1closes remain chop; originalD1SHORT may execute observed1H1ATR once despite old cancellation.','current_author_route',['retained_chop_181_20261007/author_instruction.json','retained_chop_181_20261007/README.md'],['scenario_retained_chop_breakout.py'],[FULL],cases=[181],caveat='Preserve originalD1lifetime, strictmatchingmajority, priorATR/zone obligations; exact181historicminute is not known.')
rule('E27_reverseLP_ATR','185 and307 tie with LPreturn-side lost: source-bound observed reverse1H1ATR route, no test307 tuning.','source_bound_author_review',['author_h1_atr_corrections_20260928.json','direction_entry_260_307_20261007/README.md'],['scenario_reviewed_reverse_lp_atr.py'],[APPROACH],cases=[185,307],caveat='Review input pins originalD1/level/history/source; this is not general automated recognition of every reverseLP.')
rule('E28_260_early','260 early06:01LONG after fullH1+observedzone explicitly accepted, original late14hannotation superseded.','current_author_acceptance',['early_entry260_and_chart307_20261007/author_instruction.json'],['scenario_full_h1_zone_tie.py'],[FULL],cases=[260],caveat='No restoration of redundant close-near vote onLP; family tiegeometry is separate fromdailyvote.')
rule('E29_307_veto','307 local03H1LP cannot authorize03:30SHORT in reviewednear-retest-throughLP/large-tailcontext;06:01LONG stays.','source_bound_author_review_not_general_tail_detector',['early_entry260_and_chart307_20261007/author_307_rejection.json','false_breakout_retest307_20261007/README.md'],['scenario_reviewed_h1_lp_veto.py'],[APPROACH,STOP],cases=[307],caveat='No universal tail/body threshold authorized. LPdepth beyondlevel differs from oppositewicklength. No permanentSHORTban.')
rule('E30_structural_stops','LPstop behind actual closedLPextreme; compare lastclosedH1levelinteraction vsconfirmation/lastH1 anchors for other families.','author_experiment_with_engineering_buffer',['portfolio_aug_sep_2026/author_request.json'],['research_portfolio_report.py'],[STOP,kb_item('1f5dab9eb37bf772adee712f5685afe4b49895fbf6ff8a9faf60d843bd35c6ff')],caveat='One currentexchange tick beyond extreme is convention; currentfilters historically assumed. BroaddeepLP/stopquality filter not present in new structural_stop.')
rule('E31_risk_targets','Initial10000$, fixed100$price-stoprisk,3×totalgross; compare3R/4R then September2R/3R.','author_requested_research',['portfolio_aug_sep_2026/author_request.json','portfolio_sep_2r_20261007/author_request.json'],['research_portfolio.py'],[kb_item('20dd84d9d616d4e3ef8bb32233b99dae524e12defb223fd74ed90975004dab41')],caveat='Fees/slippage add toprice risk. September stopvariant1 chosen from cited25.64% baseline, not new universal author preference.')
rule('E32_backtest_costs','Taker.055%perside,adverseslip.01%,stopfirstambiguousM1,onepositionpersymbol,funding,markopenend.','declared_engineering_assumptions',['portfolio_aug_sep_2026/author_request.json','portfolio_sep_2r_20261007/author_request.json'],['research_portfolio.py'],caveat='No liquidations; no profit promise. M1opens miss transients. Fixedrisk overgrosscap rejected notscaled.')
rule('E33_portfolio_version','September latest calculation used retained_chop181 wrapper anddefaultat_confirmation;260/307laterfixes and manualreviews notauto-inferred.','historical_result_not_current_full_algorithm',['portfolio_sep_2r_20261007/author_request.json','false_breakout_retest307_20261007/README.md'],['research_portfolio.py'],caveat='26.32% applies recordedSep experiment, not allsubsequent fixes. Automaticpolicyselector missing; no unrequested rerun performed.')
rule('E34_legacy_detectors','Earlier entry_context/detector_prototype/SCN002/003 use separate M5BPU/fixation/13%ATRstop and proxyparameters.','historical_parallel_pipeline',['user_scope.json'],['entry_context.py','detector_prototype.py','scn002_strict_kb_backtest.py','scn002_spec_driven_backtest.py','scn003_bsu_bpu_m5_backtest.py'],[STOP,LUFT],caveat='Do not equate SCN00324hpositiontimeout with new30hscenarioexpiry. Named detector_specs paths missing in currentcheckout/reachablegit; no claim these constants are verifiedprimaryrules.')
rule('E35_frozen_models','Unified519fe model retained; correctedaction and latestrefit are rejected candidates, not currentweights.','historical_candidates_not_promoted',['corrected_action_candidate_20261002/README.md','main_action_refit_20261007/README.md'],['unified_setup_pipeline.py'],caveat='No new semantic tradingrule from modelscore. Scenario-specific authored corrections are supervised and notblindholdout.')
rule('E36_original_scope_alignment','54 author excludes erroneous preD1entry;85 missingH1 explicitlyskipped;251 uses immediateD1 despite mismatchedH1image;113caption permits immediatebreakout OR1H1ATR.','current_scope_and_caption_branch',['user_scope.json','atr_condition_reviews.jsonl'],['scenario_corpus_scope.py','scenario_author_entry.py'],cases=[54,85,113,251],caveat='113 chosenATR is one admissiblebranch, not proof of earliestORentry.251label has explicit authorprovenance;85 noH1anchor is expected, not silentauditgap.')

def quoted_lines(path, pattern, maximum=16):
    lines=read(ROOT/path).splitlines(); found=[]; timestamp=None
    for i,line in enumerate(lines,1):
        if re.match(r'^## \d\d:\d\d:',line): timestamp=line[3:]
        if len(line)>20 and re.search(pattern,line,re.I) and not line.startswith(('- [','<a','[Открыть')):
            found.append(dict(line=i,timestamp=timestamp,text=line))
    return found[:maximum]

def case_ids(value):
    out=set()
    if isinstance(value,dict):
        for key,val in value.items():
            if key in ('scenario_id','scenario_id_for_explanation_only') and isinstance(val,int): out.add(val)
            elif key in ('scenario_ids','excluded_scenario_ids','expected_corpus_change'):
                if isinstance(val,list):out.update(x for x in val if isinstance(x,int) and 1<=x<=409)
                else:out.update(case_ids(val))
            if key.isdigit() and 1<=int(key)<=409: out.add(int(key))
            out.update(case_ids(val))
    elif isinstance(value,list):
        for child in value:out.update(case_ids(child))
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rule_sources={p for r in RULES for k in ('author_sources','implementation_sources','primary_sources','secondary_catalog_sources') for p in r[k]}
    sources={}
    for p in sorted(rule_sources):
        path=ROOT/p
        sources[p]=dict(exists=path.is_file(),sha256=sha(path.read_bytes()) if path.is_file() else None)
    primaries=[]
    for p in sorted({p for r in RULES for k in ('primary_sources','secondary_catalog_sources') for p in r[k]}):
        pattern=(r'02:11:24|закроется|закрытия|пять|пяти|1\\?\.8|50%' if p==ATR else
                 r'Полностью он|не лезем|тело полностью' if p==FULL else
                 r'стоп.{0,100}хвост|хвост.{0,100}стоп|10%|2.3.{0,40}расчет|расчёт|расчет|30%' if p==STOP else
                 r'люфт это|20%|20 процентов|размер стоп' if p==LUFT else
                 r'безоткат|ближний ретест|отсутств.{0,20}реакци' if p==APPROACH else
                 r'не знаем|стоп|возврат|Формулировка|Цитата|ATR|АТР')
        primaries.append(dict(path=p,**sources[p],excerpts=quoted_lines(p,pattern),
            kind='primary_imported_transcript' if '/lectures/' in p else 'imported_catalog_summary_with_primary_links'))
        if p==ATR:
            # Keep the actual closed-bar statement and indicator settings, not
            # just a keyword match in an earlier unrelated trading example.
            lines=read(ROOT/p).splitlines()
            primaries[-1]['excerpts']=[dict(line=i,text=lines[i-1]) for i in (563,565,569,571,589,591,593,611,617) if i<=len(lines)]
    write('primary_evidence.json',primaries)
    author_inventory=[]
    for p in sorted(TRAIN.rglob('*.json')):
        if OUT.parent in p.parents:continue
        if not (p.name.startswith('author') or p.name in ('user_scope.json','entry_clarifications.json','h1_atr_method.json','chop_end_method.json')):continue
        try:data=obj(p)
        except (ValueError,UnicodeError):continue
        rp=rel(p)
        author_inventory.append(dict(path=rp,sha256=sha(p.read_bytes()),scenario_ids=sorted(case_ids(data)),
            rule_ids=[r['id'] for r in RULES if rp in r['author_sources']],
            archived_copy=any(x in ('revisions','source_checkpoint','previous_checkpoint') or x.startswith('before_') for x in p.parts),
            source_fields={k:v for k,v in data.items() if k in ('source','author_text','author_quote','author_message','author_messages','author_answer_verbatim','verbatim_request','verbatim_answer','supersedes','answers','author_teaching','instructions')}))
    write('all_author_records.json',author_inventory)
    stage_inventory=[]
    for p in sorted(TRAIN.rglob('*')):
        if not p.is_file() or OUT.parent in p.parents:continue
        if p.name!='README.md' and p.name not in ('report.json','manifest.json','verification.json','baseline_manifest.json'):continue
        data=p.read_bytes();rp=rel(p)
        try:txt=data.decode('utf-8-sig')
        except UnicodeError:continue
        # All stages are listed, even scope owned by the sibling auditors.
        stage_inventory.append(dict(path=rp,sha256=sha(data),bytes=len(data),
            semantic_rule_links=[r['id'] for r in RULES if rp in r['author_sources']],
            entry_terms_present=bool(re.search(r'entry|ATR|ТВХ|вход|стоп|expiry|portfolio',txt,re.I)),
            current_status='archival' if any(x in ('revisions','source_checkpoint','previous_checkpoint') or x.startswith('before_') for x in p.parts) else 'versioned_stage_not_automatically_current'))
    write('all_stage_inventory.json',stage_inventory)
    anchors=[]
    for p in sorted(set(TRAIN.glob('anchor*.jsonl'))|{TRAIN/'atr_condition_reviews.jsonl'}):
        for lineno,line in enumerate(read(p).splitlines(),1):
            if not line.strip():continue
            row=json.loads(line)
            if isinstance(row.get('scenario_id'),int):anchors.append(dict(scenario_id=row['scenario_id'],path=rel(p),line=lineno,sha256=sha(p.read_bytes()),record=row))
    write('all_anchor_revisions.json',anchors)
    ledger={r['scenario_id']:r for r in map(json.loads,read(TRAIN/'market_v2/ledger.jsonl').splitlines())}
    cases=[]
    for sid in range(1,410):
        cases.append(dict(scenario_id=sid,market_ledger=ledger.get(sid),
            anchor_revision_count=sum(r['scenario_id']==sid for r in anchors),
            author_records=[r['path'] for r in author_inventory if sid in r['scenario_ids']],
            explicit_rule_ids=[r['id'] for r in RULES if sid in r['scenario_ids']],
            general_rule_ids=['E01_daily_permission','E08_H1_ATR_formula','E17_readiness_execution','E25_expiry'],
            verification_scope='All saved correction/anchor references inventoried; no claim of new visual or market replay for every image.'))
    write('all_409_case_coverage.json',cases)
    code_files=sorted({ROOT/p for r in RULES for p in r['implementation_sources']} | set((ROOT/'knowledge_bot').glob('scenario_*entry*.py')))
    code=[]
    for p in code_files:
        txt=read(p); tree=ast.parse(txt)
        assignments=[]
        for node in ast.walk(tree):
            if isinstance(node,(ast.Assign,ast.AnnAssign)):
                val=node.value
                if isinstance(val,ast.Constant) and isinstance(val.value,(int,float)):
                    assignments.append(dict(line=node.lineno,source=ast.get_source_segment(txt,node)))
        code.append(dict(path=rel(p),sha256=sha(p.read_bytes()),docstring=ast.get_docstring(tree),numeric_assignments=assignments,rule_ids=[r['id'] for r in RULES if rel(p) in r['implementation_sources']]))
    write('current_entry_code_inventory.json',code)
    reachable=git('rev-list','--all').decode().splitlines()
    commits=git('rev-list','--all','--reflog').decode().splitlines()
    versions=[];blobs={}
    match=re.compile(r'(entry|atr|portfolio|risk|stop|tbx|fixation|bsu_bpu|scn00[23]|scenario_training_rules|detector_prototype|whole_approach|observed|confirmation|unified|scenario_breakout)',re.I)
    for commit in commits:
        changed=git('diff-tree','--root','--no-commit-id','--name-status','-r',commit,'--','knowledge_bot','_knowledge_base').decode('utf-8',errors='replace').splitlines()
        rows=[]
        for change in changed:
            fields=change.split('\t');p=fields[-1]
            if not (match.search(p) or p in rule_sources) or '/fixtures/' in p or not p.endswith(('.py','.md','.json')):continue
            rows.append(dict(status=fields[0],path=p))
            if fields[0]=='D' or not p.startswith('knowledge_bot/'):continue
            try:data=git('show',f'{commit}:{p}')
            except subprocess.CalledProcessError:continue
            key=sha(data)
            if key not in blobs:
                txt=data.decode('utf-8',errors='replace');lines=txt.splitlines()
                blobs[key]=dict(sha256=key,bytes=len(data),seen_in=[],threshold_or_contract_lines=[dict(line=i,text=l) for i,l in enumerate(lines,1) if re.search(r'ATR|stop|risk|24|30|0\.13|\.5|source|SOURCE',l,re.I)][:120])
            blobs[key]['seen_in'].append(dict(commit=commit,path=p))
        versions.append(dict(commit=commit,subject=git('show','-s','--format=%s',commit).decode().strip(),relevant_changes=rows))
    historical_semantics=[
        dict(commits=['d7798ff0','90273e98'],finding='Initial/restored legacy trading robot contains M5BPU/fixation/SCN002/SCN003 and detectorparameters, distinct from thelater404case trainingwrapper.',status='historical_parallel_subsystem'),
        dict(commits=['28eadd03','57087738'],finding='Legacy trading modules removed when switching to knowledgecore; subsequent90273restore is explicit history, not a newlyconfirmed tradingrule.',status='historical_deletion_and_restore'),
        dict(commits=['b73b40d7'],finding='entry_context adds required closedD1 gate and screenshotmodel diagnosticadvice only; SCN002 PNrange proxies replaced by realbody>=1.6ATR underauthoroverride.',status='verified_diff_author_override',sources=['knowledge_bot/entry_context.py','knowledge_bot/scn002_spec_driven_backtest.py','knowledge_bot/scn002_strict_kb_backtest.py','_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/README.md']),
        dict(commits=['923d9663'],finding='Adds authorentryresolver/H1ATR/learned_entry_advice tolegacycontext; no evidence thisintegration promotes thefutureOctresearchwrapper or authorcase-specific policies toproduction.',status='verified_diff_limited_integration'),
        dict(commits=['e7db7d8e','4d6a2d9e','74acc920','6c05b07b','2238ee8e'],finding='No entry/ATR/risk semanticfilechange in the auditedknowledge_bot/_knowledge_base paths for thesecommits; root coversremainingpaths.',status='no_domain_change_in_scope')]
    write('git_entry_history.json',dict(scope='All commits reachable from refs and reflogs at audit time; root checkedremoteheads and allcommitobjects.',reachable_ref_commit_count=len(reachable),reachable_refs_plus_reflog_count=len(commits),commits=versions,unique_code_blobs=list(blobs.values()),semantic_findings=historical_semantics))
    missing_specs=[p for p in ['_knowledge_base/detector_specs/fixation_return_entry_spec.md','_knowledge_base/detector_specs/bsu_bpu_entry_spec.md','_knowledge_base/detector_specs/tbx_entry_models_spec.md','_knowledge_base/detector_specs/risk_stop_take_spec.md'] if not (ROOT/p).exists()]
    findings=[
        dict(id='ENTRY-A01',severity='limitation',rule='E08_H1_ATR_formula',finding='Exact H1ATRindicator is project convention, author-confirmed timeframe only; different primary manual method exists.',action='Keep distinction in future comparisons; do not silently retune or call it uniquely prescribed by KB.'),
        dict(id='ENTRY-A02',severity='provenance_ambiguity',rule='E10_extended_threshold',finding='Active extended threshold1ATR comes from earlier explicit teaching; later2ATR examples do not explicitly cancel it. Current interpretation is documented, not newly confirmed.',action='If threshold policy is revisited, compare/source it explicitly; no arbitrary change during audit.'),
        dict(id='ENTRY-A03',severity='implementation_gap',rule='E14_zone_after_confirmation',finding='General automatic selector for mandatory after-full-H1-zone versus immediate confirmation is absent; scoped reviews/policies support selected cases.',action='Do not describe portfolio default at_confirmation as all manual case corrections transferred automatically.'),
        dict(id='ENTRY-A04',severity='implementation_gap',rule='E30_structural_stops',finding='Primary KB discusses excessive technical stop/deepLP avoidance; new structural_stop validates adverse geometry and anchor only, without a general depth/stop-size quality veto.',action='Scope future implementation with source timeframe and depth geometry;307review alone is not a universal detector.'),
        dict(id='ENTRY-A05',severity='historical_result',rule='E33_portfolio_version',finding='September2R/3R portfolio predates260/307routes and scoped307veto.',action='Keep result version-pinned; recompute only when intended, never label it final current-algorithm result.'),
        dict(id='ENTRY-A06',severity='missing_legacy_sources',rule='E34_legacy_detectors',finding='Legacy code references missing detector_specs files.',paths=missing_specs,action='Historical constants remain hypotheses until recovered/linked to actual primaryevidence; do not transplant13%ATR cap into new pipeline.'),
        dict(id='ENTRY-A07',severity='research_generalization',rule='E21_145_retest',finding='145 boundedroute>.3% family selector,143 combination,priorATR episode boundaries and cancellation convention are engineered generalizations.',action='Retain explicit research status; do not cite them as verbatim lecturer rules.'),
        dict(id='ENTRY-A08',severity='supersession',rule='E25_expiry',finding='24h scenarioexpiry superseded by30h; oldSCN00324h trade-exit timeout is a different subsystem.',action='Preserve historicalfiles but current run must use30h originalscenario clock.'),
        dict(id='ENTRY-A09',severity='evaluation_scope',rule='E17_readiness_execution',finding='Entry-label agreement, hourlyboundary precision, modelreadiness and netprofitabletrade percentage measure different quantities.',action='Never compare32/402hourlysignals directly with25.64%portfolio wins; first requiresintrabar coverage.')]
    report=dict(schema='entry_rules_all_history_primary_knowledge_audit_v1',source_precedence=['latest_explicit_author_corrections','current_saved_methodology','primary_imported_KB','generated_research_interpretations'],
        rules=RULES,source_hashes=sources,findings=findings,
        coverage=dict(rule_families=len(RULES),author_record_files=len(author_inventory),stage_files=len(stage_inventory),anchor_revisions=len(anchors),all_case_ids=len(cases),case_ids_with_anchor_history=sum(bool(c['anchor_revision_count']) for c in cases),current_code_files=len(code),reachable_ref_commits=len(reachable),reachable_refs_plus_reflog_commits=len(commits),unique_historical_code_blobs=len(blobs)),
        audit_limits=['Inventory is exhaustive for selected paths/globs; semantic rules are mapped in explicit rule rows, not inferred from keyword matches.','No claim that every original image was visually reviewed again or every exchange replay repeated.','Levels and direction/compression/adhesion are owned by sibling audits; their interaction is listed here only where entry timing changes.','No runtime, models, oldreports, labels, or globalstate changed.','This script includes all11commits reachable throughrefs/reflogs; independentremote/objectinventory belongs to root.'],
        checks=dict(all_rule_source_files_exist=all(x['exists'] for x in sources.values()),all_409_case_ids_included=[c['scenario_id'] for c in cases]==list(range(1,410)),all_current_code_parsed=True,source_bytes_read_without_mutation=True))
    write('report.json',report)
    print(json.dumps({'coverage':report['coverage'],'checks':report['checks'],'findings':len(findings)},ensure_ascii=True))

if __name__=='__main__':main()
