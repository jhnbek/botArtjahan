"""One native selector check of the current-pair gate, using saved 687 profiles.

Attribution observation geometry is identical for these exact same origins;
reuse that verified constructor result, not scores or selection decisions.
"""
from run_replay import *
import inspect

def main():
    f=module('_mirror_gate_fixture',T/'confirmed_limit_strength_20261019/mechanism_experiment.py')
    source=inspect.getsource(f.fixture).replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'", "T/'author_mar2_noise_20261023/source_preferences_v32.json'")
    ns=dict(f.__dict__,BASE=BASE);exec(compile(source,'<current_baseline_fixture>','exec'),ns)
    c=ns['fixture'](STAGE/'candidate');previous=read(OUT/'candidate/snapshot.json')
    c['rows']=read(OUT/'candidate/preselection.json')
    context=previous['breakout_attribution']
    attr=importlib.import_module(c['d'].__package__+'.breakout_attribution')
    ids={(r['bsu_index'],r['price']) for r in c['rows']}
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market if b['open_time_ms']+86400000<=previous['as_of_ms']]
    def reuse(self,bars,levels,params,*,full_bars=None,working_offset=0):
        assert {(l.bsu_index,l.price) for l in levels}==ids
        assert len(full_bars)==context['closed_count'] and working_offset==context['working_offset']
        self.full=list(full_bars);self.offset=working_offset
        self.rows=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in full_bars]
        self.report={k:deepcopy(v) for k,v in context.items() if k not in ('applied_paths','matched_origin_count','applied_origin_count')}
        self.lookup={};self.applied={};self.refused={}
        for row in context['observations']:
            self.lookup.setdefault((row['origin_index'],row['origin_price'],row['kind']),[]).append(deepcopy(row))
    attr.BreakoutAttribution.__init__=reuse
    def select(bars,levels,params,audit=None):
        return c['selection'].select_working_levels(bars,levels,params,audit=audit,full_bars=full,working_offset=c['offset'])
    _,selected,audit=f.replay(c,select);audit=c['h'].rebase_bar_indices(audit,c['offset'])
    before={a['price']:a for a in previous['selection_audit']};after={a['price']:a for a in audit}
    conflicts=[p for p in before if before[p].get('independent_mirror_formation') and not after[p]['origin_evidence']['mirror_group_current_pair_available']]
    checks=dict(same687_raw=len(audit)==687,all3_conflicts_historical_preserved=len(conflicts)==3,
        no_conflict_uses_current_mirror_route=all(after[p]['origin_evidence']['independent_mirror_group_admission'] is None for p in conflicts),
        no_conflict_kept=all(after[p]['decision']!='kept' for p in conflicts),
        zero_scores_changed=all(before[p]['strength_score']==after[p]['strength_score'] for p in before))
    first=read(OUT/'report.json')
    save(OUT/'first_trial_summary.json',dict(raw=687,working=20,added_working=first['added_working'],
        target_reasons=first['target_working_reasons'],accepted=False,reason='historical_certificate_not_current_working_admission'))
    save(OUT/'gate_review.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        working=len(selected),conflicts={str(p):after[p] for p in conflicts},
        source_hashes=HASHES,selector_rerun=True,PN_graph_rerun=False))
    print(dict(checks=checks,working=len(selected),conflicts=conflicts),flush=True)

if __name__=='__main__':main()
