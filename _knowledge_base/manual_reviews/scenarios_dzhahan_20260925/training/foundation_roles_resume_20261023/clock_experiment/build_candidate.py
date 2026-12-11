"""Build one isolated clock correction; the active candidate is read-only."""
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent


def change(path,old,new):
    text=path.read_text(encoding='utf-8')
    assert text.count(old)==1,(path,old)
    path.write_text(text.replace(old,new),encoding='utf-8')


def main():
    candidate=STAGE/'candidate_clock'
    assert not candidate.exists(),'Do not overwrite a built candidate'
    shutil.copytree(T/'mirror_native_integration_20261023/candidate',candidate,
                    ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    engine=candidate/'engine'
    shutil.copyfile(OUT/'independent_limit_clock.py',engine/'independent_limit_clock.py')
    path=engine/'independent_limit_foundation.py'
    old="        recovered.append(profile)\n"
    change(path,old,"        from .independent_limit_clock import prepare_recovered_limit_profile\n"
        "        profile = prepare_recovered_limit_profile(profile, bars, params, atrs)\n"+old)
    path=engine/'level_selection.py'
    old="        from .mirror_group_admission import params_for_profile\n"
    change(path,old,"        if profile.get('independent_limit_foundation') or any(e.get('independent_limit_reaction_clock') for e in profile.get('events', [])):\n"
        "            from .independent_limit_clock import prepare_recovered_limit_profile\n"
        "            profile = prepare_recovered_limit_profile(profile, bars, params, atrs)\n"
        "            level.structure = profile\n"+old)
    old="        direction=1 if event['kind']=='L' else -1\n"
    change(path,old,"        from .independent_limit_clock import reaction_clock, time_of\n"
        "        clock = reaction_clock(bars, price, event, context, attribution=attribution)\n"+old)
    old="                    and i >= event.get('known_index',event['index'])\n                    and (context is None or i >= context['known_index'])):\n"
    change(path,old,"                    and ((clock is not None and i >= clock['market_ready_index']\n"
        "                          and clock['available_index'] < len(bars))\n"
        "                         or (clock is None and i >= event.get('known_index',event['index'])\n"
        "                             and (context is None or i >= context['known_index'])))):\n")
    old="                    if context is not None:\n                        best['stopping_context'] = context\n"
    change(path,old,"                    if clock is not None:\n"
        "                        best['reaction_end_index'] = i\n"
        "                        best['reaction_end_time'] = time_of(bars[i])\n"
        "                        best['known_index'] = max(i, clock['available_index'])\n"
        "                        best['known_time'] = time_of(bars[best['known_index']])\n"
        "                        best['known_at_ms'] = bars[best['known_index']].open_time + 86400000\n"
        "                        best['independent_limit_delayed_admission'] = True\n"+old)
    change(path,"max(episodes[-1]['end_index'],item['known_index'])",
                "max(episodes[-1]['end_index'],item.get('reaction_end_index',item['known_index']))")
    change(path,"episodes.append({'index':item['index'],'end_index':item['known_index'],'best':item})",
                "episodes.append({'index':item['index'],'end_index':item.get('reaction_end_index',item['known_index']),'best':item})")
    old="        if profile.get('independent_limit_foundation'):\n            details['independent_limit_foundation'] = profile['independent_limit_foundation']\n"
    if old in path.read_text(encoding='utf-8'):
        change(path,old,old+"            details['independent_limit_clock_audit'] = profile.get('independent_limit_clock_audit')\n")
    print(candidate)


if __name__=='__main__':main()
