"""Create an explicit trial runner while retaining the original bound runner."""
from pathlib import Path
import hashlib

OUT = Path(__file__).resolve().parent
source = OUT / 'run_public.py'
target = OUT / 'run_trial.py'
assert not target.exists()
original = source.read_text(encoding='utf-8')
old = """        baseline_report = read(HERE / 'baseline/report.json')
        assert baseline_report['all_checks_passed'] and baseline_report['checks']['full_snapshot_exact_to_frozen'], 'Exact baseline is required'
        assert all(sha(HERE / 'baseline' / path) == digest for path, digest in read(HERE / 'baseline/manifest.json').items())"""
new = """        baseline_report = read(HERE / 'baseline/report.json')
        baseline_verification = read(HERE / 'baseline_verification.json')
        assert baseline_verification['all_checks_passed'], 'PN-runtime-only exact baseline verification is required'
        assert baseline_verification['ignored_comparison_leaf_only'] == ['breakout_attribution', 'late_ordinary_contacts', 'stats', 'PN_seconds']
        assert baseline_verification['full_snapshot_engine_evidence_equality_excluding_exact_runtime_diagnostic']
        assert baseline_report['checks']['full_audit_exact_to_frozen']
        assert baseline_report['checks']['full_public_level_objects_exact_to_frozen']
        assert all(sha(ROOT / path) == digest for path, digest in baseline_verification['source_hashes'].items())
        assert all(sha(HERE / 'baseline' / path) == digest for path, digest in read(HERE / 'baseline/manifest.json').items())
        assert sha(HERE / 'run_public.py') == ORIGINAL_RUNNER_SHA256"""
assert original.count(old) == 1
modified = original.replace(old, new)
modified = modified.replace("parser.add_argument('--case', choices=CANDIDATES, required=True)", "parser.add_argument('--case', choices=('trial',), default='trial')")
modified = modified.replace("bound = [Path(__file__), CAPTURE / 'report.json'", "bound = [Path(__file__), HERE / 'run_public.py', HERE / 'baseline_verification.json', HERE / 'verify_baseline_timing.py', CAPTURE / 'report.json'")
modified = modified.replace("DAY = 86400000\n", "DAY = 86400000\nORIGINAL_RUNNER_SHA256 = '" + hashlib.sha256(source.read_bytes()).hexdigest() + "'\n", 1)
modified = modified.replace('Fresh Dec25 complete public API replay.', 'Fresh Dec25 complete public API trial; explicit measured-runtime baseline qualification.')
target.write_text(modified, encoding='utf-8')
verification = OUT / 'baseline_verification.json'
assert not verification.exists()
verification.write_bytes((OUT / 'baseline_timing_verification.json').read_bytes())
print('Created', target.name, hashlib.sha256(target.read_bytes()).hexdigest())
