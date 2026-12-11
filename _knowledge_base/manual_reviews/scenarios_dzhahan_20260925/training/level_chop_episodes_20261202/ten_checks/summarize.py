"""Validate the ten checks and retain the exact group-to-neighbor decision chains."""
from datetime import date, timedelta
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
TRAINING = STAGE.parent


def read(path):
    return json.loads(path.read_bytes())


def main():
    entries = read(HERE/'entry_sources.json')
    check = []
    for level in ('100688','114710'):
        result = entries['local_lines'][level]
        assert not result['executable_line_matches'] and not result['visible_chart_matches_within_one_pixel']
        check.append(dict(id=f'local_BTC_{level}',evidence='entry_sources.json',checked_BTC_cases=entries['btc_cases'],
            exact_reviewed_examples=0,independent_selection_rule_established=False))
    hype=entries['HYPE97']
    assert hype['H1_local_reference_y']<hype['H1_blue_trading_y'] and hype['H1_local_estimated_price']>hype['trading_line']
    check.append(dict(id='local_marker_HYPE97',evidence='entry_sources.json',same_level_as_entry=False))
    case=read(HERE/'case1.json')
    assert case['frames'][0]['cutoff_utc'].startswith('2026-05-10')
    assert case['frames'][1]['cutoff_utc'].startswith('2026-05-12')
    alias=read(TRAINING/'author_81787_same_boundary_20261130/author_reply.json')
    assert '82 055,6' in alias['question'] and '81 787' in alias['question']
    origin_review=next(r for r in read(TRAINING/'contact_LP_credit_20261202/source_preferences_v53.json')['preferences']
                       if r['id']=='P817_LP_REANCHOR')
    assert origin_review['preferred']['observed_OHLC_identity']['bar_open_UTC'][:10]=='2026-05-05'
    assert origin_review['preferred']['reference_price']==81787 and origin_review['disfavored']['reference_price']==82450
    def classify(frame):
        return dict(cutoff_utc=frame['cutoff_utc'],
            exact_band_working=[r['price'] for r in frame['rows'] if r['decision']=='kept'],
            nearest_working=frame['nearest_working']['price'],
            nearest_is_author_alias=frame['nearest_working']['price']==82055.6)
    check.append(dict(id='BTC1_working_line_before_LP',evidence='case1.json',frame_results=[
        classify(frame) for frame in case['frames']],author_origin_journal_line=106,author_level=81787,
        author_original_anchor='2026-05-05',author_two_bar_LP=['2026-05-10','2026-05-11'],same_boundary_reference='author_81787_same_boundary_20261130/author_reply.json'))
    archive = TRAINING/'author_Aug29_neighbor_20261127/validation_plan/final_current/selection_audit.json'
    by_price={r['price']:r for r in read(archive)}
    for key in ('89243','110555','111968'):
        group=read(HERE/f'{key}.json')
        f1,f2=group['frames']
        assert date.fromisoformat(f1['cutoff_utc'][:10])+timedelta(days=1)==date.fromisoformat(f2['cutoff_utc'][:10])
        chains=[]
        for member in group['reference_frame']['rows']:
            row=by_price[member['price']]
            chain=[]
            while True:
                price=row['price']
                if any(s['price']==price for s in chain):
                    raise ValueError('cyclic representative chain')
                chain.append(dict(price=price,origin=row['bsu_time'][:10],decision=row['decision'],
                                  reasons=row['reasons']))
                parent=row.get('representative_price') or row.get('stronger_price')
                if parent is None:
                    break
                row=by_price[parent]
            chains.append(chain)
        check.append(dict(id=f'BTC_group_{key}',evidence=f'{key}.json',latest_frame_selection_chains=chains))
    role=read(HERE/'111950_role.json')
    assert role['original']['confirmed_turn'] and not role['reviewed_role']['confirmed_turn']
    assert role['original']['group_dates']==role['reviewed_role']['group_dates']
    source_group=read(HERE/'111968.json')
    author=next(r for r in source_group['author_journal'] if r['line']==role['source_line'])
    assert author['price']==111950. and author['anchor']=='2025-08-02' and author['review_mode']=='inflection'
    check[-1].update(typed_role_control='111950_role.json',working_delta=role['working_delta'],
        reviewed_origin=dict(market='BTCUSDT',interval='D1',bar_date=author['anchor'],price=author['price'],
            confirmed_inflection=False,limit_level=True,mirror_level=True,source_line=author['line'],
            author_quote=author['author_text'],source='_knowledge_base/user_level_feedback.jsonl',
            source_sha256=source_group['journal_sha256'],label_is_retrospective=True,
            date_specific_working_price_chosen_by_author=None))

    comparisons=0
    for symbol in ('BNBUSDT','LTCUSDT','WLDUSDT'):
        path,=(STAGE/'remaining_levels').glob(f'{symbol}_*_from_2024-01-01.json')
        transfer=read(path)
        assert transfer['closed_D1']==(date.fromisoformat(transfer['cutoff'])-date(2024,1,1)).days
        assert all(day<transfer['cutoff'] for day in transfer['available_later_contacts'])
        assert transfer['target']['origin']!=transfer['preselection']['exact_price_representatives'][0]['origin']
        direct=len(transfer['comparisons'])
        comparisons+=direct
        check.append(dict(id=f'neighbor_{symbol}_2024',evidence=path.relative_to(STAGE).as_posix(),
            target=transfer['target']['price'],examined_origin=transfer['target']['origin'],
            actual_representatives=transfer['preselection']['exact_price_representatives'],
            nearest_working=transfer['nearest_working'],direct_comparisons_on_frame=direct,
            substitutions=sum(c['substituted'] for c in transfer['comparisons'])))
    wld=read(HERE/'WLD_check.json')
    assert check[-1]['id']=='neighbor_WLDUSDT_2024'
    assert wld['author_working_price']==check[-1]['target'] and wld['robot_working_price']==check[-1]['nearest_working']['price']
    check[-1].update(independent_author_review='WLD_author.json',dated_verification='WLD_check.json',
                     exact_price_matches_author=False,explicit_turn_role_label=False)
    assert len({r['id'] for r in check})==len(check)==10 and comparisons==14
    report=dict(checks=check,new_comparisons=comparisons,earlier_comparisons=99,
        total_comparisons_across_dated_frames=99+comparisons,
        global_rules_changed=False,weights_changed=False,entry_profitability_measured=False)
    (HERE/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Completed',len(check),'checks;',comparisons,'additional comparisons.')


if __name__=='__main__':
    main()
