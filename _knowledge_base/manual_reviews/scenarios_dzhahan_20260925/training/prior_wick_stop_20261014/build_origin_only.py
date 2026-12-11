"""Separate an origin-stop veto from later ordinary reaction evidence.

The first experiment removed a later contact at an independently evidenced
inflection (81787), which is outside the author's rejection of a new Aug23 BSU.
Preserve that failed experiment and narrow the role, without prices or weights.
"""
from pathlib import Path
import shutil,json
from prepare import OUT,BASE,ROOT,read,sha,write

def main():
    dest=OUT/'origin_only';dest.mkdir(exist_ok=False)
    shutil.copytree(OUT/'candidate',dest/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=dest/'candidate/engine/level_selection.py';text=path.read_text('utf8')
    old='def stopping_contexts(bars, price, events, p, runs=()):'
    assert text.count(old)==1
    text=text.replace(old,'def stopping_contexts(bars, price, events, p, runs=(), *, origin_index=None):')
    old="        prior_wick_veto = (reason == 'incoming_stop' and\n"
    assert text.count(old)==1
    text=text.replace(old,"        prior_wick_veto = (i == origin_index and reason == 'incoming_stop' and\n")
    old="        contexts = stopping_contexts(bars, level.price, profile['events'], p, chop['runs'])"
    assert text.count(old)==1
    text=text.replace(old,"        contexts = stopping_contexts(bars, level.price, profile['events'], p, chop['runs'],\n"
                         "                                     origin_index=level.bsu_index)")
    path.write_text(text,'utf8')
    text=(OUT/'evaluate.py').read_text('utf8')
    text=text.replace('from prepare import OUT,T,ROOT,BASE,Q,read,sha,write',
        "sys.path.insert(0,str(Path(__file__).resolve().parent.parent))\n"
        "from prepare import OUT as STAGE,T,ROOT,BASE,Q,read,sha\n"
        "OUT=Path(__file__).resolve().parent\n"
        "def write(name,value):\n"
        "    path=OUT/name\n"
        "    if path.exists():raise FileExistsError(path)\n"
        "    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\\n','utf8')")
    text=text.replace("NAME='_prior_wick_stop_candidate'","NAME='_origin_only_stop_candidate'")
    text=text.replace("selector.stopping_contexts(b,100.,[event(3)],p)","selector.stopping_contexts(b,100.,[event(3)],p,origin_index=3)")
    text=text.replace("selector.stopping_contexts(b,100.,[event(2),event(3)],p)","selector.stopping_contexts(b,100.,[event(2),event(3)],p,origin_index=3)")
    marker="    b[3].open=99.5\n"
    assert text.count(marker)==1
    text=text.replace(marker,"    later=selector.stopping_contexts(b,100.,[event(3)],p,origin_index=0)[3,'H']\n"
        "    check('later_contact_not_a_new_origin_stop',later['basis']=='incoming_stop')\n"+marker)
    text=text.replace("OUT/'runtime_before.json'","STAGE/'runtime_before.json'")
    text=text.replace("OUT/'source_preferences_v3.json'","STAGE/'source_preferences_v3.json'")
    text=text.replace("schema='prior_wick_incoming_stop_guard_v1'","schema='prior_wick_own_origin_stop_guard_v2'")
    marker="    checks['sep18_own_confirmation_preserved']="
    assert text.count(marker)==1
    text=text.replace(marker,"    assert new[81787.]['decision']=='kept'\n"
        "    assert new[81787.]['reaction_episodes']==old[81787.]['reaction_episodes']\n"
        "    checks['81787_later_reaction_and_its_known_date_preserved']=True\n"+marker)
    (dest/'evaluate.py').write_text(text,'utf8')
    write('origin_only_revision_scope.json',dict(
        parent_result_sha256=sha(OUT/'result.json'),
        failed_v1_not_promoted=True,changed_semantic_scope='Only the price origin is tested as a new incoming stop; later ordinary contacts do not assert a new BSU.',
        regression_evidence=dict(price=81787.,origin='2026-05-05',removed_contacts=['2026-05-07','2026-05-12'],
            independent_basis='confirmed_inflection',basis_known_after='2026-05-18',
            accepted_reaction_known_after='2026-05-22',
            no_backdating_to_contact_date=True),
        v2_not_a_price_exception=True,numeric_thresholds_unchanged=True,
        changed_candidate_files=['engine/level_selection.py'],
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),dest/'evaluate.py',dest/'candidate/engine/level_selection.py']},
        author_question_not_reopened=True))
    print('Preserved failed broad guard; built origin-only revision with unchanged later contacts.')

if __name__=='__main__':main()
