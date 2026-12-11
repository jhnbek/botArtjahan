"""Bind the read-only source review and the isolated March evidence."""
from trace import *
from hashlib import sha256

def binding(path):
    path=ROOT/path if not isinstance(path,Path) else path
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=sha256(path.read_bytes()).hexdigest())

def excerpt(path,first,last,meaning):
    p=ROOT/path;lines=p.read_text(encoding='utf-8').splitlines()
    return dict(**binding(p),lines=[first,last],exact_context='\n'.join(lines[first-1:last]),supported_meaning=meaning)

def main():
    channel_path=ROOT/'_knowledge_base/manual_reviews/channel_review_20260922/review.json'
    channels=json.loads(channel_path.read_text(encoding='utf-8'))
    spacing_path=ROOT/'_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json'
    spacing=json.loads(spacing_path.read_text(encoding='utf-8'))
    feedback=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    june=json.loads(feedback.read_text(encoding='utf-8').splitlines()[49])
    primary=[
      excerpt('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,679,
        'Значимое движение остановилось и развернулось. БСУ — исходный бар, выше которого следующий не смог закрыться; последующий ЛП-хвост не заменяет БСУ. Числа2,5ATR/0,55/20 и правило первого визита канала в этом тексте не заданы.'),
      excerpt('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,370,
        'Малый внутренний разворот внутри основных границ не равен сильной опоре. Сильный уровень меняет соотношение сил. Это не правило, что любая граница канала автоматически является изломом.'),
    ]
    review=dict(schema='March_channel_origin_source_review_v1',recorded_UTC=datetime.now(timezone.utc).isoformat(),
        scope='Bounded research role for an independently admitted own origin; runtime/trading unchanged.',
        author_sources=[dict(**binding(channel_path),json_pointer='/cases/3',record=channels['cases'][3],
            authority='saved structured author review, not a reconstructed verbatim message'),
          dict(**binding(spacing_path),json_pointer='/levels/5',record=spacing['levels'][5],
            authority='saved structured author review, not an independent new confirmation')],
        primary_KB=primary,
        interpretation=dict(explicit_author_rule='March16 High74 900 is own inflection and channel boundary; Apr29 and September observations are distinct later confirmations.',
            engineering_hypothesis='An independently eligible exact channel-boundary origin can receive an own-turn role if its Close is a new directional extreme since the first visit of that channel, its next Close fails to continue, and the last opposite channel wave supplies the existing incoming/reversal/efficiency tests.',
            not_author_numeric_instruction=True,
            preserved_numeric_gates=dict(incoming_ATR=2.5,ordinary_reversal_ATR=2.5,efficiency=0.55,reversal_window_bars=20),
            untouched_routes=['60-day broad-context rule','latest-confirmed-opposite-parent current-leg rule','native anchor creation','PN historical lineage','raw candidate construction','pre-role eligibility','pre-role channel comparison'],
            no_manual_price_date_or_symbol_branch=True,
            uncertainty='This is one structural interpretation with existing channel heuristics. Two matching types do not establish universal quality or blind performance. Other assets and temporal channel competition remain unvalidated.'),
        closed_prefix_evidence=dict(path=str((OUT/'causal_probe.json').relative_to(ROOT)),
            before='After12Apr2026:74 900 lacks the independent second ordinary contact and structural qualification.',
            after='After13Apr2026, asof14Apr00UTC: exact March16 origin qualifies at the upper boundary64 888–74 900. Earlier own departure22Mar is2.7803ATR after subtracting993.1 of LP-positive movement.',
            own_origin='2026-03-16 H74900',not_replaced_by='2026-03-17 H76053.9',
            role_not_backdated_to_origin=True,
            full_asof_conservative_availability='September full result uses latest closed September22 and stores constituent proof times separately; does not claim July/channel proof already existed in March.'),
        negative_controls=[dict(**binding(channel_path),json_pointer='/cases/'+str(i),record=channels['cases'][i]) for i in [0,4,6,7]]+
            [dict(**binding(feedback),line=50,record=june,scope='June16 exact origin in prior inflection review; not a universal price blacklist')],
        focused_checks=json.loads((OUT/'focused_checks.json').read_text(encoding='utf-8')),
        full_reproduction=json.loads((OUT.parent/'march_result/summary.json').read_text(encoding='utf-8')),
        diagnostic_cutoff_correction=json.loads((OUT/'closed_cutoff_correction.json').read_text(encoding='utf-8')),
        no_repeated_author_question_needed=True,
        files_changed_outside_research_area=[],
        artifact_bindings=[binding(OUT/name) for name in ['trace.py','prefix_trace.json','witness_probe.py','witness_probe.json','causal_probe.py','causal_probe.json','focused_checks.py','focused_checks.json','channel_origin_role.py','variant_build.json']])
    (OUT/'source_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(path=str(OUT/'source_review.json'),full_reproduction_pass=review['full_reproduction']['all_checks_passed']),ensure_ascii=False))

if __name__=='__main__':main()
