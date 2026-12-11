"""Compare the actual entry timestamps and closed outcomes shared by alternatives near the VIRTUAL line."""
from collections import Counter
from decimal import Decimal
from candidate_validation import HERE,read,digest
from december_selection import publish_record
from review_data import stamp,utc


def main():
    docs=[HERE/"virtual_entries.json",HERE/"virtual_exact_wick_entries.json"]
    records={}
    stop_fields=set()
    cutoff=None
    for doc in docs:
        sample=read(doc)
        if cutoff is None:cutoff=stamp(sample["cutoff"])
        assert cutoff==stamp(sample["cutoff"])
        for entry in sample["signals"]:
            price=entry["price"]
            ident=(entry["utc"],entry["direction"],Decimal(str(entry["entry"])))
            assert ident not in records.setdefault(price,{})
            stop_fields.update(entry["exits"])
            records[price][ident]=entry["exits"]
    cycles={}
    for folder in ("virtual_cycles","virtual_exact_wick_cycles"):
        for file in sorted((HERE/folder).glob("*.json")):
            row=read(file)
            if row["permission"]>=cutoff:continue
            price=row["level"]
            signal=row["first_signal"]
            ident=None
            if signal and stamp(signal["utc"])<cutoff:
                ident=(signal["utc"],signal["direction"],Decimal(str(signal["entry"])))
                assert ident in records[price]
            assert row["permission"] not in cycles.setdefault(price,{})
            cycles[price][row["permission"]]=ident
    def signature(ident):
        if ident is None:return None
        return dict(utc=ident[0],direction=ident[1],entry=float(ident[2]))
    def outcome(price,ident,stop):
        if ident is None:return "no_signal"
        exit=records[price][ident][stop]
        if exit.get("known_utc") and stamp(exit["known_utc"])>cutoff:return "unresolved"
        return "unresolved" if exit["result"]=="open" else exit["result"]
    first=.6724
    comparisons={}
    for other in sorted(set(cycles)-{first}):
        matched_clocks=sorted(set(cycles[first])&set(cycles[other]))
        all_clocks=sorted(set(cycles[first])|set(cycles[other]))
        distinct={}
        for at in all_clocks:
            a,b=(cycles[p].get(at) for p in (first,other))
            if a is None and b is None: continue
            distinct.setdefault((a,b),[]).append(at)
        results=[]
        for (a,b),clocks in distinct.items():
            results.append(dict(author=signature(a),alternative=signature(b),permission_D1=[utc(c)[:10] for c in clocks],
                exact_same_fill=a is not None and a==b,
                both_price_windows_examined=any(c in matched_clocks for c in clocks),
                stops={k:[outcome(first,a,k),outcome(other,b,k)] for k in sorted(stop_fields)}))
        shared=set(records[first])&set(records[other])
        comparisons[str(other)]=dict(shared_physical_entries=len(shared),author_sequences=len(records[first]),
            alternative_sequences=len(records[other]),shared_permission_days=len(matched_clocks),union_permission_days=len(all_clocks),
            distinct_permission_signal_pairs=results,identical_closed_outcome_by_stop={
            stop:sum(outcome(first,i,stop)==outcome(other,i,stop) and outcome(first,i,stop) in ("win","target","stop") for i in shared)
            for stop in sorted(stop_fields)})
    publish_record(HERE/"paired_entry_changes.json",dict(market="VIRTUALUSDT",reference=first,cutoff=utc(cutoff),
        outcome_sources=[dict(file=f.name,sha256=digest(f)) for f in docs],comparisons=comparisons,
        scope="Fixed D1 line alternatives with the same entry rules. A shared physical entry has the same minute, side and entry price. Distinct permission combinations may reuse a trade; comparisons are descriptive and not portfolio counts."))
    print([(k,v["author_sequences"],v["alternative_sequences"],v["shared_physical_entries"]) for k,v in comparisons.items()])

if __name__=="__main__":
    main()
