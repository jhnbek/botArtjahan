"""Apply a bounded pattern-context change to the copied research candidate."""
from pathlib import Path
D=Path(__file__).resolve().parent
def edit(name,old,new):
    p=D/name;s=p.read_text('utf8');assert s.count(old)==1,(name,old,s.count(old))
    p.write_text(s.replace(old,new),'utf8')

for name in ['historical_protection.py','pn_causal_lineage.py','candidate/engine/level_structure.py','candidate/engine/level_origin_context.py','candidate/engine/level_discovery.py']:
    p=D/name;s=p.read_text('utf8')
    # Insert after future imports, before the first ordinary import.
    lines=s.splitlines(keepends=True)
    start=next(i for i,line in enumerate(lines) if (line.startswith('import ') or line.startswith('from ')) and not line.startswith('from __future__'))
    lines.insert(start,'from chop_context import separated_prebar, continues_crossing, qualifying_two_bar_return\n')
    p.write_text(''.join(lines),'utf8')

edit('historical_protection.py',
 "            if side_close < 0:\n                role, participants, known = 'false_breakout', [current], current",
 "            if continues_crossing(closed, current, price):\n                role, participants, known = 'chop', [current], current\n            elif side_close < 0:\n                role, participants, known = 'false_breakout', [current], current")
edit('historical_protection.py',
 "                if sign * (_get(returning, 'close') - price) >= 0:",
 "                if (not separated_prebar(closed, current, price)\n                        or sign * (_get(returning, 'close') - price) >= 0):")
edit('historical_protection.py',
 '                entry_context_only=True, confirms_level=False, positive_strength_contribution=False,',
 "                entry_context_only=role != 'chop', confirms_level=False, positive_strength_contribution=False,")
edit('pn_causal_lineage.py',
 "                if pierced and sign*(bar.close-parent['price']) > 0:",
 "                if (pierced and sign*(bar.close-parent['price']) > 0\n                        and separated_prebar(closed, current, parent['price'])):")
edit('candidate/engine/level_discovery.py',
 '    if first + 1 >= min(len(bars), end):',
 '    if first + 1 >= min(len(bars), end) or not separated_prebar(bars, first, price):')
edit('candidate/engine/level_structure.py',
 "    if index and sign*(bars[index-1].open-price) < 0 < sign*(bars[index-1].close-price) and sign*(bar.close-price) < 0:",
 "    if index and qualifying_two_bar_return(bars, index-1, price, kind == 'H', index+1):")
edit('candidate/engine/level_structure.py',
 "        if j and sign*(bars[j-1].open-price) < 0 < sign*(bars[j-1].close-price):",
 "        if j and qualifying_two_bar_return(bars, j-1, price, kind == 'H', j+1):")
edit('candidate/engine/level_structure.py',
 "            if end_side > 0:\n                if start_side >= 0 or i+1 >= len(bars) or sign*(bars[i+1].close-price) >= 0:",
 "            if continues_crossing(bars, i, price) and start_side < 0:\n                role = 'chop'\n            elif end_side > 0:\n                if (not separated_prebar(bars, i, price) or start_side >= 0\n                        or i+1 >= len(bars) or sign*(bars[i+1].close-price) >= 0):")
edit('candidate/engine/level_origin_context.py',
 "            if closed > 0:\n                if (current < origin.get('two_bar_earliest_index', index+1)",
 "            if continues_crossing(bars, current, price) and opened < 0:\n                role = 'chop'\n            elif closed > 0:\n                if (not separated_prebar(bars, current, price)\n                        or current < origin.get('two_bar_earliest_index', index+1)")
edit('candidate/engine/level_origin_context.py',
 "            if role == 'chop' and current-1 not in repeated:",
 "            if role == 'chop' and current-1 not in repeated and not continues_crossing(bars, current, price):")
edit('historical_protection.py',
 "            elif side_close < 0:",
 "            elif side_close < 0 and separated_prebar(closed, current, price):")
edit('candidate/engine/level_structure.py',
 "                role = 'chop' if (i, kind) in repeated else 'false_breakout'",
 "                if not separated_prebar(bars, i, price):\n                    continue\n                role = 'chop' if (i, kind) in repeated else 'false_breakout'")
edit('candidate/engine/level_origin_context.py',
 "                role = 'chop' if current in repeated else 'false_breakout'",
 "                if not separated_prebar(bars, current, price):\n                    current += 1\n                    continue\n                role = 'chop' if current in repeated else 'false_breakout'")
print('Patched LP1/LP2 prebar guards and observed chop classification; price-piercing and strength formulas untouched.')
