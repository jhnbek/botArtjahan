"""Keep primary context distinct from the chronological implementation choice."""
from prepare import OUT,T,ROOT,BASE,PREVIOUS,read,write,sha

def main():
    entries=[]
    specs=[('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,679,
            'Historical origin is the meaningful turn, not a later false-breakout wick.'),
           ('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',175,209,
            'Historical opposite-side contacts can support a mirror; origin and later contact have distinct roles.')]
    for path,first,last,meaning in specs:
        p=ROOT/path
        entries.append(dict(path=path,sha256=sha(p),first_line=first,last_line=last,
            exact_context='\n'.join(p.read_text(encoding='utf-8-sig').splitlines()[first-1:last]),
            relevant_meaning=meaning))
    write('source_context.json',dict(primary_contexts=entries,
        author_sources=[dict(path=(BASE/n).relative_to(ROOT).as_posix(),sha256=sha(BASE/n))
                        for n in ['author_instruction.json','author_neighbor_reaffirmation.json','role_supervision.json']],
        preceding_diagnosis=dict(path=(PREVIOUS/'parent_admission_audit.json').relative_to(ROOT).as_posix(),
                                sha256=sha(PREVIOUS/'parent_admission_audit.json')),
        engineering_implementation='Retain full closed-history role provenance, resolve dependencies at the information availability time, then project to the unchanged working calendar window.',
        not_claimed_as_primary_source_rule=['No quoted universal time or ATR threshold for revising a graph.',
            'No automatic return of all historical levels or transfer of old outside-window price vetoes.',
            'No universal exception for every numerical piercing above0.03percent.',
            'No admission based on a future confirmation or a manually named desired price.'],
        all_new_work_research_only=True))
    print('Primary source context saved.',flush=True)

if __name__=='__main__':main()
