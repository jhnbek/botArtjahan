"""Read-only review of foreign lines at the close before a disputed origin."""
import importlib
import importlib.util
import sys
import time
from datetime import datetime,timezone
from prepare import OUT,T,ROOT,Q,read,write

sys.path[:0]=[str(ROOT),str(Q)]
NAME='_remaining_BTC_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
discovery=importlib.import_module(NAME+'.engine.level_discovery')
geometry=importlib.import_module(NAME+'.engine.level_structure')


def main():
    date=sys.argv[1]
    cutoff=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
    raw=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    started=time.monotonic()
    result=snapshot.discover_author_daily_levels(raw,cutoff)
    prices=[96832.1,97963.2] if date=='2026-01-14' else [74456.2,74565.9,74900.]
    focus=[r for r in result['selection_audit'] if r['price'] in prices]
    write(f'prefix_{date}.json',{'scope':'Read-only full discovery at the close strictly before the disputed bar; no teacher inputs.',
        'result':result,'focus':focus,'elapsed_seconds':time.monotonic()-started})
    print(date,[{k:r.get(k) for k in ['price','bsu_time','decision','reasons','strength_score','representative_price','stronger_price']} for r in focus],flush=True)


if __name__=='__main__':main()
