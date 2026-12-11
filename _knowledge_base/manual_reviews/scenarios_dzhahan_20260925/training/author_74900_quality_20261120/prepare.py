"""Preserve the previous stage and the author's exact new explanation."""
from common import *


def main():
    assert not (OUT / 'author_instruction.json').exists(), 'Already prepared'
    runtime = read(PREV / 'runtime_after.json')
    protected = {**read(PREV / 'protected_inputs.json'), **read(PREV / 'manifest.json')}
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT / 'runtime_before.json', runtime)
    save(OUT / 'protected_inputs.json', protected)
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
                   T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        dest = OUT / 'source_checkpoint' / source.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(source.read_bytes())
    quote = (
        'продолжи работу, модель \n'
        'то что увидел робот, это тоже хороший уровень. Однако давай  посмотрим у кого больше касаний. '
        'У уровня 74 900:  16 марта, 13 апреля, 21 и 29 апреля. Из них 16 марта и 29 апреля развернули движение\n'
        'теперь посмотрим на уровень робота: 17 марта, 14 апреля , 22 апреля, 18, 19 и 24 мая. '
        'На один из баров не развернул движение,\n\n'
        'Потом через несколько месяцев цена вновь приходит к уровню и мой уровень имеет касания:  '
        '15-16 сентября и оттуда происходит двжиене вверх (т.е. не дают упасть ниже этого уровня). \n\n'
        'У уровня робота: разве что только 2 сентября не добив до уровня.\n\n'
        'Поэтому выбор в пользу моего уровня.'
    )
    save(OUT / 'author_instruction.json', dict(
        id='A20261120_74900_OVER_76053_CONTACT_QUALITY',
        source_kind='direct_user_reply', verbatim=quote,
        round_followup_verbatim='и не забывай, 74 900 =- это круглая цифра (усиливает уровень)',
        question_id='BTC_High_Mar17_2026_76053_vs_74900',
        question_source=dict(path=rel(PREV / 'questions.json'), sha256=sha(PREV / 'questions.json')),
        symbol='BTCUSDT', interval='1d', year=2026,
        preferred_price=74900., other_good_level_price=76053.9,
        comparison='74900 stronger than 76053.9 in this reviewed history',
        author_existence={ '74900': True, '76053.9': True },
        preference_reasons=['Named reversal-forming contacts', 'Later support holding', 'Round price 74900'],
        named_preferred_dates=['2026-03-16', '2026-04-13', '2026-04-21', '2026-04-29', '2026-09-15', '2026-09-16'],
        named_other_dates=['2026-03-17', '2026-04-14', '2026-04-22', '2026-05-18', '2026-05-19', '2026-05-24', '2026-09-02'],
        reversal_roles=['2026-03-16', '2026-04-29'],
        later_holding_dates=['2026-09-15', '2026-09-16'],
        note='Author evaluates the role and quality of contacts; raw count alone does not imply superiority. '
             'The typo "На один" is interpreted in its negative context without changing the quote. '
             'Later September evidence is unavailable in April. No universal lower-level or LP-tail veto.',
        no_new_numeric_threshold=True, raw_deletion_authorized=False,
        universal_price_blacklist_authorized=False, contact_roles_overridden=False,
        round_positive_label=True, round_definition_generalized=False))
    gitignore = ROOT / '.gitignore'
    line = f'!/{rel(OUT)}/**/*.py'
    text = gitignore.read_text(encoding='utf-8')
    if line not in text.splitlines():
        gitignore.write_text(text.rstrip()+'\n'+line+'\n', encoding='utf-8')
    print('Author source saved; 194 runtime files and previous stages protected.')


if __name__ == '__main__':
    main()
