"""Re-evaluate the exact four BTC histories the author previously reviewed, including the 449-bar January input."""
from argparse import ArgumentParser
from pathlib import Path
from candidate_validation import HERE, TRAIN, read, digest, compact
from combined_daily_validation import algorithm
from december_controls import MARKET, PREVIOUS, PRICES
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from final_peer_replay import raw_identity

DAYS=("2026-01-14","2025-12-25","2025-12-17","2026-09-23")


def measure(day, arm):
    reference=read(PREVIOUS/"report.json")["cases"][day]
    earlier=TRAIN/reference["files"]["all_contacts"]
    protected=read(earlier)
    canonical=HERE/"december_frozen"/"trial"/(day+".json")
    original=read(canonical)
    fn,version,_=algorithm(arm)
    config=dict(day=day,arm=arm,version=version,cutoff=protected["as_of_ms"],bars=original["configuration"]["bars"],
        market=digest(MARKET),reference=digest(earlier),base_receipt=digest(canonical),study=digest(Path(__file__)))
    assert config["market"]==protected["market_sha256"]==original["configuration"]["market"]
    assert config["reference"]==original["configuration"]["reference"]==reference["sha256"]["all_contacts"]
    assert config["cutoff"]==original["configuration"]["cutoff"]
    folder=HERE/"december_frozen"/arm
    folder.mkdir(exist_ok=True)
    file=folder/(day+".json")
    if file.exists() and read(file)["configuration"]==config:
        return read(file)
    bars=[b for b in read(MARKET)["bars"] if b["open_time_ms"]+86_400_000<=config["cutoff"]]
    assert len(bars)==config["bars"]==protected["closed_D1"]
    # The September review was at 06:00 UTC. Its last completed D1
    # closed at 00:00 UTC, with the current daily bar still open.
    last_close=bars[-1]["open_time_ms"]+86_400_000
    assert last_close<=config["cutoff"]<last_close+86_400_000
    with cached_geometry(fn):
        snap=fn(bars,config["cutoff"])
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==config["cutoff"] and snap["closed_D1_count"]==len(bars)
    audit=snap["selection_audit"]
    rows={r["price"]:r for r in audit}
    assert len(rows)==len(audit)
    selected={q for q,r in rows.items() if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    native={r["price"]:(r["index"],r["origin"]) for r in protected["audit"]}
    identity={p:(r["bsu_index"],r["bsu_time"]) for p,r in rows.items()}
    assert public<=selected
    # The independent mirror comparison must preserve raw identities. The narrow
    # return comparison may additionally discover a physically different D1 wick.
    if arm=="visits":
        assert identity==native
    for p in set(identity)-set(native):
        index,_=identity[p];assert p in (bars[index]["high"],bars[index]["low"])
    wanted={r["price"]:dict(decision=r["decision"],origin=r["bsu_time"][:10],reasons=r["reasons"],
        representative=r.get("representative_price"),stronger=r.get("stronger_price"),
        ordinary_days=len({e["index"] for e in r["independent_strength"]["touch_entry_evidence"]["ordinary_contacts"]}),
        own_departures=len(r["independent_strength"]["reaction_episodes"]),public=r["price"] in public)
        for r in rows.values() if r["price"] in PRICES}
    old=set(original["selected"]);old_public=set(original["public"])
    out=dict(configuration=config,working=sorted(selected),public=sorted(public),raw_sha256=raw_identity(audit),
        raw_additions=sorted(identity.keys()-native.keys()),raw_removals=sorted(native.keys()-identity.keys()),
        origins_replaced=[q for q in sorted(identity.keys()&native.keys()) if identity[q]!=native[q]],
        working_added=sorted(selected-old),working_removed=sorted(old-selected),public_added=sorted(public-old_public),
        public_removed=sorted(old_public-public),named=wanted,connected_to_trading=snap["active_model_connected"])
    publish_record(file,out)
    return read(file)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--days",nargs="*",default=DAYS)
    args=p.parse_args()
    for day in args.days:
        for arm in ("confirmed_returns","visits"):
            r=measure(day,arm)
            print(day,arm,r["working_added"],r["working_removed"],r["public_added"],r["public_removed"],flush=True)
