"""Bind the separately refitted model for evaluation before activation."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    verification = json.loads((OUT / 'fitting_verification.json').read_text(encoding='utf8'))
    assert verification['all_checks_passed']
    assert verification['fitted_states'] == 427 and verification['fitted_cases'] == 328
    assert verification['excluded_ids'] == [260]
    model = OUT / 'model.json'
    assert sha(model) == verification['artifacts_sha256']['model.json']
    manifest = json.loads((OUT / 'source_checkpoint/ACTIVE_SCENARIO_MODEL.json').read_text(encoding='utf8'))
    manifest.update(model_path=model.relative_to(ROOT).as_posix(), model_sha256=sha(model),
        paranormal_rule='High-Low >= 1.8 prior closed author ATR',
        paranormal_rule_source=(OUT / 'author_instruction.json').relative_to(ROOT).as_posix(),
        paranormal_rule_source_sha256=sha(OUT / 'author_instruction.json'))
    with (OUT / 'candidate_active_model.json').open('x', encoding='utf8') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(dict(candidate_manifest_created=True, model_sha256=sha(model))))


if __name__ == '__main__':
    main()
