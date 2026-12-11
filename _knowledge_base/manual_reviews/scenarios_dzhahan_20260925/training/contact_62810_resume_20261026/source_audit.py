"""Bind reviewed primary teaching and author context for this experiment."""
from prepare import OUT,T,ROOT,BASE,AUTH,read,save,sha,rel

def main():
    former=read(BASE/'contact_62810/report.json')
    primary=former['primary_contexts']
    for item in primary:
        p=ROOT/item['path']
        item['sha256']=sha(p)
        item['context']='\n'.join(p.read_text(encoding='utf-8').splitlines()[item['line_start']-1:item['line_end']])
    author=[]
    for stage,name,meaning in [
        ('foreign_contact_scope_20261014','author_instruction.json','Own-line ordinary contact and another line false breakout are distinct roles; no general numeric tolerance supplied.'),
        ('mirror_native_integration_20261023','author_independent_foundations.json','A single strong origin is not mandatory; limit, mirror and PN evidence can be independent or combined.'),
        ('separated_holding_rule_20261022','author_reply.json','Holding on separated days with rebounds; uninterrupted holding is not mandatory.'),
        ('author_channel_accumulation_20261022','author_reply.json','Aug6 context is accumulation62240–65770; a strong move may start between levels. Not an exact62810 label.'),
        ('weak_68839_continuation_20261020','author_reply.json','Aug20 growth is continuation, not proof of a separate reaction from68839. Do not transfer its negative price label.'),
        ('author_one_ATR_spacing_20261026','author_confirmation.json','Explicit current under1dailyATR rule removes strictly weaker neighbor;59081 out.')]:
        p=T/stage/name
        author.append(dict(path=rel(p),sha256=sha(p),interpretation=meaning))
    save(OUT/'source_audit.json',dict(
        primary_contexts=primary,author_contexts=author,
        active_preferences=dict(path=rel(AUTH/'source_preferences_v33.json'),sha256=sha(AUTH/'source_preferences_v33.json')),
        prior_contact_diagnostic=dict(path=rel(BASE/'contact_62810/report.json'),sha256=sha(BASE/'contact_62810/report.json')),
        scope='Contact-role recovery and later movement attribution are distinct tests.',
        exact62810_author_selection_label_found=False,
        engineering_subset='Existing natively qualified limit plus independently stopped same-side pair and singleton foreign LP1; no new quote or numeric threshold.',
        unresolved='Whether this exact62810 line has independent useful strength within author accumulation and how to attributeAug17–21.'
    ))
    print('Primary contexts and author scope saved.')

if __name__=='__main__':main()
