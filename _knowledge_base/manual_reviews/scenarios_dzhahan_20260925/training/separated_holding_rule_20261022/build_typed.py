"""Keep separated confirmation admissible without mislabelling compact strength."""
from prepare import *
def main():
    target=OUT/'candidate_typed'
    if target.exists():raise RuntimeError('Typed candidate already exists')
    shutil.copytree(BASE/'candidate',target)
    source=(OUT/'candidate/engine/level_evidence_strength.py').read_text(encoding='utf-8')
    begin=source.index('def dense_stopping_group(');end=source.index('\ndef _dense_price_group(',begin)
    helper=source[begin:end].replace('def dense_stopping_group(','def separated_stopping_group(',1)
    path=target/'engine/level_evidence_strength.py';text=path.read_text(encoding='utf-8')
    text=text.replace('def dense_stopping_group(',helper+'\n\ndef dense_stopping_group(',1)
    text=text.replace('"""Density supports one held side; historical returns remain separate evidence.',
        '"""Optional compact-series strength evidence, not general limit admission.')
    old="    inflection = bool(level.inflection_check and level.inflection_check.get('status') == 'confirmed')"
    assert old in text;text=text.replace(old,
        "    separated = separated_stopping_group(contacts, contexts, level.price, chop_runs=chop_runs,\n"
        "        bars=bars, events=profile['events'])\n"+old,1)
    old="                  or bool(group and level.bsu_index in group['indices']))"
    assert old in text;text=text.replace(old,
        "                  or bool(group and level.bsu_index in group['indices'])\n"
        "                  or bool(separated and level.bsu_index in separated['indices']))",1)
    old="    # Arrival counts once per independent reaction. Body size is a separate"
    text=text.replace(old,
        "    # Separated confirmations admit their own price origin, but they are\n"
        "    # not a compact-series density/body bonus or a fabricated departure.\n"+old,1)
    old="    return {'valid': valid, 'bsu_body_atr': body, 'dense_group': group,"
    assert old in text;text=text.replace(old,old+"\n            **({'separated_stopping_group': separated} if separated else {}),",1)
    text=text.replace('A small BSU is valid when a dense held group supports it. Otherwise the',
        'A small BSU is valid when separated ordinary stops support it. Otherwise the')
    path.write_text(text,encoding='utf-8')
    # Consumers that admit a known original foundation must see the separated
    # proof too; the later fresh-retest itself retains its ordinary-role checks.
    path=target/'engine/fresh_retest_context.py';text=path.read_text(encoding='utf-8')
    text=text.replace('from .level_evidence_strength import dense_stopping_group',
        'from .level_evidence_strength import dense_stopping_group, separated_stopping_group')
    old="    clean = profile.get('clean_limit_group')"
    text=text.replace(old,
        "    separated = separated_stopping_group(contacts, contexts, level.price,\n"
        "        chop_runs=chop_runs, bars=bars, events=profile['events'])\n"+old,1)
    old="    for name, obj in (('dense_group', dense), ('clean_limit_group', clean),"
    assert old in text;text=text.replace(old,
        "    for name, obj in (('separated_stopping_group', separated), ('dense_group', dense), ('clean_limit_group', clean),",1)
    path.write_text(text,encoding='utf-8')
    print('Typed separated confirmation; compact-series bonus remains separate.')
if __name__=='__main__':main()
