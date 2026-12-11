"""Check the stop change at the actual archived signal times, holding prices and structural inputs fixed."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from entry_cases import HERE, inputs, read, save
from level_entry_summary import dated_structural_stop
from knowledge_bot import research_portfolio_report as report


def prior():
    path=Path(report.__file__)
    module=path.read_bytes()
    text=module.decode('utf-8')
    text=text.replace('\r\n','\n')
    start=text.index('    full_hour_triggers = (')
    end=text.index('    anchors=[]',start)
    old="""    is_confirmation=(trigger in ('full_closed_H1','full_closed_H1_ending_chop','observed_return_after_full_H1') or
                     signal['setup']=='full_bar_confirmation')
    is_atr=trigger=='observed_one_H1_ATR'
"""
    restored=text[:start]+old+text[end:]
    hashes={sha256(restored.replace('\n',eol).encode()).hexdigest() for eol in ('\n','\r\n')}
    previous=read(HERE/'archive_regression.json')['code_sha256']['knowledge_bot/research_portfolio_report.py']
    assert previous in hashes,(hashes,previous)
    func=restored[restored.index('def structural_stop'):restored.index('\ndef main():')]
    ns=dict(vars(report));exec(compile(func,'<archived_structural_stop>','exec'),ns)
    return ns['structural_stop'],previous


def main(fetch):
    original,old_hash=prior()
    tick=read(HERE/'level_tick_sources.json')['instruments']
    observed={};decisions=defaultdict(set)
    for sub,fields in [('entries_after',('first_signal','first_same_side')),('local_intraday',('first_ordinary_signal',)),
                       ('local_intraday_100688',('first_ordinary_signal',)), ('level_entries',('first_signal',)),
                       ('local_100688_lp',('first_signal',)), ('pn_changed_entries',('first_signal',))]:
        for f in (HERE/sub).glob('*.json'):
            row=read(f);j=row['job']
            for field in fields:
                sig=row[field]
                if not sig:continue
                key=(j['market'],sig['level'],sig['permission_ms'],sig['observed_at_ms'],sig['setup'],sig['direction'])
                decisions[key].add(sub+'/'+f.name)
                observed.setdefault(key,(j,sig))
    counts=Counter();changes=[]
    for key,(j,sig) in sorted(observed.items()):
        daily,hourly,minute,refs=inputs(j)
        src={v['file']:v['sha256'] for v in refs.values()}
        for variant in report.STOP_VARIANTS:
            size=float(tick[j['market']]['tick'])
            a,pa=original(sig,hourly,daily,size,variant)
            b,pb=report.structural_stop(sig,hourly,daily,size,variant)
            c,pc=dated_structural_stop(j,sig,hourly,daily,size,variant,src,fetch)
            counts['signal_and_stop_variant_comparisons']+=1
            counts['different_anchor_on_same_input']+=pa!=pb
            counts['different_stop_price_on_same_input']+=a!=b
            counts['extra_history_changed_stop_price']+=b!=c
            if pa!=pb or b!=c:
                changes.append(dict(market=j['market'],level=sig['level'],utc=sig['utc'],setup=sig['setup'],
                    trigger=(sig['condition'] or {}).get('trigger'),variant=variant,old=a,after_trigger_fix=b,
                    after_history_check=c,old_evidence=pa,current_evidence=pc,occurrences=sorted(decisions[key]),sources=src))
    save(HERE/'structural_stop_delta.json',dict(previous_module_sha256=old_hash,
         current_module_sha256=sha256(Path(report.__file__).read_bytes()).hexdigest(),
         distinct_observed_signals=len(observed),counts=counts,changes=changes,
         scope='Compare stop placement at fixed actual signal times. First two columns use identical native H1 and D1 '
               'inputs. The final column checks for an earlier real interaction when model feature history was too short. '
               'Changes to the working level list, entry direction, signal time or model weights are outside this check.'))
    print(counts)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--fetch-missing',action='store_true')
    main(parser.parse_args().fetch_missing)
