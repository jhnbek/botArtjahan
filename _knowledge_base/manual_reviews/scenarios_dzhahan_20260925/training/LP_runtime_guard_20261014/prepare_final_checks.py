"""Preserve the first replay and install permanent reclaim regression tests."""
from pathlib import Path
import shutil
D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
s=(D/'test_proposed_pre_daily_reclaim.py').read_text('utf8')
start=s.index('D = Path');end=s.index('from knowledge_bot.prepare_market_training')
s=s[:start]+"R = Path(__file__).resolve().parents[1]\nfrom knowledge_bot import scenario_pre_daily_reclaim as proposal\n"+s[end:]
s=s.replace('t=D.parent;collection=t.parent',"t=R/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training';collection=t.parent")
s=s[:s.index("if __name__=='__main__':")]+"if __name__=='__main__':\n    unittest.main()\n"
s=s.replace('Isolated proposal tests:','Runtime regression tests:')
(R/'tests/test_pre_daily_price_reclaim.py').write_text(s,'utf8')
a=D/'initial_public_before_reclaim_integration';a.mkdir()
for name in ['public_predictions.json','public_report.json','public_verification.json','public_progress.jsonl']:
    shutil.move(str(D/name),str(a/name))
p=R/'tests/test_active_chop_revision.py'
shutil.copyfile(p,D/'before_test_migration/tests/test_active_chop_revision.py')
s=p.read_text('utf8')
old="manifest_path=S / 'source_checkpoint/ACTIVE_SCENARIO_MODEL.json',"
assert s.count(old)==1
s=s.replace(old,"manifest_path=T / 'ACTIVE_SCENARIO_MODEL.json',")
p.write_text(s,'utf8')
