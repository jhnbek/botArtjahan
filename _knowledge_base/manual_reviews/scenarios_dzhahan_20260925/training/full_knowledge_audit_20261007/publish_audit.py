"""Preserve prior state, publish source-audit findings and continuation tasks."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'.git').is_dir())
T = OUT.parent


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,value):
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    old=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    tasks=read(OUT/'source_checkpoint/NEXT_MODEL_TASKS.json')
    for name,digest in old['artifacts_sha256'].items():
        source=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(source)==digest,name
    for name,digest in old['latest_continuation_code_sha256'].items():
        assert sha(ROOT/name)==digest,name
    assert read(OUT/'inventory_verification.json')['knowledge']['errors']==[]
    assert read(OUT/'audit_verification.json')['valid']
    assert read(OUT/'active_knowledge_validation.json')['valid']
    definitions=[('levels','levels/rule_registry.json',None),('entries','entries/report.json','rules'),
                 ('direction','direction/rule_register.json','rules')]
    rules=[]
    for domain,relative,key in definitions:
        data=read(OUT/relative)
        for row in data[key] if key else data:
            rules.append(dict(domain=domain,source_report=relative,source_report_sha256=sha(OUT/relative),**row))
    assert len(rules)==93
    write(OUT/'rule_register.json',dict(rule_count=len(rules),rules=rules,
          additional_historical_context='entries/independent_coverage_review.json'))
    findings=[]
    for domain,relative in [('levels','levels/findings.json'),('entries','entries/report.json'),('direction','direction/rule_register.json')]:
        findings.extend(dict(domain=domain,source_report=relative,**row) for row in read(OUT/relative)['findings'])
    write(OUT/'findings.json',dict(findings=findings,
          warning='Findings include resolved supersessions, assumptions and open gaps; their count is not a count of runtime bugs.',
          additional_historical_context='entries/independent_coverage_review.json',
          independent_semantic_review='direction/independent_review.json'))
    inventory=read(OUT/'inventory_verification.json')
    comparison=read(OUT/'levels/current_recalculation/comparison_current_vs_checkpoint.json')
    assert all(comparison['input_parity'].values())
    now=datetime.now(timezone.utc).isoformat()
    summary=dict(status='all_available_history_source_audit_complete_findings_open',updated_utc=now,
          report=OUT.name+'/README.md',inventory=inventory,rule_families=len(rules),
          source_precedence='latest_explicit_user_instruction_then_primary_context; imported_summaries_are_navigation',
          standing_instructions='AGENTS.md',standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
          prior_artifacts_preserved=len(old['artifacts_sha256']),prior_code_preserved=len(old['latest_continuation_code_sha256']),
          current_level_recalculation=dict(previous_total=20,current_total=16,
              previous_mirror_limit_matches=13,current_mirror_limit_matches=9,reference_prices=19,
              all_type_matches=11,author_channels=10,matched_channels=0,raw_channels=21),
          runtime_modified=False,models_retrained=False,all_scenarios_visually_relabelled=False,
          historical_portfolio_recomputed=False,overall_goal_complete=False,
          accepted_model_sha256=sha(T/'unified_setup_candidate/model.json'),
          primary_validation='audit_verification.json',remaining_work='findings.json')
    assert summary['accepted_model_sha256']=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    write(OUT/'summary.json',summary)
    new_task=dict(priority=0,id='resolve_full_history_knowledge_audit_findings',status='open_evidence_recorded',
          task='Resolve historical level discrepancies and general strategy gaps against primary KB and latest author instructions.',
          source_report=OUT.name+'/README.md',requirements=[
            'Investigate four lost level areas and16vs20 output on identical saved inputs; do not blindly restore old weights.',
            'Resolve107433/112000/85211 anchor selection and0of10author-channel matches using preserved source geometry.',
            'Complete source-backed prerequisite registry and general entry-policy selection; reviewed examples alone do not prove universal detection.',
            'Keep ATR formula,1vs2approach interpretation, luft and strength weights visibly distinguished from confirmed author thresholds.',
            'Handle technical-stop/deep-LP context without inventing a universal wick threshold from307.',
            'Preserve93-rule provenance registry and always consult primary KB before strategy changes.',
            'Version new compression/model features; do not alter frozen vectors or promote rejected refit.',
            'KeepSeptemberportfolio version-pinned; calculate current-algorithm profitability only with declared general policies.',
            'Keep original30hscenario clock and all latest explicit author overrides.',
          ],acceptance=[
            'Fresh all-case regression and saved level-slice comparison for each affected general rule.',
            'Explicit primary source, author override and parameter provenance for each behavior change.',
            'No future candles, hindsight-only entry selectors or case IDs as substitutes for general market recognition.',
          ])
    tasks['tasks']=[row for row in tasks['tasks'] if row.get('id')!=new_task['id']]
    tasks['tasks'].insert(0,new_task)
    tasks['latest_full_knowledge_audit']=summary
    tasks['updated_utc']=now
    tasks['overall_goal_complete']=False
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    handoff='''# Продолжение после полного аудита истории — 7 октября 2026

Новое постоянное указание автора: перед дальнейшими изменениями сверять базу
знаний. Оно сохранено в корневом AGENTS.md. Проверка должна учитывать все
коммиты, уровни и разборы, а не последние 10–20 примеров.

Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/full_knowledge_audit_20261007/README.md`.
Проверены 11 доступных коммитов, 31 этап уровней, 49 папок обучения/данных,
93 семейства правил и контрактов, 409 номеров, 817 оригинальных изображений
и происхождение 404 подготовленных сценариев. Каталог источников не равен новой визуальной разметке
всех графиков или повторному проигрыванию всех сделок.

Новый пересчёт уровней на исходном срезе подтвердил проблему: итог 16 вместо 20;
совпадения зеркальных/лимитных 9/19 вместо 13/19, по всем типам 11/19;
авторские каналы 0/10 среди 21 автоматического. Вопросы 107433/112000/85211,
четыре потерянных области 62235.4/67287.8/79388.5/90025 и ручные исключения
67679/84288 описаны с причинами. Не возвращать старые настройки механически:
нужно проверить основания фильтров по базе и авторским поправкам.

Общие условия направления/выбора входа ещё неполны. Приоритет дальнейшей
работы записан в NEXT_MODEL_TASKS: resolve_full_history_knowledge_audit_findings.
Сохранённые исправления №260/307 и исследовательский исполнитель остаются текущими;
аудит не менял торговый код и модели. Прежний checkpoint (717 артефактов,
234 файла кода) сохранён в
full_knowledge_audit_20261007/source_checkpoint. Общая цель НЕ завершена.

Сентябрьские 26,32% относятся к версии до поправок №260/307; это не новая
доходность нынешнего алгоритма. Модель 519fe364… сохранена,
отклонённая 77d3f742… не принята.

Ниже сохранена прежняя точка продолжения без переписывания истории.

---

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(handoff+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8'),encoding='utf-8')
    old['latest_full_knowledge_audit']=summary
    old['previous_state_archive_before_full_knowledge_audit']=OUT.name+'/source_checkpoint/TRAINING_STATE.json'
    old['updated_utc']=now
    old['overall_goal_complete']=False
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            old['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
            if path.suffix=='.py':
                old['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()]=sha(path)
    old['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    write(T/'TRAINING_STATE.json',old)
    assert all(sha(T/path)==digest for path,digest in old['artifacts_sha256'].items())
    assert all(sha(ROOT/path)==digest for path,digest in old['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(old['artifacts_sha256']),code_files_verified=len(old['latest_continuation_code_sha256']),
          audit_rules=len(rules),findings_records=len(findings),overall_goal_complete=False),ensure_ascii=True))


if __name__=='__main__':
    main()
