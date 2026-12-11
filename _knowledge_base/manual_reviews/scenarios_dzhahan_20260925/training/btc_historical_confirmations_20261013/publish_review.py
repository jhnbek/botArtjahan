"""Publish reviewed evidence and resume state; preserve old checkpoints/models."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf-8')

def main():
    evidence=read(OUT/'evidence.json');source_review=read(OUT/'source_review.json')
    assert source_review and all(evidence['verified'].values())
    for path,digest in evidence['source_sha256'].items():assert sha(ROOT/path)==digest,path
    protected=read(T/'btc_origin_fix_20261009/build_manifest.json')['protected_sha256']
    changed=[path for path,digest in protected.items() if sha(ROOT/path)!=digest]
    assert not changed,('protected_changed_since_experiments',changed)
    checkpoint=OUT/'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for p in [ROOT/'TRAINING_HANDOFF.md',ROOT/'AGENTS.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        dest=checkpoint/(p.name if p.name!='.gitignore' else 'gitignore.before.txt')
        if dest.exists():raise FileExistsError(dest)
        shutil.copyfile(p,dest)
    actions=[
        dict(id='BTC_historical_support_and_origin_selection',status='author_reason_resolved_implementation_remaining',
            task='Preserve August29 origin with May20/July7 support; compare the rejected September17 price against the author117896.72 area supported by July10/August9. Use ordinary bar strength separately from PN.'),
        dict(id='BTC_full_historical_rejection_lineage',status='remaining',
            task='Expand beyond the latest20 removals to all saved journal/review decisions, separating line/type/marker scope and supersessions. Include J19394511.7.'),
        dict(id='BTC_58042_confirmed_near_contact',status='diagnosed_not_fixed',
            task='Reconcile accepted June30 underreach with old tail/ATR and ordinary reaction gates; preserve rejected June26 and July1 LP roles.'),
        dict(id='BTC_94000_competing_origin',status='source_diagnosed_not_fixed',
            task='Compare94000 with94511.7 including its own J193 rejection; distinguish historical repetition from one held dense group. Experiment C not implemented.'),
        dict(id='BTC_original_remaining_levels',status='remaining',
            task='Continue110485.7/111968/112577.7,85211.1 and the remaining full BTC worklist.')]
    result=dict(status='author_historical_support_clarification_verified',
        updated_utc=datetime.now(timezone.utc).isoformat(),report='btc_historical_confirmations_20261013/README.md',
        author_instruction='btc_historical_confirmations_20261013/author_instruction.json',
        evidence='btc_historical_confirmations_20261013/evidence.json',
        source_review='btc_historical_confirmations_20261013/source_review.json',
        resolved_question='BTC_independent_origin_29Aug_vs_local_17Sep',pending_author_questions=[],
        active_runtime_changed=False,model_retrained=False,experiments_A_B_promoted=False,
        complete_history_rereview_claimed=False,accuracy_improvement_claimed=False,remaining=actions)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=T/name;doc=read(p)
        before_scenarios=doc.get('deferred_scenario_next_actions')
        doc['updated_utc']=result['updated_utc']
        doc['current_work_focus']='author_BTC_levels_review'
        doc['latest_BTC_historical_confirmations']=result
        doc['current_next_actions']=actions
        doc['current_next_action']=actions[0]['task']
        doc['overall_goal_complete']=False
        doc['previous_state_archive_before_BTC_historical_confirmations']='btc_historical_confirmations_20261013/source_checkpoint/'+name
        assert doc.get('deferred_scenario_next_actions')==before_scenarios
        write(p,doc)
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(handoff.read_text('utf-8')+'''\n\n## BTC: исторические подтверждения — 13 октября 2026\n\nАвтор закрыл вопрос об отличии29августа/17сентября. Для107433 важны также\nостановки20мая и7июля2025. Альтернативу локальной цене17сентября подтверждают\nкрупный бар10июля и9августа: их highs117896.7/117900 совпадают с ранее\nсохранённым ручным117896.72049 (J244). Новая точная цена или новый БСУ верхнего\nуровня отдельно не назначались. Исторические подтверждения не равны единой\nплотной группе; сила обычного крупного бара отделена от бинарной ПН.\n\nТочная инструкция, база, OHLC и актуальная очередь:\n`_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/btc_historical_confirmations_20261013/README.md`.\nВопрос изbtc_origin_fix_20261009/pending_author_question.json уже отвечен.\nЭкспериментыA/B сохранены, не подключены: обход60барногофильтра далрегрессии,\nотмена раннего слияния не сохранила нужный БСУ. C не реализован. Следующий\nшаг — исторические остановки и сравнение конкурирующих опор, затем полная\nхронология удалений, включаяJ19394511.7. Сценарные задачи и текущая модель\nсохранены; автоматическое исправление выбора уровней ещё не завершено.\n''','utf-8')
    agents=ROOT/'AGENTS.md'
    agents.write_text(agents.read_text('utf-8')+'''\n\nУточнение автора13октября2026: выбор BTC107433/БСУ29августа поддерживают\nостановки20мая и7июля2025. Для отклонённой локальной цены17сентября сравнивать\nальтернативу, подтверждённую10июля/9августа, с сохранённым117896.72049.\nИсточник: training/btc_historical_confirmations_20261013/author_instruction.json.\nНе сводить выбор к одному локальному излому. Исторические остановки могут\nусиливать разные типы уровней, но не становятся одной непрерывной плотной\nгруппой автоматически. Крупный обычный бар значим отдельно от ПН; новый\nчисловой порог величины/веса автор не задавал. Сохранить БСУ29августа;\nпредыдущие подтверждения сами по себе не разрешают переносить его на7июля.\n''','utf-8')
    ignore=ROOT/'.gitignore'
    prefix='!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/btc_historical_confirmations_20261013/'
    ignore.write_text(ignore.read_text('utf-8')+'\n# Historical author support review.\n'+prefix+'**/*.py\n'+prefix+'**/*.log\n'+prefix+'source_checkpoint/gitignore.before.txt\n','utf-8')
    artifacts={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*')
               if p.is_file() and '__pycache__' not in p.parts}
    write(OUT/'publication_verification.json',dict(all_checks_passed=True,
        protected_runtime_test_model_journal_files_unchanged=len(protected),
        six_bar_evidence_verified=True,prior_ATR_causality_verified=True,
        resolved_question_not_repeated=True,scenarios_preserved=True,
        automatic_detector_changed=False,model_retrained=False,
        artifacts_sha256=artifacts,published_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
           (ROOT/'TRAINING_HANDOFF.md',ROOT/'AGENTS.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json')}))
    print('Review published; protected files unchanged:',len(protected))

if __name__=='__main__':main()
