"""Run the combined independent D1 comparison and compare it to its two reviewed components."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from candidate_validation import HERE, digest, market_input, read
from confirmed_neighbor_validation import algorithm, ARMS
from december_selection import publish_record, run
from mirror_visit_validation import ARMS as MIRROR_ARMS
from snapshot_runtime_check import cached_geometry

ARMS["combined"] = "author_combined_daily_strength_20261209"
ARMS["confirmed_returns"] = "author_confirmed_return_comparison_20261210"
ORIGINAL_EVALUATOR = "5ec4bc731f587b50e37b96b93c1f5223835338f97f77aa0bf262519b18d39146"


def components():
    assert MIRROR_ARMS is ARMS
    packages = {name: algorithm(name)[1:] for name in ("trial", "remaining", "visits", "combined", "confirmed_returns")}
    baseline = packages["trial"][1]
    expected = dict(baseline)
    for name in ("remaining", "visits"):
        for path, ref in packages[name][1].items():
            if path in ("__init__.py", "engine/__init__.py", "engine/level_selection.py"):
                continue
            if ref["sha256"] == baseline.get(path, {}).get("sha256"):
                continue
            assert expected.get(path) == baseline.get(path) or expected[path] == ref, path
            expected[path] = ref
    final = packages["combined"][1]
    assert set(final) == set(expected)
    assert all(v["sha256"] == final[k]["sha256"] for k, v in expected.items()
               if k not in ("__init__.py", "engine/__init__.py", "engine/level_selection.py"))
    narrow = packages["confirmed_returns"][1]
    changed = {k for k in final if narrow[k]["sha256"] != final[k]["sha256"]}
    assert final.keys() == narrow.keys() and changed == {"__init__.py","engine/__init__.py","engine/returning_chop_retests.py"}
    publish_record(HERE / "confirmed_return_sources.json", dict(version=packages["confirmed_returns"][0],
        parent=packages["combined"][0], changed_sources={k:narrow[k] for k in sorted(changed)}))
    publish_record(HERE / "combined_daily_sources.json", dict(
        versions={arm: info[0] for arm, info in packages.items()}, final_sources=final,
        combined_paths=["engine/level_selection.py"],
        component_sources=["confirmed_neighbor_sources.json", "mirror_replacement_comparison_panel.json"]))
    return {arm: info[0] for arm, info in packages.items()}


def evaluate(key, scope, versions, arm="combined"):
    assert arm in ("combined", "confirmed_returns")
    bars, at, job, sources = market_input(key)
    if scope == "panel":
        bars = bars[-365:]
    assert bars[-1]["close_time_ms"] == at
    folder = HERE / (("combined_daily_" if arm=="combined" else "confirmed_returns_") + scope)
    folder.mkdir(exist_ok=True)
    file = folder / (key + ".json")
    specification = dict(key=key, scope=scope, clock=at, days=len(bars), algorithm=versions[arm],
                         sources=sources, study=digest(Path(__file__)))
    run((key, scope, "trial"))
    prior = read(HERE / ("december_"+scope) / "trial" / file.name)
    assert prior["configuration"]["code"] == versions["trial"]
    previous = read(file) if file.exists() else None
    valid = previous and previous["configuration"] == specification
    if previous and arm == "combined" and not valid:
        valid = previous["configuration"] == dict(specification, study=ORIGINAL_EVALUATOR)
    if valid:
        record = previous
    else:
        fn = algorithm(arm)[0]
        with cached_geometry(fn):
            snap = fn(bars, at)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"] == at and snap["closed_D1_count"] == len(bars)
        rows = snap["selection_audit"]
        working = sorted(r["price"] for r in rows if r["decision"] == "kept")
        published = sorted(r["price"] for r in snap["levels"])
        assert set(published) <= set(working)
        raw_digest = sha256("".join(f"{r['bsu_index']},{r['bsu_time']},{float(r['price']).hex()}\n"
                                    for r in rows).encode()).hexdigest()
        reviews = []
        for r in rows:
            peer = r.get("remaining_neighbor_review")
            if peer:
                assert r["price"] in working and peer["latest_ordinary_confirmation_ms"] <= peer["known_at_ms"] == at
            if r["price"] in working and any(r.get(k) for k in ("remaining_neighbor_review","repeated_exact_stops","separate_ordinary_mirror_admission")):
                reviews.append(dict(price=r["price"], origin=r["bsu_time"], final_neighbors=peer,
                    exact=bool(r.get("repeated_exact_stops")), mirror=bool(r.get("separate_ordinary_mirror_admission"))))
        chart_changes = []
        for line in prior["chart_lines"]:
            for name, old, quotes in (("working",line["selected"],working), ("public",line["public"],published)):
                new = any(line["pixel_band"][0] <= q <= line["pixel_band"][1] for q in quotes)
                if old != new:
                    chart_changes.append(dict(scenario=line["scenario"], timeframe=line["timeframe"], split=line["case_split"],
                                              band=line["pixel_band"], kind=name, before=old, after=new))
        record = dict(configuration=specification, raw_sha256=raw_digest, working=working, public=published,
                      evidence=reviews, original=job is not None, chart_changes=chart_changes)
    outputs = {}
    for other_arm, dirname in (("visits","mirror_visits_"),("remaining","confirmed_neighbors_")):
        path = HERE / (dirname+scope) / file.name
        if not path.exists():
            continue
        data = read(path)
        assert data["configuration"].get("code",data["configuration"].get("algorithm")) == versions[other_arm]
        assert data["configuration"].get("clock") == at
        if other_arm == "visits":
            assert data["same_original_raw_identities"]
        raw = data.get("raw_sha256", prior["complete_raw_identities_sha256"])
        checks = {"raw_identical":raw == record["raw_sha256"],"source_sha256":digest(path)}
        for kind in ("working","public"):
            root = set(prior[kind])
            component = (root-set(data[kind+"_removed"])) | set(data[kind+"_added"])
            actual = set(record[kind])
            checks[kind+"_only_in_combined"] = sorted(actual-component)
            checks[kind+"_only_in_component"] = sorted(component-actual)
        outputs[other_arm] = checks
    negative = HERE / ("confirmed_reach_"+scope) / file.name
    if negative.exists() and "visits" in outputs:
        screen = read(negative)
        assert screen["configuration"]["code"] == versions["remaining"] and screen["configuration"]["clock"] == at
        inactive = not screen["possible"]
        if arm == "confirmed_returns":
            inactive = not any(p["later_contacts"] for p in screen["possible"])
        if inactive:
            check = outputs["visits"]
            assert check["raw_identical"] and all(not x for k,x in check.items() if "_only_in_" in k), key
    record["compared_with"] = outputs
    for kind in ("working", "public"):
        new, old = set(record[kind]), set(prior[kind])
        record[kind+"_added"] = sorted(new-old)
        record[kind+"_removed"] = sorted(old-new)
    publish_record(file, record)
    print(key, scope, record["working_added"], record["public_added"], list(outputs), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--scope", choices=("panel", "full"), default="panel")
    parser.add_argument("--arm", choices=("combined","confirmed_returns"), default="combined")
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args()
    version = components()
    for key in args.keys:
        evaluate(key, args.scope, version, args.arm)
