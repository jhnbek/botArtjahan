"""Record the author rejection and build an isolated channel-role correction."""
from pathlib import Path
from copy import deepcopy
import json,hashlib,shutil,importlib.util,sys,inspect
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'separated_holding_rule_20261022';PREVIOUS=T/'continuation_reaction_review_20261022'
PARENT=T/'author_channel_accumulation_20261022/source_preferences_v31.json'
PREFS=OUT/'source_preferences_v32.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def fixture(candidate):
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_noise_fixture')
    source=inspect.getsource(f.fixture).replace("BASE/'result/","BASE/'result_typed/")
    source=source.replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",'PREFS')
    ns=dict(f.__dict__,BASE=BASE,PREFS=PREFS)
    exec(compile(source,'<current_fixture>','exec'),ns)
    return ns['fixture'](candidate),f
def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        data=read(PREVIOUS/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        write(OUT/name,data)
    quote='уровень от 2 марта слабый очень много шума, на этом уровне будем ловить очень много стопов.  '
    write(OUT/'author_reply.json',dict(verbatim=quote,source_kind='direct_user_message',
        responds_to='BTC_70066_MAR2_AUG19_VS_71805',question_source=rel(PREVIOUS/'questions.json'),
        interpreted_working_selection=False,geometric_existence_not_supervised=True,
        general_continuous_holding_requirement_not_restored=True))
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path);bar=market['bars'][496]
    assert bar['high']==70066 and bar['open_time_ms']==1772409600000
    sid='A20261023_MAR2_70066_NOISY_WEAK_WORKING'
    prefs=deepcopy(read(PARENT))
    prefs['sources'][sid]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        source_kind='direct_user_reply',json_pointer='/verbatim',quote=quote,verified_verbatim_chat=True)
    label=dict(id=sid,type='author_scoped_exact_origin_working_selection_only',status='explicit_author_weak_noisy_working_rejection',
        symbol='BTCUSDT',exchange='bybit',market='linear',interval='1d',price=70066.,bsu_date='2026-03-02',wick='H',
        existence=None,existence_supervised=False,foundation_existence_label=None,
        independent_author_level_origin=None,working_selection=False,selection_label=0,author_source_ids=[sid],
        observed_origin_identity=dict(source_path=rel(market_path),source_sha256=sha(market_path),json_pointer='/bars/496',
            open_time_ms=bar['open_time_ms'],bar_open_UTC='2026-03-02T00:00:00Z',actual_close_time_ms=bar['open_time_ms']+86400000,
            OHLC={k:bar[k] for k in ('open','high','low','close')},wick='high',observed_wick_price=70066.,price_identity_exact=True),
        reason_codes=['weak_working_level','excessive_local_noise','author_expects_frequent_stopouts'],
        label_scope='Reject the reviewed March2 line for working trading quality; this does not erase geometric contacts or all separated limit groups.',
        raw_candidate_deletion_authorized=False,runtime_price_blacklist_authorized=False,universal_all_context_price_rejection=False,
        no_new_numeric_threshold=True,exact_working_selection_evaluation_eligible=True,available_to_training_after_author_reply_only=True)
    prefs['author_scoped_origin_selection_reviews'].append(label)
    prefs['parent_binding']=dict(path=rel(PARENT),sha256=sha(PARENT))
    prefs['version_note']='v32: reviewed High March2 2026 / 70066 is weak and noisy for working trading; no new numeric noise threshold.'
    write(PREFS,prefs)
    assert all(prefs[k]==v for k,v in read(PARENT).items() if k not in ('sources','parent_binding','version_note','author_scoped_origin_selection_reviews'))
    assert prefs['author_scoped_origin_selection_reviews'][:-1]==read(PARENT)['author_scoped_origin_selection_reviews']
    questions=deepcopy(read(PREVIOUS/'questions.json'));questions['pending_count']=0
    questions['questions'][0].update(status='answered_working_rejection',answer=quote,answer_source=rel(OUT/'author_reply.json'),author_selection_label=False)
    write(OUT/'questions.json',questions)
    if not (OUT/'candidate').exists():shutil.copytree(BASE/'candidate_typed',OUT/'candidate')
    write(OUT/'registration.json',dict(all_checks_passed=True,previous_labels_preserved=True,new_working_negative_labels=1,
        raw_existence_labels_added=0,new_numeric_thresholds=0,source_hashes={rel(PARENT):sha(PARENT),rel(market_path):sha(market_path)},
        author_label=label))
    print('v32 saved; March2 working rejection registered; old labels preserved.')
if __name__=='__main__':main()
