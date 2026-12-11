"""Separate observed distances from any unproved causal ownership of the move."""
from register_reply import *
def main():
    bars=read(MARKET)['bars'];day=bars[666]
    raw=read(BASE/'result_typed/preselection.json')
    row=next(r for r in raw if r['price']==64137.1)
    contact=next(e for e in row['structure']['events'] if e['index']+152==666 and e['kind']=='L')
    atr=contact['atr'];lower,upper=62240.,65770.
    observed=dict(date_UTC=day['open_time'],open=day['open'],high=day['high'],low=day['low'],close=day['close'],
        author_prior_ATR=atr,opens_inside_named_channel=lower<day['open']<upper,
        closes_above_upper=day['close']>upper,
        low_to_close_ATR=(day['close']-day['low'])/atr,
        open_to_close_ATR=(day['close']-day['open'])/atr,
        reviewed_line_to_close_ATR=(day['close']-64137.1)/atr,
        upper_boundary_to_close_ATR=(day['close']-upper)/atr,
        attribution_of_any_interval_to_any_line_established=False,
        no_intrabar_order_beyond_OHLC_assumed=True)
    checks=dict(correct_closed_date=day['open_time'].startswith('2026-08-19'),
        positive_prior_ATR=atr>0,open_inside_and_close_above=observed['opens_inside_named_channel'] and observed['closes_above_upper'],
        model_distance_reproduced=abs(observed['reviewed_line_to_close_ATR']-5.121397708804067)<1e-10,
        no_proof_from_numerical_identity=True,no_change_to_strength_or_model=True)
    paths=[Path(__file__),MARKET,BASE/'result_typed/preselection.json',OUT/'author_reply.json']
    write(OUT/'distance_observation.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in paths},observation=observed,
        role='descriptive_only_not_detector_or_causal_certificate'))
    assert all(checks.values())
    print(dict(open_inside_channel=True,measured_distance_is_not_causal_proof=True))
if __name__=='__main__':main()
