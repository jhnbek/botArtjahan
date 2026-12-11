"""Combine three bounded diagnoses without creating author labels or model edits."""
from datetime import datetime,timezone
from prepare import OUT,ROOT,BASE,RAW,read,write,sha


def main():
    reports={name:read(OUT/path) for name,path in {
        'april_pair':'april_pair/summary.json',
        'april_mirror':'april_mirror/review.json',
        'winter_pair':'winter_pair/review.json'}.items()}
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value:raise AssertionError(name)
    for name,r in reports.items():check(name+'_checks_pass',r['all_checks_passed'])
    check('baseline_and_author_sources_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    check('runtime_and_model_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    queue=read(BASE/'next_level_review_queue.json')
    check('five_unknown_identities',len(queue['entries'])==5 and all(x['direct_author_status']=='unknown' for x in queue['entries']))
    bars=read(RAW)['bars'];bydate={datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d'):b for b in bars}
    pre,first,last=[bydate[d] for d in ['2025-04-11','2025-04-12','2025-04-13']]
    line=85007.7
    check('LP2_preceding_bar_not_crossing',pre['high']<line)
    check('LP2_first_bar_closed_beyond',first['open']<line<first['close'])
    check('LP2_return_bar_pierces_and_returns',last['open']>line and last['high']>line and last['close']<line)
    check('exact_April13_and_December2_endpoints',last['high']==86099 and bydate['2025-12-02']['low']==86148.4)
    check('winter_marginal_close_between_quotes',90589.8<bydate['2025-12-08']['close']==90598.0<90599.9)
    delta=reports['april_pair']['score_delta']
    check('April_score_components_sum',abs(sum(delta.values())-reports['april_pair']['total_score_delta'])<1e-10)
    check('April_mirror_not_false_author_negative',reports['april_mirror']['author_negative_proved'] is False
          and reports['april_mirror']['automatic_selection_error_proved'] is False)
    question=read(OUT/'pending_author_question.json')
    check('question_kept_pending_not_assumed_answer',question['status']=='asked_awaiting_author_reply' and question['answer'] is None)
    check('question_chart_bindings',all(sha(ROOT/p)==h for p,h in question['chart_bindings'].items()))
    rows=[]
    for e in queue['entries']:
        rows.append(dict(price=e['price'],origin_date_UTC=e['bsu_date_UTC'],kind=e['wick'],
            global_index=e['global_index'],historical_delta=e['delta'],author_status='unknown',
            current_decision=e['latest_accepted_baseline_selection']['decision'],
            review_group=e['review_group'],author_label_changed=False))
    write('summary.json',dict(schema='five_unlabelled_origin_diagnoses_v1',
        checked_utc=datetime.now(timezone.utc).isoformat(),reviewed_groups=3,reviewed_origins=rows,
        evidence_complete_for_bounded_questions=True,all_author_choices_resolved=False,
        author_negative_or_positive_inferred=False,checks=checks,all_checks_passed=all(checks.values()),
        main_findings=[
            'April6 score increase comes from later December1 confirmation, not its own large body.',
            'Full versus projected historical roles differ; this alone is not an author error or universal veto.',
            'April13 is the pierced returning bar of a valid foreign LP2; later mirror scope awaits author assessment.',
            'Winter representative changes through channel ordering and 17/30 versus 18/30 closes, not a larger working score.'],
        baseline_candidate=f'{BASE.name}/candidate',candidate_changed=False,working_selection_changed=False,
        active_model_changed=False,PN_graph_recomputed=False,overall_goal_complete=False,
        pending_author_question='pending_author_question.json',
        reports={k:f'{k}/'+('summary.json' if k=='april_pair' else 'review.json') for k in reports},
        checked_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [
            RAW,OUT/'april_pair/report.json',OUT/'april_pair/summary.json',OUT/'april_mirror/review.json',
            OUT/'winter_pair/review.json',OUT/'pending_author_question.json',OUT/'README.md']}))
    print(dict(checks=len(checks),reviewed_groups=3,author_labels_changed=False,candidate_changed=False))


if __name__=='__main__':main()
