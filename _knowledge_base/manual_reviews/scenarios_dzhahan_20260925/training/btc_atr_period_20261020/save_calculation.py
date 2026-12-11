"""Save the requested calculation as context; preserve all outstanding work."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from calculate import OUT, ROOT, sha


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    report=read(OUT/'report.json')
    assert all(sha(ROOT/p)==h for p,h in report['source_hashes'].items())
    training=OUT.parent
    runtime=read(training/'btc_min_spacing_20261019/runtime_before.json')
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    states=[training/'TRAINING_STATE.json',training/'NEXT_MODEL_TASKS.json']
    handoff=ROOT/'TRAINING_HANDOFF.md'
    for path in [handoff]+states:
        target=OUT/'source_checkpoint'/path.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            shutil.copyfile(path,target)
    note=('Дополнительный расчёт BTC, 20 октября 2026: btc_atr_period_20261020/report.json. '
          'За11октября–2ноября2025 включительно (23дня) средний авторский D1ATR после закрытия дня '
          '4260,433913USD; средняяClose110566,817391;4%среднейClose4422,672696USD. '
          'Отношение средних=1,038080ATR, среднее ежедневных отношений=1,102851ATR; '
          'это разные агрегаты. Подневная таблица daily.csv и ATR_trace.json. '
          '4%запрошены только для расчёта: правило минимального расстояния BTC3,5% '
          'не изменено. Основная задача оценки силы уровней продолжается с btc_min_spacing_20261019.\n\n')
    assert note not in handoff.read_text(encoding='utf-8-sig')
    handoff.write_text(note+handoff.read_text(encoding='utf-8-sig'),encoding='utf-8')
    for path in states:
        state=read(path)
        state.update(updated_utc=datetime.now(timezone.utc).isoformat(),
            latest_requested_BTC_ATR_period_calculation=dict(
                report=OUT.name+'/report.json',daily=OUT.name+'/daily.csv',
                start='2025-10-11',end='2025-11-02',days=23,
                summary=report['summary'],spacing_rule_changed=False,
                current_working_candidate_changed=False,model_changed=False),
            current_handoff_sha256=sha(handoff))
        path.write_text(json.dumps(state,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts]
    paths += [handoff,*states,ROOT/'.gitignore']
    manifest={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    (OUT/'artifact_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print({'sources_verified':True,'days':23,'runtime_files_unchanged':len(runtime),'saved_artifacts':len(paths)})


if __name__=='__main__':
    main()
