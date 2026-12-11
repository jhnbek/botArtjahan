"""Bind the completed bounded origin experiment and its limits."""
from pathlib import Path
import json
from run_closed import common, HERE, PRIOR, T, read, save, sha, rel


def main():
    assert not (HERE/'report.json').exists()
    closed=read(HERE/'closed_result.json')
    pre=read(HERE/'precontact_result.json')
    checks=read(HERE/'proposal_checks.json')
    binding_errors=[]
    for name in ('closed_result.json','precontact_result.json','proposal_checks.json'):
        report=read(HERE/name)
        for key in ('sources','source_hashes','generated_sources'):
            for path,digest in report.get(key,{}).items():
                if sha(common.ROOT/path)!=digest:binding_errors.append(dict(report=name,path=path))
    primary_review=T/'author_90597_rejection_20261120/local_context_review/report.json'
    for path,digest in read(primary_review)['source_hashes'].items():
        if sha(common.ROOT/path)!=digest:binding_errors.append(dict(report=rel(primary_review),path=path))
    gp=read(HERE/'closed_464_guarded_frame.json')['params']
    neighbor_mask=[e for e in gp['automatic_origin_events']
        if any(c.get('index')==162 and c.get('kind')=='H' and c.get('price')==88560.1
               for c in e.get('suppressed_contacts',[]))]
    candidate=next(r for r in pre['comparisons'] if r['after_origin_comparison']['supported'])
    boundary=candidate['certificate']
    report=dict(schema='origin_contact_research_summary_v1',
        all_checks_passed=closed['all_checks_passed'] and pre['all_checks_passed']
            and checks['all_checks_passed'] and not binding_errors,
        check_counts=dict(closed_frame=len(closed['checks']),precontact_frame=len(pre['checks']),
                          clock_identity_symmetry=len(checks['checks'])),
        binding_errors=binding_errors,
        summary=[
            'После закрытия БСУ 28 января 2026 независимая сила 90 597 равна 7,2066036; дальнейшие бары 29–31 января в этом сравнении отсутствуют.',
            'Предшествующий сертификат реальной границы 88 565,5 известен к global429 (25 декабря 2025). На закрытом origin-срезе её независимая сила 11,2276444 выше; из восьми сертификатов только она проходит приоритет.',
            'Два PN-среза пересчитаны независимо: 463 бара до origin и 464 бара после закрытия origin. Доказательство основы границы и время сравнения не смешиваются.',
            'При сохранённом pre-origin proof=[26,128,154,159,429] следующий бар проходит границу. Уже существующая path-арифметика условно оставляет за 90 597 движение до 88 565,5: 0,756132 ATR вместо 4,426471 ATR на 31 января.',
            'Это проверяемое причинное распределение в ограниченной модели, а не доказательство исключительной рыночной причины или нового общего авторского правила.',
            'Точная 88 560,1 сама сильнее по независимому баллу (11,2253830), но не имеет native mirror certificate на этих срезах: её origin162 входит в чужой PN-LP2 161–162 от 85 007,7. Собственные подтверждения принятого автором уровня не отменяются.',
            '88 565,5 не объявлена новой авторской ценой 88 560,1 и не заменяет её. Это отдельная фактическая опора для исследовательского распределения реакции.',
            'Авторский отказ 90 597 из-за малочисленности касаний и локальности остаётся исходной оценкой. Не вводится универсальный минимум касаний, список запрещённых цен или новые веса.',
        ],
        decisive_boundary=dict(price=boundary['price'],origin_index=boundary['origin_index'],
            origin_kind=boundary['origin_kind'],known_index=boundary['known_index'],
            proof_indices=boundary['proof_indices'],preorigin_closed_count=463,
            priority_closed_count=464,
            priority_subject_score=candidate['after_origin_comparison']['subject']['score'],
            priority_boundary_score=candidate['after_origin_comparison']['boundary']['score']),
        exact_neighbor_guard_sources=neighbor_mask,
        proposed_helper=dict(path=rel(HERE/'proposal/origin_closed_priority.py'),
            eligible_function='eligible_origin_contact(event, context, subject_origin_index, count)',
            contract_function='origin_closed_boundary(subject, preorigin_certificate, after_origin_comparison, bars[:origin+1])',
            preserves_boundary_formation_clock_and_indices=True,
            separate_comparison_clock=True,no_price_or_date_constants=True),
        integration_contract=[
            'Вызывать origin-route только для обычного подтверждающего контакта на самой БСУ с известным на её закрытии rejection-tail context. LP/chop и delayed contacts не превращать в origin-touch.',
            'Boundary certificate строить на отдельном fresh prefix до открытия origin. Guarded comparison выполнять на отдельном fresh prefix после его закрытия.',
            'Не добавлять disputed origin к proof_indices границы и не переписывать её known_index временем сравнения. Время comparison хранить отдельно.',
            'Проверку зависимости оснований выполнять до прикрепления приоритета; обычные группы и собственная сила обеих линий остаются независимыми.',
            'Фильтр возвратного пересечения и текущие next-close/path/reclaim правила сохранять; первый шаг до границы не отнимать.',
            'Нужны actual native reaction/selection проверки и полный прогон с сохранением авторских ограничений. Снятие 90 597 как рабочей линии ещё не вычислено.',
        ],
        source_knowledge=dict(review=rel(primary_review),
            primary_lesson='Урок 14, source_unit-0002 01:44:09–01:46:22 и source_unit-0003 01:46:23–01:46:52',
            message='Внутренние линии могут иметь касания, оставаясь слабыми локальными между более сильными границами; из этого не следует запрет любой промежуточной цены.'),
        limitations=['Полный 701 D1 / 687 кандидатов не пересчитан этим подэтапом.',
            'Готовый helper не подключён к активному алгоритму; active/runtime/frozen не редактировались.',
            'Зеркальный тест проверяет симметрию контракта и path-арифметики; второй полный PN на синтетическом зеркале не выдаётся за рыночное доказательство.',
            'Прибыльность ТВХ, общая локальность и рабочее исключение новой origin-route отдельно не доказаны.'],
        automatic_promotion=False,active_algorithm_changed=False,training_or_returns_recomputed=False,
        source_hashes={rel(p):sha(p) for p in [Path(__file__),primary_review,
            *sorted(p for p in HERE.rglob('*') if p.is_file() and p.name!='report.json')]})
    save(HERE/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],counts=report['check_counts'],
        bindings=len(report['source_hashes']),report_sha256=sha(HERE/'report.json'),
        helper_sha256=sha(HERE/'proposal/origin_closed_priority.py')),ensure_ascii=False))


if __name__=='__main__':main()
