"""Preserve the author's general rule separately from detector labels."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
quote = 'иногда может не быть опорного сильного бара, который сформировал уровень. Однако уровень может быть визиуально виден из-за лимитных касаний. зеркальных касаний, пн баров и т.д. Это всё может быть как вместе. так и раздельно'
passages = []
for relative, numbers in [
    ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md', [41, 57, 85, 157]),
    ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md', [39, 47, 53, 79, 87]),
]:
    p = ROOT / relative
    lines = p.read_text(encoding='utf-8').splitlines()
    passages.append(dict(path=relative, sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                         quotes=[dict(line=n, text=lines[n-1]) for n in numbers]))
record = dict(
    schema='author_independent_or_combined_level_foundations_v1',
    id='A20261023_NO_MANDATORY_SINGLE_STRONG_ORIGIN',
    recorded_utc=datetime.now(timezone.utc).isoformat(),
    source='direct_user_message', quote=quote,
    interpretation={
        'mandatory_single_strong_formative_bar': False,
        'examples_of_independent_foundations': ['limit_contacts', 'mirror_contacts', 'paranormal_bars'],
        'examples_are_not_an_exhaustive_whitelist': True,
        'foundations_may_coexist': True,
        'all_examples_required_together': False,
        'single_BSU_must_not_be_invented_for_group': True,
    },
    scope_limits=[
        'This general rule is not a new price-specific selection label.',
        'Existing author rejections of weak, noisy or crowded levels remain in force.',
        'A foundation and its later confirmation retain their separate observed times.',
        'The author supplies no new numerical threshold or score bonus here.',
    ],
    primary_passages=passages,
    implementation_checks_required=[
        'Mirror group existence does not require a separately strong origin bar.',
        'Current quality can use independently certified later contacts without assigning a unique author BSU.',
        'Audit alternative limit/PN routes for hidden universal single-origin requirements.',
    ],
    new_binary_labels_created=False,
)
(OUT / 'author_independent_foundations.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('Author clarification and nine primary passages saved.')
