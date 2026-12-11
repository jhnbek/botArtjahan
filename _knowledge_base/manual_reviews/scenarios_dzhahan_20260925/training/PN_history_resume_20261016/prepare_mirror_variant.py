"""Separate the shared-contact correction from the PN-history change."""
import ast
import shutil
from prepare import OUT,write,sha

FUNCTION='''def historical_mirror_confirmation(bars: list[Bar], i: int, kind: str, atr: float,
                                   p: DiscoveryParams) -> dict:
    """Prior ordinary opposite-side contact using the shared contact predicate.

    Use the historical contact's own causal scale and validation. Keep the
    existing historical separation and subsequent close-through condition;
    do not add a second distance cap measured on the later origin's ATR.
    """
    price = bars[i].high if kind == 'H' else bars[i].low
    prefix = bars[:i]
    params = structure_params(p)
    atrs = atr_series(prefix,p.atr_period)
    for j in range(i-p.paranormal_lookback-1, -1, -1):
        old = bars[j]
        if kind == 'H':
            touched = old.close > price
            crossed = touched and any(b.close < price-p.post_chop_reaction_atr*atr for b in bars[j+1:i])
        else:
            touched = old.close < price
            crossed = touched and any(b.close > price+p.post_chop_reaction_atr*atr for b in bars[j+1:i])
        contact = confirming_contact(prefix,j,price,'L' if kind=='H' else 'H',params,atrs) if touched else None
        if crossed and contact is not None and contact['known_index'] < i:
            return {'index':j, 'time':bar_time(old), 'price':old.low if kind=='H' else old.high,
                    'contact_rule':contact['contact_rule'],
                    'contact_known_index':contact['known_index'],
                    'contact_known_at_ms':bars[contact['known_index']].open_time+86_400_000,
                    'contact_atr':atrs[j],
                    'contact_tolerance_source':'shared_confirming_contact'}
    return {}
'''

def main():
    target=OUT/'mirror_candidate'
    shutil.copytree(OUT/'candidate',target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=target/'engine/level_discovery.py'
    source=path.read_text(encoding='utf-8-sig');lines=source.splitlines(keepends=True)
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='historical_mirror_confirmation')
    before=''.join(lines[node.lineno-1:node.end_lineno])
    replacement=''.join(lines[:node.lineno-1])+FUNCTION+''.join(lines[node.end_lineno:])
    compile(replacement,str(path),'exec');path.write_text(replacement,encoding='utf-8')
    write('mirror_variant_change.json',dict(
        change='Use the shared ordinary-contact predicate for historical mirror distance; retain the old side, separation and close-cross rules.',
        old_function=before,new_function=FUNCTION,
        origin_ATR_prefilter_removed=True,shared_contact_threshold_changed=False,
        post_chop_reaction_parameter_preserved=True,PN_history_same_as_candidate=True,
        manual_origin_exceptions=False,full_automatic_Nov13_confirmation_claimed=False,
        modified_path=path.relative_to(OUT).as_posix(),modified_sha256=sha(path)))
    print('Separate mirror candidate prepared.',flush=True)

if __name__=='__main__':main()
