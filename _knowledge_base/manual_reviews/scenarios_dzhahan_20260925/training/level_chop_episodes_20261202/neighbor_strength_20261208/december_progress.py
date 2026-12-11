"""Aggregate completed D1 replays without turning a physical screen into a positive prediction."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from candidate_validation import HERE, TRAIN, read, save, digest, jobs
from december_selection import algorithm, NAMED, publish_record


def compare(scope):
    base=HERE/("december_"+scope)/"base"
    trial=base.parent/"trial"
    physical=read(HERE/("physical_"+scope+"_summary.json"))
    base_ver=algorithm("base")[1]
    test_ver=algorithm("trial")[1]
    universe=set(jobs())|set(NAMED)
    origins=set(physical["possible"])
    assert physical["counts"]["dates"]==len(universe)
    dates=set(p.stem for p in base.glob("*.json")) & set(p.stem for p in trial.glob("*.json"))
    changes=[]
    counts=Counter()
    bands=defaultdict(Counter)
    paired=[]
    same_input=[]
    copied_by_identity=[]
    for key in sorted(dates):
        old=read(base/(key+".json"))
        fresh=read(trial/(key+".json"))
        assert old["configuration"]["code"]==base_ver and fresh["configuration"]["code"]==test_ver
        for name in ("key","scope","days","first","sources"):
            assert old["configuration"][name]==fresh["configuration"][name]
        if scope=="full" and old["configuration"]["days"]<=365:
            same_input.append(key)
            if "same_input_computation" in old or "same_input_computation" in fresh:
                copied_by_identity.append(key)
        assert not old["entry_model_connected"] and not fresh["entry_model_connected"]
        assert old["complete_raw_identities_sha256"]==fresh["complete_raw_identities_sha256"]
        paired.append(key)
        result={"key":key}
        for name in ("working","public"):
            left,right=set(old[name]),set(fresh[name])
            result[name+"_added"]=sorted(right-left)
            result[name+"_removed"]=sorted(left-right)
            counts[name+"_changed_dates"]+=left!=right
        if any(result[name] for name in result if name!="key"):
            changes.append(result)
            if key in universe and key not in origins:
                raise ValueError(f"{scope}: changed without physical prerequisite: {key}")
        assert len(old["chart_lines"])==len(fresh["chart_lines"])
        for a,b in zip(old["chart_lines"],fresh["chart_lines"]):
            assert {k:v for k,v in a.items() if k not in ("selected","public")}=={k:v for k,v in b.items() if k not in ("selected","public")}
            for split in (a["case_split"],"all"):
                for group in ([a["timeframe"],"entry_reference"] if a["matches_reference_entry_level"] else [a["timeframe"]]):
                    record=bands[split+"/"+group]
                    record["labelled_lines"]+=1
                    for selection in ("selected","public"):
                        record[selection+"_original"]+=a[selection]
                        record[selection+"_trial"]+=b[selection]
                        record[selection+"_gains"]+=b[selection] and not a[selection]
                        record[selection+"_losses"]+=a[selection] and not b[selection]
    plan=HERE/("december_"+scope+"_replay_plan.json")
    target=None
    if plan.is_file():
        r=read(plan);target=set(r["possible"])|set(r["negative_controls"])|set(r["named"])
    return dict(possible_dates=len(origins),scope=scope,universe=len(universe),physical_wick_observations=physical["counts"]["physical_wicks"],
                replay_plan_dates=len(target) if target else None,completed_plan_dates=len(set(paired)&target) if target else None,
                paired_in_universe=len(set(paired)&universe),paired_outside_universe=len(set(paired)-universe),
                paired=paired,changes=changes,counts=counts,label_matches=bands,
                paired_instruments=sorted({key.partition("_")[0] for key in paired}),
                paired_with_same_input_as_365=same_input if scope=="full" else None,
                full_dates_reusing_identical_365_computation=copied_by_identity if scope=="full" else None,
                paired_with_additional_history=len(paired)-len(same_input) if scope=="full" else None,
                missing_planned=sorted(target-set(paired)) if target else None)


def update():
    folder=HERE/"december_frozen"/"trial"
    frozen={}
    for file in sorted(folder.glob("*.json")):
        row=read(file)
        frozen[file.stem]=dict(input_D1=row["configuration"]["bars"],raw_identities=row["raw_identities_reproduced"],
                               working_added=row["selected_added"],working_removed=row["selected_removed"],public=row["public"])
    historical=read(HERE/"historical_gate_results/current.json")
    results={}
    for file in sorted((HERE/"repeated_mirror_panel").glob("*.json")):
        row=read(file)
        results[file.stem]={k:row[k] for k in ("working_added","working_removed","public_added","public_removed","named")}
    full_PN={f.stem:{k:read(f)[k] for k in ("added","removed","public_added","public_removed")} for f in (HERE/"pn_retest_full").glob("*.json")}
    now=datetime.now(timezone.utc).isoformat()
    result=dict(as_of_utc=now,december_base=algorithm("base")[1],december_trial=algorithm("trial")[1],
                paired_by_input_scope={s:compare(s) for s in ("panel","full")},four_frozen_controls=frozen,
                November_full_BTC_guard=dict(all_required_pass=historical["required_gates_pass"],gate_count=len(historical["gates"]),
                                              raw=historical["raw_count"],working=len(historical["working"])),
                November_PN_retest_full=full_PN,independent_mirror_probe=results,
                tests=read(HERE/"project_tests.json")["test_count"],
                user_questions=read(HERE/"progress.json")["question_ids"],
                level_candidate_connected_to_trading=False)
    publish_record(HERE/"december_replay_summary.json",result)
    progress=read(HERE/"progress.json")
    progress.update(current_comparison_report="december_replay_summary.json",updated_utc=now,
        current_december_base="level_chop_episodes_20261202/candidate",current_december_proposal="author_neighbor_comparison_20261208/candidate",
        merged_D1_research_only=True,full_input_PEPE_comparison="pn_retest_full",knowledge_and_ordinary_interactions="own_contact_cycles.json",
        BTC_returning_chop_and_displacement="closed_group_review/BTCUSDT_2025-12-19.json",
        after_confirmation_ADA_probe="repeated_mirror_panel",
        unresolved=["LINK 10.865 before the first separate return","VIRTUAL comparison 0.6603 vs 0.6724",
                    "causal validation of remaining independent D1 choices, including BTC 85211.1 and ADA 0.2681",
                    "paired transfer testing of the December selector and its physical controls"])
    publish_record(HERE/"progress.json",progress)
    return result

if __name__=="__main__":
    r=update()
    print([(s, x["possible_dates"],x["paired_in_universe"],x["counts"]) for s,x in r["paired_by_input_scope"].items()])
