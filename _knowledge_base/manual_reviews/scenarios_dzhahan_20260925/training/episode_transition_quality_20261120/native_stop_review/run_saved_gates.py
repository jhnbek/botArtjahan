"""Run frozen semantic evaluators on selector-only output, with explicit scope."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STAGE=HERE.parent
sys.path.insert(0,str(STAGE))
import common


def main():
    source=STAGE/"selector_result"
    gate_input=HERE/"selector_only_gate_input"
    gate_input.mkdir(exist_ok=True)
    copies=[(source/"snapshot.json",gate_input/"snapshot.json"),
            (source/"report.json",gate_input/"verification.json")]
    for original,copy in copies:
        shutil.copyfile(original,copy)
        assert common.sha(original)==common.sha(copy)
    manifest={"schema":"selector_only_gate_filename_adapter_v1",
        "full_pipeline_verification":False,"snapshot_content_changed":False,
        "verification_content_changed":False,
        "verification_is_exact_selector_report_copy":True,
        "reason":"Frozen group reader requires a sibling verification.json binding the market. The replay producer report contains that binding. Renaming a byte-identical copy does not claim full public pipeline validation.",
        "copies":[{"source":common.rel(a),"copy":common.rel(b),"sha256":common.sha(a)} for a,b in copies]}
    common.save(gate_input/"adapter_manifest.json",manifest)
    evaluator=common.ACTIVE/"evaluator_review/evaluate_working_targets.py"
    group_evaluator=common.FEEDBACK/"group_review/evaluate.py"
    commands=[
        [sys.executable,"-X","utf8","-B",str(evaluator),"--preferences",str(common.PREFS),
         "--preselection",str(common.PREV/"public_result/preselection.json"),"--snapshot",str(source/"snapshot.json"),
         "--working-selection",str(source/"working_selection.json"),"--symbol","BTCUSDT","--interval","1d",
         "--preselection-offset","152","--output",str(HERE/"author_evaluation_v42.json")],
        [sys.executable,"-X","utf8","-B",str(group_evaluator),"--snapshot",str(gate_input/"snapshot.json"),
         "--output",str(HERE/"group_evaluation.json")]]
    calls=[]
    for command in commands:
        result=subprocess.run(command,cwd=common.ROOT,text=True,encoding="utf-8",capture_output=True)
        calls.append({"command":command,"returncode":result.returncode,"stdout":result.stdout,"stderr":result.stderr})
        print(result.stdout,flush=True)
        if result.stderr:print(result.stderr,flush=True)
    author=common.read(HERE/"author_evaluation_v42.json")
    group=common.read(HERE/"group_evaluation.json")
    summary={"schema":"selector_only_semantic_gate_summary_v1","scope":"no_full_pipeline_or_PN_rerun",
        "author_constraints_pass":author["passes_all_author_constraints"],
        "legacy_failed_unary_ids":author["legacy_evaluation"]["failed_unary_ids"],
        "failed_selection_override_ids":author["selection_overrides_evaluation"]["failed_selection_override_ids"],
        "group_input_checks_pass":group["all_input_checks_passed"],"J0242_group_gate_pass":group["passes_current_review_gate"],
        "candidate_quality_pass":False,"candidate_promotion_performed":False,"calls":calls,
        "known_failures":["Loss of source-retained81787.","Ten delayed native-stop refusal clocks are earlier than the original context availability.","A J0242 PASS only clears that one conflict and does not offset author regressions."],
        "source_hashes":{common.rel(p):common.sha(p) for p in [Path(__file__),*sum(([a,b] for a,b in copies),[]),
            gate_input/"adapter_manifest.json",HERE/"author_evaluation_v42.json",HERE/"group_evaluation.json",evaluator,group_evaluator]}}
    common.save(HERE/"gate_summary.json",summary)


if __name__=="__main__":main()
