"""Preserve the scenario checkpoint before returning to BTC level review."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())


def main():
    checkpoint = HERE / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    manifest = {}
    sources = [T / n for n in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json')]
    sources += [ROOT / n for n in ('TRAINING_HANDOFF.md', 'AGENTS.md', '.gitignore', '_knowledge_base/user_level_feedback.jsonl')]
    for source in sources:
        target = checkpoint / ('gitignore.before.txt' if source.name == '.gitignore' else source.name)
        data = source.read_bytes()
        if target.exists():
            assert target.read_bytes() == data, source
        else:
            target.write_bytes(data)
        manifest[source.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    (HERE / 'source_checkpoint_manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(checkpoint_files=len(sources), existing_work_preserved=True)))


if __name__ == '__main__':
    main()
