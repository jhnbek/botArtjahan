"""Close the November isolated feature panel using its necessary condition and direct positive replays."""
import argparse
from collections import Counter, defaultdict
from candidate_validation import HERE, get_frame, jobs, chart_bands, market_input, public_filter, run, read, version
from december_selection import publish_record


def summarize(run_positive=False):
    screen=read(HERE/"panel_admission_proof.json")
    assert screen["candidate"]==version()
    possible=screen["by_date"]
    specs=jobs()
    assert set(specs)==set(possible)
    counts=Counter()
    bands=defaultdict(Counter)
    pending=[]
    changed=[]
    for key,spec in sorted(specs.items()):
        direct=HERE/"candidate_panel"/(key+".json")
        positive=bool(possible[key]["possible"])
        if positive and not direct.is_file() and run_positive:
            print("replay",key,flush=True)
            run((key,"panel"))
        if direct.is_file():
            r=read(direct)
            assert r["configuration"]["code"]==version() and r["configuration"]["key"]==key
            dates_changed=bool(r["added"] or r["removed"] or r["public_added"] or r["public_removed"])
            if not positive:
                assert not dates_changed and not r["affected"]
            counts["complete_native_snapshots"]+=1
            counts["native_snapshots_screen_positive" if positive else "native_snapshots_screen_negative"]+=1
            lines=r["lines"]
            if dates_changed:
                changed.append(dict(key=key,add=r["added"],remove=r["removed"],public_add=r["public_added"],public_remove=r["public_removed"]))
        elif positive:
            pending.append(key)
            continue
        else:
            frame=get_frame(key,[key] if spec["shared"] else [])
            raw,clock,item,refs=market_input(key)
            daily=raw[-365:]
            assert possible[key]["history"]==refs[0]["sha256"]==frame["job"]["source_sha256"]
            assert frame["closed_days"]==len(daily) and frame["history_start"]==daily[0]["open_time"][:10]
            kept=frame["variants"]["native"]
            shown=public_filter(daily,kept)
            lines=[]
            for row in chart_bands(frame,item["labels"]):
                lo,hi=row["pixel_band"]
                chosen=any(lo<=p<=hi for p in kept)
                visible=any(lo<=p<=hi for p in shown)
                lines.append(dict(**row,before=chosen,after=chosen,public_before=visible,public_after=visible))
            counts["structural_no_change_without_second_native_replay"]+=1
        for line in lines:
            for split in (line["case_split"],"all"):
                for group in ([line["timeframe"],"entry_reference"] if line["matches_reference_entry_level"] else [line["timeframe"]]):
                    value=bands[split+"/"+group];value["lines"]+=1
                    for flag in ("before","after","public_before","public_after"):value[flag]+=line[flag]
                    value["gained"]+=line["after"] and not line["before"]
                    value["lost"]+=line["before"] and not line["after"]
    result=dict(target_market_dates=len(specs),accounts_for=len(specs)-len(pending),pending_positive_dates=pending,
        counts=counts,chart_lines=bands,changed=changed,complete=not pending,
        necessary_condition="panel_admission_proof.json",candidate=version(),
        scope="November portable feature alone. Proof-negative dates use the original archived selection. Both same-area and spacing changes require the new origin proof. Additional full replays of proof-negative dates test the equivalence. December replays are separate.")
    publish_record(HERE/"complete_departure_panel.json",result)
    print(result["accounts_for"],counts,len(pending),"pending",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run-positives",action="store_true")
    summarize(p.parse_args().run_positives)
