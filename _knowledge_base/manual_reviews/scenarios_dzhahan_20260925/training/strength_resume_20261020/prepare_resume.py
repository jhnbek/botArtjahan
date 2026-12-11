"""Continue level-strength work after the author revoked BTC percentage spacing."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=OUT.parents[4]
PRIOR=T/'revoke_btc_spacing_20261020'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name,data):
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    for path in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        target=OUT/'source_checkpoint'/path.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            shutil.copyfile(path,target)
    runtime=read(T/'btc_min_spacing_20261019/runtime_before.json')
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    write('runtime_before.json',runtime)
    questions=read(PRIOR/'questions.json')
    for row in questions['pending']:
        row['reminded_20261020_after_user_asked_for_questions']=True
        if row['id']=='BTC_86099_April13_origin_quality':
            row['current_question']='Остался вопрос по BTC: уровень 86 099, максимум 13 апреля 2025. На графике есть позднее зеркальное касание 2 декабря. Вы бы оставили эту линию рабочей или считаете её слабой? Какой бар или признак определяет ваш выбор?'
        if row['id']=='BTC_100688_May12_long_LP_tail_working_quality':
            row['current_question']='Уточню принадлежность уже данного ответа: слова «уровень действительно есть, только проблема, что они близко» относились к минимуму 12 мая 2025 — 100 688 или к максимуму 15 мая — 104 203,9? Для 100 688 пока не зафиксирована ваша оценка.'
            row['new_interpretation_inferred']=False
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),new_bar_questions_added=0,
        answered_Apr6_Apr5_Dec1_not_reasked=True,minimum_BTC_percentage_rule_still_revoked=True)
    write('questions.json',questions)
    write('source_context.json',dict(active_candidate='author_90025_review_20261019/candidate',
        preferences='revoke_btc_spacing_20261020/source_preferences_v19.json',
        spacing_3_5_revoked=True,objective='Correct attribution of remaining April20 strength without a blanket foreign-chop or mirror ban.',
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in [
            PRIOR/'revocation.json',PRIOR/'source_preferences_v19.json',PRIOR/'questions.json',
            T/'collateral_level_review_20261019/mechanism_review.json',
            T/'collateral_level_review_20261019/independent_review.json']}))
    print({'checkpoint_saved':True,'existing_pending_questions':len(questions['pending']),'runtime_unchanged':True})


if __name__=='__main__':
    main()
