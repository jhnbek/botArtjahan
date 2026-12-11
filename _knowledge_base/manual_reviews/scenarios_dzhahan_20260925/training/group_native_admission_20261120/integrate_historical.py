"""Install the independently reviewed producer into the isolated candidate."""
from common import *

source=OUT/'historical_consumer/historical_second_crossing_v2.py'
assert sha(source)=='385fc934f00b2648bb4dca7f4e91bb4c7aae3ceafb9623d56a5b51054368336c'
engine=OUT/'candidate_final/engine'
assert not (engine/'historical_second_crossing.py').exists()
(engine/'historical_second_crossing.py').write_bytes(source.read_bytes())
p=engine/'breakout_attribution.py'
s=p.read_text(encoding='utf-8')
s=s.replace('self.lookup={};self.applied={};self.refused={}',
'''self.lookup={};self.applied={};self.refused={}
        self.subject_levels={(level.bsu_index,level.price):level for level in levels}
        self.historical_subjects={}
        self.reaction_bars=params.working_reaction_bars''',1)
old='''    def for_subject(self, origin_index, price, kind=None):
        return self.late_contacts.for_subject(origin_index, price, kind)'''
new='''    def for_subject(self, origin_index, price, kind=None):
        base=self.late_contacts.for_subject(origin_index,price,kind)
        level=self.subject_levels.get((origin_index,price))
        if level is None or not level.structure.get('independent_mirror_formation'):
            return base
        identity=(origin_index,price,base.origin_kind)
        if identity not in self.historical_subjects:
            from .historical_second_crossing import HistoricalSecondCrossingSubject
            self.historical_subjects[identity]=HistoricalSecondCrossingSubject(
                base,level.structure,self.reaction_bars)
        return self.historical_subjects[identity]'''
assert old in s;s=s.replace(old,new)
old='''                    late_ordinary_contacts=self.late_contacts.export())'''
new='''                    late_ordinary_contacts=self.late_contacts.export(),
                    historical_mirror_second_crossing=[dict(
                        origin_index=k[0]+self.offset,price=k[1],kind=k[2],
                        prepared=list(subject.prepared.values()),
                        applied=list(subject.applied.values()))
                        for k,subject in sorted(self.historical_subjects.items())])'''
assert old in s;s=s.replace(old,new)
p.write_text(s,encoding='utf-8')
p=OUT/'replay_final.py';s=p.read_text(encoding='utf-8')
needle="    assert cached['source_market_sha256'] == sha(MARKET)"
s=s.replace(needle,needle+'''
    extra_frames=[OUT/'historical_consumer/closed_459_guarded_frame.json',
                  PREV/'historical_episode/closed_460_guarded_frame.json']
    for path in extra_frames:
        item=read(path)
        assert item['source_market_sha256']==sha(MARKET)
        cached['frames'].append(item)
''')
s=s.replace("               *(OUT/'candidate_final').rglob('*.py')]", "               *extra_frames, *(OUT/'candidate_final').rglob('*.py')]")
p.write_text(s,encoding='utf-8')
print('Integrated reviewed historical producer; source hash verified')
