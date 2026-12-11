"""Compose the new negative-quality observer after all existing routes."""
import argparse
from common import *

parser=argparse.ArgumentParser();parser.add_argument('--helper',required=True);parser.add_argument('--sha',required=True)
args=parser.parse_args();source=OUT/args.helper
assert sha(source)==args.sha
engine=OUT/'candidate/engine';target=engine/'retrospective_current_transition.py'
assert not target.exists();target.write_bytes(source.read_bytes())
p=engine/'breakout_attribution.py';s=p.read_text(encoding='utf-8')
s=s.replace('        self.historical_subjects={}\n','        self.historical_subjects={}\n        self.current_mirror_subjects={}\n',1)
old='''        return self.historical_subjects[identity]'''
new='''        if identity not in self.current_mirror_subjects:
            from .retrospective_current_transition import CurrentMirrorReactionSubject
            self.current_mirror_subjects[identity]=CurrentMirrorReactionSubject(
                self.historical_subjects[identity],base,level.structure,self.reaction_bars)
        return self.current_mirror_subjects[identity]'''
assert s.count(old)==1;s=s.replace(old,new)
old='''                        for k,subject in sorted(self.historical_subjects.items())])'''
new='''                        for k,subject in sorted(self.historical_subjects.items())],
                    current_mirror_retrospective_quality=[dict(
                        origin_index=k[0]+self.offset,price=k[1],kind=k[2],
                        prepared=list(subject.prepared.values()),
                        applied=list(subject.applied.values()),
                        input_refusals=list(subject.input_refusals.values()))
                        for k,subject in sorted(self.current_mirror_subjects.items())])'''
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf-8')
save(OUT/'integration_binding.json',dict(source=rel(source),source_sha256=sha(source),target=rel(target),
    target_sha256=sha(target),composition='original routes -> historical v3 -> current mirror negative-quality observer',
    manual_price_or_date_rules_added=False))
print('Integrated separate current-group quality observer; original routes retain precedence')
