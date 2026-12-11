# Все этапы работы с уровнями

| Этап | Статус сейчас | Содержание проверки |
|---|---|---|
| anchor_size_review_20260925 | active_refined_later | Сама БСУ требует собственной структуры; LP предыдущей опоры запрещён;9 разобранных цен. |
| bar_rules_20260925 | pn_2_5_superseded_rest_active | ПН по телу; запрет GAP/проторговка/LP как опоры; порог2.5 заменён1.6. |
| bsu_deletions_reset_20260923 | missing_archive_contents | Каталог пуст; README strong_levels_algorithm ссылается на отсутствующий reset.json. |
| bsu_distance_20260924 | active | 0.08ATR/0.15%; расширенный контакт0.06ATR/0.20% с хвостом и реакцией; 20 scoped исключений. |
| channel_review_20260922 | historical_author_labels | 10 пунктов: каналы, полезность/тип/сила отдельно, ранние и поздние БСУ. |
| clean_limit_group_20260924 | active | 3контакта одной стороны с последовательной парой; компактность0.02ATR/0.1%; ранний хвост. |
| clean_reaction_selection_20260925 | active_refined_later | Остановка/удержание перед реакцией; исторический распил; LP не даёт прибыли реакции. |
| confirmed_methodology_20260925 | latest_level_methodology_checkpoint | Подтверждение всех перечисленных активных методов; сохранённые незакрытые расхождения. |
| dense_prices_20260924 | rolled_back | Эксперимент распила всем диапазоном и плотности90баров отменён restored_early_mirror. |
| early_mirror_20260924 | active_refined_later | Ранняя зеркальная пара; распил телами; зеркальный люфт0.02ATR и2.5%диапазона. |
| inflection_20260921T105717032508Z | historical_author_labels | 25 отклонений изломов; прежние БСУ и канал; последующие правила v2/v3. |
| inflection_algorithm_v2 | superseded_by_v3 | Закрытия, экстремум20, эффективность0.55, приход/отход2.5ATR; остающийся внутренний100350. |
| inflection_context_v3_20260922 | active_refined_later | Контекст60баров/0.06ATR; независимая смена БСУ40баров/1ATR; временная причинность. |
| levels_rebuild_20260924 | historical_recalculation | Пересчёт той же истории без смены цен; метрика ближайших цен не точность всего алгоритма. |
| near_manual_candidates_20260925 | diagnostic_ui_active | Кандидаты±1% намеренно обходят финальный strength/spacing; это не рабочая выдача. |
| paranormal_body_1_6_20260925 | active_author_override | Единое тело>=1.6ATR предыдущих14TR; зеркально, без альтернативыHigh-Low. |
| price_consensus_20260923 | active_refined_later | Точный реальный хвост и большинство точных контактов; 18месяцев; круглая цена без округления. |
| progressive_body_strength_20260925 | active | Плавный вес2.5*r/(r+1.5); два разных бара; тело и приход независимы. |
| restored_early_mirror_20260924 | historical_author_rollback | Явный откат двух экспериментов; запрещено трактовать их active_methodology как текущую конфигурацию. |
| round_origin_20260924 | active_pn_definition_superseded | КруглыйПН→лимит→зеркало с реакцией→подтверждение; старый диапазонПН заменён телом1.6ATR. |
| spacing_and_rejections_20260924 | historical_author_labels | 58новых удалений; сильный74900 предпочтён73800; позднее добавлено общее1.5%. |
| strong_levels_algorithm_20260923 | active_refined_later | Раздельные касания/ЛП/недоход; ЛП не опора и не сила; канал по волнам, не одному бару. |
| strong_levels_review_20260923 | historical_author_labels | 18 уровней/72 датированных контакта/10 каналов; последующие уточнения цен/ЛП важнее. |
| tail_boundary_20260922 | historical_author_labels | Снимки OHLC, автоматических линий, сравнений и исходных отзывов; отдельного README нет. |
| type_confluence_20260925 | active | Одна цена/несколько подтверждённых типов; +0.5 за тип; aliases не дублируются. |
| typed_review_20260922T045800Z | historical_author_labels | 13 ручных цен и54 отклонения; точный состав оставленных линий окна не сохранён. |
| user_corrections_20260924 | historical_author_labels | L10 плотные хвосты; L11=90025; L12 ранний94000; L16=120321. |
| weighted_density_20260924 | rolled_back | Эксперимент возрастных весов1/0.8/0.7 и глобальной плотности отменён restored_early_mirror. |
| working_31_feedback_20260925 | historical_author_labels | Все20 удалений; реальный общий отбор не объявлен полным воспроизведением. |
| working_31_review_20260925 | historical_ui_snapshot | Кнопка31 показывает архив; обычные типы пересчитывают переданную историю. |
| working_selection_20260924 | active_refined_later | Отбор реакции/распила/силы/1.5%; ручные удаления до конкуренции; нет целевого числа линий. |
