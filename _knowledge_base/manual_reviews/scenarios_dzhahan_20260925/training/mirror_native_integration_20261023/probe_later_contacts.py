"""Read-only, source-selected probes of later own roles under foreign provenance."""
from prepare import *
from copy import deepcopy
import importlib,importlib.util,inspect,sys

def module(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s)
    sys.modules[name]=m;s.loader.exec_module(m);return m

def main():
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_later_probe_fixture')
    source=inspect.getsource(f.fixture).replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",'PREFS')
    ns=dict(f.__dict__,BASE=BASE,PREFS=PREFS);exec(compile(source,'<current fixture>','exec'),ns)
    c=ns['fixture'](BASE/'candidate')
    g=importlib.import_module(c['d'].__package__+'.level_structure')
    helper=module(SOURCE/'mirror_experiment/independent_mirror_certificate.py','_later_probe_certificate')
    params=c['d'].structure_params(c['params']);bars=c['bars'];atrs=g.atr_series(bars,params.atr_period)
    target=read(SOURCE/'group_supervision.json');price=target['computational_reference_price']
    seed=target['formation_members'][0]['global_index']-c['offset'];kind=target['formation_members'][0]['kind']
    entries=[*target['formation_members'][1:],*(x['identity'] for x in target['confirmations'])]
    observations=[]
    for identity in entries:
        i=identity['global_index']-c['offset'];prefix=bars[:i+1];p=helper.closed_params(params,i+1)
        own=g.level_profile(prefix,price,seed,kind,helper.own_geometry_params(p),atrs[:i+1])
        events=[e for e in own['events'] if e['index']==i and e['kind']==identity['kind']]
        sources,reason=helper._foreign_sources(prefix,i,price,identity['kind'],p,atrs[:i+1],g)
        observations.append(dict(identity=identity,own_events=deepcopy(events),
            foreign_sources=deepcopy(sources),refusal=reason,
            own_ordinary_contact=any(e['role'] in ('touch','near_touch') and e['confirms_level'] for e in events),
            exact_foreign_sources_verified=sources is not None,
            available_at_ms=identity['actual_close_time_ms']))
    paths=[Path(__file__),SOURCE/'group_supervision.json',SOURCE/'mirror_experiment/independent_mirror_certificate.py',
        BASE/'result/preselection.json',BASE/'result/historical_PN_context.json']
    write(OUT/'later_confirmation_probe.json',dict(schema='independent_later_contact_source_probe_v1',
        observations=observations,scope='diagnostic source-based probe only; no scope/scoring/admission changes',
        source_hashes={rel(p):sha(p) for p in paths},author_labels_changed=False))
    print([dict(date=x['identity']['date_UTC'],ordinary=x['own_ordinary_contact'],
        foreign_verified=x['exact_foreign_sources_verified'],reason=x['refusal']) for x in observations])

if __name__=='__main__':main()
