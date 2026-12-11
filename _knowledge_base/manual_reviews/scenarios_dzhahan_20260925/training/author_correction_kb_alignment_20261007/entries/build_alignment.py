"""Align the author's actual corrections with KB context; do not change trading rules.

All source records and anchor revisions are accounted for, but an agent's image
alignment, original caption or global rule application is NOT counted as a new
individual author correction. Writes only this new stage.
"""
from pathlib import Path
import hashlib
import json
import re

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parents[1]
OLD=T/'full_knowledge_audit_20261007/entries'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def save(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

KB={
 'full_H1':('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',[19,21]),
 'closed_ATR':('9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md',[563,565,569,571,589,591]),
 'whole_approach':('20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',[403,411,417]),
 'context_before_local_LP':('96180da1ae560589d922c160c6bd048495cbec1fd19913ec44e499d688896d90/source_unit-0001.md',[509,517,545,585,679,693,701]),
 'near_entry_and_stop':('7b24f72eae6527f9d3a2aba7821e77b859a5bf45e6501b837697965eb896b33b/source_unit-0001.md',[263,295,469]),
 'technical_stop':('e80eb2a2e5fa7fa447b17846411a740b126b42051953c426a77f8ad9452ebb4f/source_unit-0002.md',[399,405,413,419,433]),
 'limit_order_luft':('91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/transcript_segment-0002.md',[383,397,479,485,493]),
}
ROWS=[]
def add(key,cases,words,source,kb,meaning,not_meant,code,current,clarification,status='meaning_preserved',authority='explicit_author_correction'):
    ROWS.append(dict(id=key,scenario_ids=cases,author_explanation=words,author_sources=source,
        authority_type=authority,kb_context_ids=kb,applicable_meaning=meaning,
        prohibited_generalization=not_meant,current_code=code,current_application=current,
        precise_clarification=clarification,assessment=status))

add('A01',[27,31,41,51,53,56,66,68,69,72,73,76,251],
 'ТВХ сразу после закрытия дневки;251 — использовать D1 несмотря на несовпавшую H1-картинку.',
 ['author_tvx_corrections_20260928.json','user_scope.json'],['context_before_local_LP'],
 'Для перечисленных примеров первая допустимая граница — фактическое закрытие сигнального D1.',
 'Не превращать их в правило немедленного входа после любой дневки. UTC проверяется по бирже, а не подписи.',
 ['scenario_author_entry.py','scenario_entry_policy.py'],'Сохранены индивидуальные overrides; resolver назначает closed_hourly_bar на D1close.',
 'База объясняет старшинство дневного контекста. Разрешение именно этих немедленных входов даёт пользователь.')
add('A02',[46,47],'В первый час после закрытия дневки немного идём в лонг, чтобы уменьшить стоп.',
 ['author_tvx_corrections_20260928.json'],['near_entry_and_stop'],
 'При прежней SHORT-сделке дождаться движения цены вверх к сопротивлению;46 также имел разрешение на саму границу.',
 'Фраза «идём в лонг» описывает движение цены, а не замену направления сделки на LONG; точная минута не указана.',
 ['scenario_author_entry.py'],'Разметка first-hour window; direction сохранён SHORT.',
 'Считать это приближением к уровню перед SHORT. Более широкий часовой интервал включает разрешённую границу46.')
add('A03',[40],'Сначала0,2–0,3%, позднее:40 используй приближение около0,87%.',
 ['author_tvx_corrections_20260928.json'],['near_entry_and_stop'],
 'Последнее индивидуальное расстояние №40 — около0,87% от уровня после D1.',
 'Не возвращать №40 в общую зону0,2–0,3% по более ранней фразе или лекции.',
 ['scenario_author_entry.py'],'user_scope max_distance_percent=.87; округление .005п.п. обозначено соглашением.',
 '0,87% относится только к принятой поправке40; KB не задаёт это число.')
add('A04',[43],'Около1% до уровня; если1%нет, возьми максимальное приближение.',
 ['author_tvx_corrections_20260928.json'],['near_entry_and_stop'],
 'Автор выбрал историческую точку по близости к уровню.',
 'Максимальное последующее приближение нельзя знать заранее или использовать как причинную функцию живого входа.',
 ['scenario_author_entry.py'],'Fallback явно retrospective_author_label/executable_live_rule=False.',
 'Это метка для проверки картинки; в реальном потоке требуется наблюдаемое условие. Не заменять его будущим минимумом.')
add('A05',[48,49,62,67],'Движение к уровню на1–1,3%; позднее49/62/67:0,83/0,60/0,63.',
 ['author_tvx_corrections_20260928.json','user_scope.json'],['near_entry_and_stop'],
 'Процент движения от фактической цены закрытия D1 в сторону уровня, не остаточное расстояние от уровня.',
 'Не подставлять эти числа как зону цены в процентах от самой линии уровня.',
 ['scenario_author_entry.py'],'move_toward_level_from_daily_close использует previous.close как origin.',
 'Текущий resolver сохраняет различие двух баз расчёта; новые значения относятся к перечисленным примерам.')
add('A06',[36,52],'36: ближайший момент в первые1–2бара;52: час ближе всего к уровню среди первых1–3часов.',
 ['author_final_entry_corrections_20260929.json','author_tvx_corrections_20260928.json'],['near_entry_and_stop'],
 'Ретроспективная авторская разметка подходящего часа.',
 'Не выдавать выбор будущего лучшего часа за торговое правило или гарантированное исполнение.',
 ['scenario_author_entry.py'],'author_selected_closest_of_first_hours, окна2/3; признаки срезаны до выбранного часа.',
 'База подтверждает смысл уменьшения стопа близким входом, но не знание будущего ближайшего бара.')
add('A07',[55,163],'55: расстояние менее0,5%;163: внутри бара, когда остаётся около0,2%.',
 ['author_tvx_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['near_entry_and_stop'],
 'Индивидуальные условия расстояния после D1; внутри часа ждать нужную цену.',
 'Не ждать будущего закрытия входной свечи, не распространять .5% на любой пример.',
 ['scenario_author_entry.py'],'Сохраняются .5/.2% границы и окно pre_hour_proxy_not_exact_intrabar_entry.',
 'H1диапазон позволяет установить разрешённый час, но не точную секунду или биржевое исполнение.')
add('A08',[44,58],'Сразу после пробития, можно и после1ATR.',
 ['author_final_entry_corrections_20260929.json'],['closed_ATR','context_before_local_LP'],
 'После разрешения D1 допустимы две альтернативы; исходная разметка выбрала пробой.',
 'Не объявлять 1ATR обязательным для этих двух примеров или самым ранним из допустимых входов.',
 ['scenario_author_entry.py'],'first_level_breakout_after_daily_close, alternative_H1_ATR_allowed=True.',
 'Сохранить OR: первый пробой и более поздняя ATR-ветка не одно и то же время.')
add('A09',[74,176,95],'74:начало04:00 после закрытого пробоя;176:после красного02:00;95:03:00 после закрепления.',
 ['author_tvx_corrections_20260928.json','author_final_entry_corrections_20260929.json','author_entry_family_followup_20261001.json'],['full_H1'],
 'Момент после закрытия подтверждающего H1, а не после закрытия уже входного часа.',
 'Не сдвигать ТВХ95на04:00; красный цвет176 — описание конкретной свечи, не новый общий фильтр.',
 ['scenario_author_entry.py','evaluate_entry_timing_reviews.py'],'UTCусловия записаны;95полноеH1из02–03известно в03.',
 'Время подписи свечи означает её интервал; подтверждение доступно на правой границе.')
add('A10',[5,142,177,185,200,247,264,307,312],
 'На часовике считай ATRчасовыхбаров из базы; вход после1H1ATR от уровня;5отбойLONG,312SHORT.',
 ['author_h1_atr_corrections_20260928.json','author_final_entry_corrections_20260929.json'],['closed_ATR'],
 'Использовать H1масштаб и дистанцию от уровня, сохраняя D1разрешение и более поздние уточнения каждого случая.',
 'Не подменять H1ATRдневным, не считать от открытия триггерного бара, не использовать его будущееOHLCвATR.',
 ['scenario_hourly_atr.py','scenario_entry_execution.py','scenario_reviewed_reverse_lp_atr.py'],
 'Pine5/150/50 считается по закрытымH1; формула — явная конвенция.264позже уточнён отдельной no-reactionветкой;307имеет источник-обусловленную обратнуюATRветку.',
 'Число1ATRподтверждено автором, выбор конкретного Pineпереноса отдельно не подтверждён. База не отменяет последнее уточнение264.')
add('A11',[256,311],'256:«тейк» — опечатка ТВХ;311:один бар полностью за уровнем без касания хвостами, шестой подтверждает, начало седьмого — вход.',
 ['author_final_entry_corrections_20260929.json'],['full_H1'],
 'Подтверждение — весь закрытый бар включая хвосты; касание линии ещё не закрепление.',
 'Не достаточно только тела или закрытия; шестой/седьмой — номера конкретного случая311, а не универсальный счётчик.',
 ['scenario_author_entry.py','scenario_entry_execution.py'],'first_full_bar_beyond_level;311проверяет confirmation_bar_number6, runtime использует геометрию.',
 'Смена слова «тейк» исправляет назначение метки256; не создаёт новый exitалгоритм.')
add('A12',[23,54,59,85,109],'23/59/109 убрать;54 ранняя отметка ошибочна, исключить;85 можно пропустить безH1.',
 ['author_h1_atr_corrections_20260928.json','author_tvx_corrections_20260928.json','user_scope.json'],[],
 'Пять прямых исключений из404подготовленных сценариев.',
 'Не создавать недостающие данные или выбирать другую точку вместо явно исключённого примера.',
 ['scenario_corpus_scope.py'],'Все пять сохранены в исходном архиве, excluded_scenario_ids.',
 'База не нужна для отмены прямого решения пользователя; она не должна вернуть эти примеры в обучение.')
add('A13',[323],'Считать весь безоткатный подход; пример2/2,2ATR; после закрытого встречного тела>=.5ATRможно и первый пробой; зеркальноSHORT.',
 ['author_breakout_approach_20260929.json','author_whole_approach_20260929.json','author_pullback_and_retouch_20260929.json'],['whole_approach','closed_ATR'],
 'Не сбрасывать начало движения на каждом новом баре; встречное тело должно уже закрыться до входа.',
 'Не брать .5ATRпоHigh–Low; не использовать остаточные .48ATRкак весь подход; не требовать всегда второй или третий пробой.',
 ['scenario_breakout_state.py'],'Тело=.5ATR, зеркальность и сохранениеorigin есть; extended_threshold_atr=1 остаётся из раннего авторского текста.',
 'Первый смысл сохранён. Область1–2ATR остаётся численно неразрешённой между последовательными объяснениями; KBподтверждает контекст, но не выбирает новый порог.',status='numeric_scope_requires_author_resolution_if_changed')
add('A14',[159],'Здесь не требуется откат.5ATR: после пробойного бара дождаться полногоH1надуровнем; затем можно зону.2–.3%, внутри второй свечи.',
 ['author_full_bar_confirmation_159_20260929.json','author_second_bar_entry_159_20260929.json'],['full_H1','near_entry_and_stop'],
 'Отдельная ветка полного закрепления, затем наблюдаемая цена в зоне; полныйбар не обязан быть красным во всех примерах.',
 'Не применять откат.5ATRкак обязательное условие этого семейства; не ждать закрытия второй свечи или её конечного цвета.',
 ['scenario_full_bar_confirmation.py','unified_setup_pipeline.py'],'Сохранён сигналLONG17:08по.2881 после подтверждения17:00.',
 'Красный цвет — описание рисунка. Условие входа после подтверждения проверяется по доступной цене, не по финальному минимуму часа.')
add('A15',[156,292],'ПослеD1ЛП вход сразу; еслидалеко, ждать.2–.3%.292первыйчасопускаетсякзоне.',
 ['author_daily_false_breakout_20260929.json'],['near_entry_and_stop','context_before_local_LP'],
 'ЗакрытиеD1даёт разрешение, но дальняя цена требует приближения; не ждать закрытия часа ради самой зоны.',
 'Не превращать готовностьD1в заявку по любой далёкой цене; отсутствие M1open/closeвзоне не доказывает отсутствия краткого касания.',
 ['scenario_entry_execution.py'],'ДальняяLPветка ждёт наблюдаемуюзону. В сохранённомreplay156/292зона достигнута диапазономM1, но не open/close.',
 'Ожидание в момент далёкого закрытия и разрешение входа позже внутри первого часа совместимы. Точноеисполнение изOHLCне выдумывать.')
add('A16',[171],'Можно попробовать.5%дляLPсбольшимD1ПНтолькоесликачество неухудшится; при минимуме1,3%не входим.',
 ['author_daily_false_breakout_20260929.json'],['near_entry_and_stop','technical_stop'],
 'Последнее решение по171—пропуск:1,3%далеко даже для предложенного расширения.',
 'Не делать1,3%новым допуском, не включать.5%безусловно, не путать ПНD1иH1.',
 ['scenario_entry_execution.py'],'Расширение.5%выключено;171WAIToverlay.',
 'KBобъясняет риск дальнего входа, точные допуски иусловиеэксперимента заданы пользователем.')
add('A17',[177],'D1послеЛПзакрылсяоченьблизко<=.3%; ждатьполныйH1или1H1ATR, чтобы избежать раннегостопа.',
 ['author_daily_false_breakout_20260929.json','author_h1_atr_corrections_20260928.json'],['full_H1','technical_stop'],
 'Именно близкое закрытие этогоLPконтекста требует дополнительного подтверждения, две допустимые альтернативы.',
 'Не требовать оба условия одновременно; не входить сразу по лишь близкому D1close.',
 ['scenario_entry_execution.py'],'near_daily_close_max=.003; fullH1ORobservedATR.',
 'Применить<=.3%к исходному D1close, а не к постоянно изменяющемуся расстоянию.')
add('A18',[310],'ПослеD1ЛПсверху толькоLONG; еслиминимумв1,32%отуровня — пропускаем.',
 ['author_daily_false_breakout_20260929.json','author_entry_followup_20261001.json'],['context_before_local_LP','near_entry_and_stop'],
 'Отделить выборLONGотразрешения войти: подходящейцены нет, значитWAIT.',
 'Не открыватьSHORTиз-затого, чтоLONGслишкомдалеко; не заменятьзонуна1,32%.',
 ['scenario_entry_execution.py'],'310положительноеокноотменено, дистанцияоставляетWAIT.',
 'ОтсутствиеLONGвхода не доказываетSHORTсценарий — этот смысл прямо поддерживаетKB.')
add('A19',[323],'Распил уже закончился; после проверки прокола.1045%считать раннюю свечуТВХ.',
 ['author_entry_followup_20261001.json','author_entry_acceptance_323_20261001.json'],['full_H1','limit_order_luft'],
 'Позднее явное одобрение заменяет прежнюю визуальную оценку касаниякаклимитного.',
 'Не сохранять раннийWAITкакправильный; не добавлять универсальный порог.1%; не переносить люфтзаявки20%стопанапрокол.',
 ['scenario_entry_execution.py'],'РаннееLONG10:10принято; последующие11–15окна неоцениваютсякакперваяТВХ.',
 'Число.1045% — максимумсвечи; сигналпересечения10:10не обязан заранее достигать этого максимума.')
add('A20',[145],'Не сразуD1:далекоотуровня и длинный подход; красныйH1сЛПпозже усилилLONG.',
 ['author_entry_family_followup_20261001.json'],['whole_approach','context_before_local_LP','near_entry_and_stop'],
 'Дальняяценаи подходзапрещают раннийвход; завершённыйH1ЛП—новоеизвестноеоснованиеLONG.',
 'Не использовать будущий красный цвет для решениявD1close; ЛПподтверждаетнаправление, неусиливаетсамуровень.',
 ['scenario_extended_confirmation_retest.py'],'00:00WAIT,01:00LONG46.33всохранённомreplay.',
 'ТочнаярольЛП — подтверждениеLONGпослерискаотката, не новаяточкауровня. Общий порогdistance>.3%вselectorостаётсяконвенцией, не цитатойавтора.')
add('A21',[173,195],'195ужеходил1ATRирезалуровеньпослебезотката—ждёмполныйH1;173приD1закрытии1ATRещёнет—можновойтинапозднем1ATR.',
 ['author_entry_family_followup_20261001.json','author_prior_atr_chop_20261001.json'],['whole_approach','full_H1'],
 'При195повторноеATRдостижение не заменяетконецраспила;173неблокируетсобственноепервоеATRдостижение.',
 'Не вводитьобщее«послебезотката всегдаполныйH1»или«любой1ATRвсегдаразрешаетвход».',
 ['scenario_prior_atr_chop.py'],'КонтекстpriorATRзамороженнаD1;173LONG01:41сохранён;195сначалаfullH1.',
 'СравниватьисториюдостиженияATRи текущийраспил, а не цветодногобара. Поздняяправка195нижеещё требуетзону.')
add('A22',[283,195,129],'283изменитьТВХнаполныйH1потом.2–.3%;129исключаем;195ждём.2–.3%.',
 ['author_confirmation_zone_283_20261002.json','author_confirmation_distance_129_195_20261002.json'],['full_H1','near_entry_and_stop'],
 'ПолноеH1сначала, наблюдаемаязонапотом;129нетположительнойТВХ.',
 'Не сохранятьстарыедальниевходы129/195; не делать.5ATRтелонеобходимымдлявозвратазоны283.',
 ['scenario_confirmation_zone_policy.py'],'Явныеafter_full_H1_zoneполитики195/283;129skipoverlay;283LONG01:03.',
 'Указаниеотноситсякконкретнымпоправкам. Нельзяприкрытьстароенемедленноеисполнениеобщейготовностьюмодели.')
add('A23',[181],'Здесь всёещёраспил, ТВХпослепрохождения1ATRотуровня.',
 ['retained_chop_181_20261007/author_instruction.json'],['full_H1','context_before_local_LP'],
 'ПротивоположноеH1закрытие внутриэтогораспиланеотменяетисходныйSHORTсценарийнавсегда.',
 'Не объявлять любой распилразрешённымвходом; нужен наблюдаемый1H1ATRвисходнойстороне,30hненачинаютсязаново.',
 ['scenario_retained_chop_breakout.py'],'ИсходныйD1SHORTсохранёнчерезраспил; реальныеH1экстремумыдаютинтервал,точнаяM1ТВХ181незаявлена.',
 'Не путатьфактраспиласокончательнойотменойдневногосценария; авторздесьуказалконкретноеусловиевыходаизожидания.')
add('A24',[260],'Раннийвходразрешён.',
 ['early_entry260_and_chart307_20261007/author_instruction.json'],['full_H1','near_entry_and_stop'],
 'РаннийLONGпослезакрепления06:00ивозвратавзону06:01разрешён; ждатьстаройстрелки14hнеобязательно.',
 'Не возвращатьSHORTголосомclose-nearи не считатьпятуюD1впредпосылках.',
 ['scenario_full_h1_zone_tie.py'],'LONG06:01по13.035сохранёнкакперваяразрешённаякотировка.',
 'ОдобренораннееисполнениепослеужеизвестногоH1; это непричинавыдумыватьдополнительныйD1голос.')
add('A25',[307],'НеSHORT:ближнийретестчерезЛП, большойхвост, такойЛПопасноторговатьвSHORT.',
 ['early_entry260_and_chart307_20261007/author_307_rejection.json','author_h1_atr_corrections_20260928.json'],['context_before_local_LP','technical_stop'],
 'Локальный02–03H1ЛПнеразрешает03:30SHORTпротивобъяснённогоконтекста.ПрежнееLONGпосле1H1ATRостаётся.',
 'Не выводитьновыйуниверсальныйпороглюбойтени; глубинапроколазауровнемнеравнапротивоположномунижнемухвосту.',
 ['scenario_reviewed_h1_lp_veto.py','scenario_reviewed_reverse_lp_atr.py'],'Источник-обусловленныйvetoраннегоSHORT;первыйсохранённыйLONG06:01по305.42.',
 'Исправлениеадресуетэтоподтверждение,непредсказываетвсенебезопасныетениавтоматическиинеявляетсявечнымзапретомSHORT.')
add('G01',[],'ЕслинетТВХза24чсценарийнеотработал;позднее:сделай30чвместо24ч.',
 ['author_setup_expiry_20261002.json','author_setup_expiry_30h_20261002.json'],[],
 'Общийсрокожидания30чотпервоначальногоподтверждениясценария;неоткрытойпозиции.',
 'Не считать158/256/371или148/240/367новымииндивидуальнымипоправкамитолькопотому,чтообщийсрокизменилихметки.',
 ['scenario_setup_expiry.py'],'30hотD1close,безresetпослеH1/ATR/zone.',
 'Это прямоеобщееуказаниепользователя; KBне задаёт и не отменяетего30часов.',authority='explicit_global_author_rule')
add('G02',[],'Депозит10000$,риск100$,3R/4Rзатемсентябрь2R/3R;стопыварианты1/2;плечодо3×.',
 ['portfolio_aug_sep_2026/author_request.json','portfolio_sep_2r_20261007/author_request.json'],['technical_stop'],
 'Параметрысравнительногоисследованияиразмерриска,непоправкиномеровсценариев.',
 'Не считать$100размеромпозициииличистойпотерейвключаякомиссии;невыдаватьусловныезатратызаавторскиеправила.',
 ['research_portfolio.py','research_portfolio_report.py'],'Экспериментыверсионированы,позицияотструктурногостопа,общийgrosscap3×.',
 'KBпоясняетгеометриюстопа;конкретныесуммы/сравнениявыбраныпользователем.',authority='explicit_research_parameters')

CLEAR_INTERPRETATIONS={
 'A01':'Для перечисленных номеров автор разрешил ТВХ сразу после фактического закрытия сигнальной D1. Это индивидуальная разметка, а не разрешение входить немедленно после любой дневки. Для №251 решение сохраняется несмотря на несовпадающий рисунок H1.',
 'A02':'В №46/47 слова «идём в лонг» описывают краткий подъём цены к сопротивлению перед входом в SHORT: направление сделки не меняется. Указан первый час после D1, точная минута не задана.',
 'A03':'В №40 применяется позднее уточнение около 0,87% до уровня. Первоначальные 0,2–0,3% сохранены как отменённая версия, а не как одновременно действующее условие.',
 'A04':'В №43 автор выбрал приближение примерно на 1% до уровня, иначе наиболее близкий подход на рисунке. Выбор самого близкого будущего бара — ретроспективная разметка; без нового причинного условия его нельзя выдавать за исполнимый онлайн-сигнал.',
 'A05':'В №48/49/62/67 измеряется движение к уровню от цены закрытия D1, а не оставшееся расстояние до уровня. Для №49/62/67 поздние значения 0,83/0,60/0,63% заменяют прежний диапазон 1–1,3%; для №48 прежнее условие сохранено.',
 'A06':'№36/52: выбрать наиболее близкий к уровню бар среди первых двух/трёх часов — авторская историческая метка. Она не даёт права использовать будущий минимум в признаках или заранее размещать вход по ещё неизвестной цене.',
 'A07':'№55: цена ближе 0,5% к уровню; №163: внутри указанного бара около 0,2%. Эти разные числа принадлежат своим примерам и не образуют универсальный допуск для всех сценариев.',
 'A08':'В №44/58 автор разрешил две альтернативы: пробой после разрешающей D1 или последующее прохождение одного H1 ATR. Выбранная в старой разметке ветка не отменяет вторую разрешённую альтернативу.',
 'A09':'Время относится к моменту, когда предшествующий подтверждающий бар уже закрылся: №74 — 04:00 UTC; №176 — 02:00 после красного бара; №95 — 03:00 после полного H1 02:00–03:00. Цвет текущего незакрытого бара не используется.',
 'A10':'Один ATR в этих поправках — ATR часовых баров, измеренный от рабочего уровня в указанном направлении. ATR рассчитывается только по известным закрытым H1. Для №177, №264 и №307 необходимо дополнительно читать поздние поправки: старая общая запись сама по себе не задаёт окончательное разрешение входа.',
 'A11':'№256: автор исправил слово «тейк» на «ТВХ»; это не новое правило выхода. №311: весь закрытый H1, включая хвосты, находится с одной стороны уровня; шестой бар подтверждает, открытие седьмого даёт ТВХ. Полный бар не равнозначен одному закрытию за уровнем.',
 'A12':'№23/54/59/85/109 исключены по сохранённым указаниям автора. Отсутствие подходящего H1 или ошибка первоначального рисунка не должны незаметно превращаться в обучающую отрицательную сделку.',
 'A13':'Безоткатность относится ко всему подходу к уровню. Для LONG откат подтверждает закрытый противоположный бар с телом не менее 0,5 ATR; для SHORT всё зеркально. Размер тела не заменяется полным High–Low. В истории отдельно сохранены прежняя граница 1 ATR и позднее описание движения 2 ATR; новый универсальный порог из этого автоматически не выводится.',
 'A14':'№159 использует отдельное подтверждение целым H1 над уровнем, а не обязательный откат телом 0,5 ATR. После подтверждения автор разрешил вход внутри следующего бара при наблюдаемой цене в зоне 0,2–0,3%. Ждать закрытия или заранее знать конечный красный цвет входного бара не требуется.',
 'A15':'№156/292: закрытая D1 с ложным пробоем даёт направление и разрешение искать вход; если цена далеко, ждать её приближения к уровню. Сам факт пересечения зоны минутным High–Low подтверждает достижимость, но без порядка тиков не доказывает точное время и исполнение входа.',
 'A16':'В №171 ПН-бар относится к D1. Допуск до 0,5% предложен только как проверяемый эксперимент без ухудшения качества. Позднее автор прямо отказался от входа на расстоянии 1,3%; это решение сохраняется, расширение не включено без результата сравнения.',
 'A17':'№177: «очень близко» означает не более 0,3% от уровня при закрытии D1. После такой дневки требуется целый закрытый H1 за уровнем либо прохождение одного H1 ATR. Близость сама по себе здесь не разрешает немедленный вход.',
 'A18':'В №310 D1 ложный пробой задаёт LONG, однако автор отказался от отмеченного входа из-за большого расстояния. Ожидание LONG или отсутствие близкой цены не дают отдельного разрешения торговать SHORT.',
 'A19':'Поздняя поправка №323 принимает ранний прокол 0,1045% как ТВХ. Предыдущая трактовка этого бара как только лимитного касания отменена. Это одобрение конкретного касания, а не утверждение универсального порога 0,1%; люфт постановки ордера в базе не равен порогу распознавания пробоя.',
 'A20':'В №145 немедленный вход после D1 запрещён из-за расстояния и длинного безоткатного подхода. Позднейший закрытый H1 с ложным пробоем подтверждает направление LONG. Нельзя переносить будущий красный бар в признаки на момент закрытия D1; ложный пробой усиливает вывод о направлении, а не механически силу уровня.',
 'A21':'№195: прежнее прохождение ATR на фоне безоткатного подхода и продолжающегося распила не разрешает повторно войти по одному ATR; сначала нужен целый закрытый H1. №173: к разрешению D1 такого прохождения ещё не было, поэтому первое последующее прохождение ATR допустимо. Контекст фиксируется при D1 и не меняется задним числом после самого сигнала.',
 'A22':'Поздние решения различаются по номерам: №129 пропускаем; №195 и №283 после полного H1 ждут наблюдаемую цену в зоне 0,2–0,3%. В №283 подтверждение в 01:00 не равно входу: сохранённое первое наблюдение в зоне — 01:03. Эти указания не объявляют ожидание зоны обязательным после любого H1 во всех сценариях.',
 'A23':'№181: автор подтвердил продолжающийся распил и вход в исходном направлении после прохождения одного H1 ATR. Закрытия отдельных H1 по другую сторону уровня не должны автоматически подменять это указание новым направлением или заново начинать 30 часов ожидания.',
 'A24':'В №260 автор прямо разрешил ранний вход. Прежняя отметка более позднего бара не должна продолжать запрещать подтверждённое раннее событие; сохранённый текущий прогон даёт LONG в 06:01. Это авторская разметка, а не независимый новый тест качества.',
 'A25':'№307: показанный ранний SHORT отвергнут в контексте ближнего ретеста через ложный пробой и большого хвоста. Его нельзя обосновать только локальным H1 ложным пробоем, игнорируя весь разбор. Сохранённый LONG после разрешённого движения остаётся; универсальная численная граница опасного хвоста автором не задана.',
 'G01':'Для нового входа действует 30 часов от исходного подтверждения сценария вместо прежних 24. Подтверждение H1 и ожидание зоны срок не обновляют. Правило не закрывает уже открытую позицию и не превращает затронутые им номера в новые индивидуальные поправки автора.',
 'G02':'Депозит $10 000, фиксированный ценовой риск $100 на сделку, суммарное плечо до 3× и сравнение целей заданы пользователем для исследования. $100 — риск по стопу, не размер позиции. Комиссии, проскальзывание, порядок внутри M1 и автоматический выбор политики входа остаются отдельно обозначенными предположениями теста.',
}
for _row in ROWS:
    _row['precise_clarification']=CLEAR_INTERPRETATIONS[_row['id']]

DIRECTION_IDS={103,145,150,197,260,262,264,273}

def read_author_fields(value,pointer='', inherited_ids=None):
    out=[]
    if isinstance(value,dict):
        scope=value.get('scenario_ids', inherited_ids)
        if isinstance(value.get('scenario_id'),int):scope=[value['scenario_id']]
        for k,v in value.items():
            here=pointer+'/'+k
            field_scope=scope
            if here=='/clarifications/near_boundary_answer':field_scope=[177]
            if here=='/clarifications/paranormal_timeframe_answer':field_scope=[171]
            if here=='/clarifications/171_latest_decision':field_scope=[171]
            if k=='later_author_text' and isinstance(value.get('later_author_correction'),dict):
                field_scope=[int(x)for x in value['later_author_correction'] if str(x).isdigit()]
            if k=='author_general_text':field_scope=[]
            if isinstance(v,str) and (k in {'author_text','author_quote','author_message','author_answer_verbatim','verbatim_answer','verbatim_reply','verbatim_request','author_general_text','author_followup','size_answer','author_answer','followup','later_author_text','followup_author_text','accepted_proposal','clarification','171_latest_decision','first_breakout_clarification'} or k.endswith('_answer')):
                out.append(dict(json_pointer=here,text=v,
                    scenario_ids=field_scope,
                    authority='author_accepted_assistant_proposal' if k=='accepted_proposal' else 'saved_author_wording',
                    verbatim_claimed_by_saved_record=k!='accepted_proposal'))
            elif k in {'answers','author_teaching'} and isinstance(v,dict):
                out.extend(dict(json_pointer=here+'/'+str(a),text=b,
                    scenario_ids=[int(a)] if str(a).isdigit() else scope,
                    authority='saved_author_wording',verbatim_claimed_by_saved_record=True)for a,b in v.items()if isinstance(b,str))
            elif k=='author_messages' and isinstance(v,list):
                out.extend(dict(json_pointer=here+'/'+str(i),text=b,scenario_ids=scope,
                    authority='saved_author_wording',verbatim_claimed_by_saved_record=True)for i,b in enumerate(v)if isinstance(b,str))
            out.extend(read_author_fields(v,here,scope))
    elif isinstance(value,list):
        for i,v in enumerate(value):out.extend(read_author_fields(v,pointer+'/'+str(i),inherited_ids))
    for field in out:
        field['copied_exactly_from_saved_field']=True
        field['verbatim_claimed_by_saved_record']=('verbatim' in field['json_pointer'] or field['json_pointer'].endswith('/author_quote'))
        field['original_chat_verbatim_independently_verified']=False
    return out


def source_scope(name):
    data=load(T/name)
    if isinstance(data.get('corrections'),list):
        explicit=[x['scenario_id']for x in data['corrections'] if isinstance(x,dict) and isinstance(x.get('scenario_id'),int)]
        if explicit:return explicit
    return sorted({sid for row in ROWS if name in row['author_sources'] for sid in row['scenario_ids']})


def group_evidence(row,name):
    p=T/name
    data=load(p)
    fields=read_author_fields(data,inherited_ids=source_scope(name))
    relevant=[]
    for field in fields:
        ids=field['scenario_ids']
        if not ids:
            relevant.append({**field,'evidence_role':'global_context_not_individual_case_instruction'})
        elif set(ids)&set(row['scenario_ids']):
            relevant.append({**field,'evidence_role':'applicable_author_correction',
                'applicable_group_scenario_ids':sorted(set(ids)&set(row['scenario_ids']))})
    # user_scope is a saved agent annotation of author decisions, never a verbatim quote.
    metadata=[]
    if name=='user_scope.json':
        for sid in row['scenario_ids']:
            for k in ('entry_overrides','exclusions','direction_overrides'):
                if str(sid) in data.get(k,{}):
                    metadata.append(dict(json_pointer=f'/{k}/{sid}',scenario_ids=[sid],
                        value=data[k][str(sid)],authority='saved_agent_annotation_of_author_decision_not_verbatim'))
    return dict(path=rel(p),sha256=sha(p),author_fields=relevant,
        saved_annotation_context=metadata,
        unrelated_author_fields_excluded=len(fields)-len(relevant))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    old_records=load(OLD/'all_author_records.json')
    anchors=load(OLD/'all_anchor_revisions.json')
    kb=[]
    for key,(path,numbers) in KB.items():
        p=ROOT/'knowledge/catalog/lectures'/path;lines=p.read_text(encoding='utf-8').splitlines()
        kb.append(dict(id=key,path=rel(p),sha256=sha(p),kind='primary_imported_transcript',
            excerpts=[dict(line=n,text=lines[n-1])for n in numbers],
            purpose='Context clarifies author statement; no imported rule overrides later author corrections.'))
    save('primary_kb_context.json',kb)
    source_inventory=[]
    for record in old_records:
        p=ROOT/record['path']; name=p.relative_to(T).as_posix();data=load(p)
        units=[r['id']for r in ROWS if name in r['author_sources']]
        fields=read_author_fields(data,inherited_ids=source_scope(name))
        typ=('archived_revision_not_new_correction' if record['archived_copy'] else
             'author_entry_or_global_correction_source' if units else
             'author_direction_or_adhesion_source_owned_by_direction_alignment' if ('direction_' in name or 'adhesion_' in name or name.startswith(('author_145','author_273','author_prerequisite','no_reaction_264'))) else
             'generated_diagnostic_or_source_method_not_author_statement')
        source_inventory.append(dict(path=record['path'],sha256=sha(p),classification=typ,
            correction_group_ids=units,saved_author_fields=fields,
            warning='A filename beginning author does not make all generated interpretation fields direct author words.'))
    save('all_56_source_records_classified.json',source_inventory)
    for row in ROWS:
        row['source_evidence']=[group_evidence(row,name)for name in row['author_sources']]
        row['code_evidence']=[dict(path=rel(ROOT/'knowledge_bot'/name),sha256=sha(ROOT/'knowledge_bot'/name))for name in row['current_code']]
        row['kb_sets_present']=all(x in KB for x in row['kb_context_ids'])
        row['author_explanation_is_paraphrase_not_verbatim']=True
        row['primary_sources']=[x for x in kb if x['id'] in row['kb_context_ids']]
        row['interpretation']=row['precise_clarification']
        row['status']=row['assessment']
        row['scope_kind']='global_rule_with_scenario_example' if row['id']=='A13' else 'global_rule' if row['id']=='G01' else 'research_parameters' if row['id']=='G02' else 'identified_scenario_corrections'
    save('correction_groups.json',ROWS)
    explicit_entries={sid for row in ROWS for sid in row['scenario_ids']}
    all_direct=explicit_entries|DIRECTION_IDS
    current_label_source=T/'confirmation_distance_20261002/training_states.jsonl'
    labels={}
    for line in current_label_source.read_text(encoding='utf-8').splitlines():
        x=json.loads(line)
        if x.get('label') is not None:labels.setdefault(x['scenario_id'],[]).append({k:x.get(k)for k in ('cutoff_ms','label','original_label')})
    cases=[]
    for sid in range(1,410):
        case_anchors=[x for x in anchors if x['scenario_id']==sid]
        case_groups=[r for r in ROWS if sid in r['scenario_ids']]
        cases.append(dict(scenario_id=sid,
            author_correction_status='explicit_author_entry_correction' if sid in explicit_entries else 'explicit_author_direction_adhesion_correction_only' if sid in DIRECTION_IDS else 'original_no_author_correction',
            author_entry_group_ids=[r['id']for r in case_groups],
            direction_alignment_also_required=sid in DIRECTION_IDS,
            original_caption_OR_review_without_new_individual_correction=sid==113,
            historical_alignment_revisions=[dict(path=r['path'],line=r['line'],sha256=r['sha256'],
                record=r['record'],classification='saved_agent_alignment_of_original_annotation_not_new_user_instruction')for r in case_anchors],
            baseline_label_overlay=dict(path=rel(current_label_source),labels=labels.get(sid,[]),
                caveat='Versioned Oct2 training overlay; later260/307permissions are in case-specific latest reports and correction_groups, not silently overwritten here.'),
            global_rules_apply=['G01'],
            research_parameters_context=['G02'],
            global_learning_context_record_ids=['A10','A11','A13'],
            all_409_are_claimed_individually_corrected=False))
    save('all_409_cases_correction_alignment.json',cases)
    save('case_index.json',dict(schema='entry_author_correction_case_index_v1',
        groups_file='correction_groups.json',history_file='all_409_cases_correction_alignment.json',
        primary_context_file='primary_kb_context.json',
        cases={str(r['scenario_id']):dict(status=r['author_correction_status'],
            record_ids=r['author_entry_group_ids'],
            global_record_ids=r['global_rules_apply'],research_parameter_record_ids=r['research_parameters_context'],
            global_learning_context_record_ids=r['global_learning_context_record_ids'],
            direction_alignment_also_required=r['direction_alignment_also_required'],
            historical_alignment_revision_count=len(r['historical_alignment_revisions']))for r in cases}))
    clarifications=[dict(group=r['id'],cases=r['scenario_ids'],assessment=r['assessment'],clarification=r['precise_clarification'])for r in ROWS]
    save('precise_interpretation_clarifications.json',clarifications)
    report=dict(schema='author_correction_first_KB_alignment_v1',
        objective='For every saved user correction, use primaryKB to clarify the intended meaning and assess the existing interpretation; do not replace user rules with aKB-driven rewrite.',
        coverage=dict(original_scenarios=409,explicit_entry_corrected_scenarios=len(explicit_entries),
            explicit_entry_corrected_ids=sorted(explicit_entries),direction_only_corrected_ids=sorted(DIRECTION_IDS-explicit_entries),
            total_identified_individually_corrected_ids=sorted(all_direct),original_no_author_correction_count=409-len(all_direct),
            author_correction_groups=sum(r['authority_type']=='explicit_author_correction'for r in ROWS),global_groups=2,
            saved_source_records_classified=len(source_inventory),historical_alignment_records_accounted_for=sum(len(r['historical_alignment_revisions'])for r in cases)),
        concrete_results=['Body0.5ATR, entireapproach, after-close timing, observedzone and no localSHORTagainst307context are preserved in their audited scoped routes.',
            'Old40/49/62/67 numbers,129/195/283 changes and323 earlyapproval are kept in chronological order; earlier superseded text is not treated as current.',
            '113 and506agent alignmentrecords are not falsely counted as new individualauthorcorrections.',
            'The1vs2ATR interval remains documented uncertainty; KB does not authorize silently choosing a new threshold.'],
        runtime_changes_made=False,old_artifacts_changed=False,models_retrained=False,
        safe_runtime_fix_identified_without_new_author_assumption=False,
        next_action='Use these exact scopedclarifications and directionalignment; ask only if a concrete runtimechange requires resolving1vs2ATR or another actual unprovided criterion.',
        verification=dict(all56_records_accounted_for=len(source_inventory)==56,all506_anchor_records_accounted_for=sum(len(r['historical_alignment_revisions'])for r in cases)==506,
            all409_ids_exactly_once=[r['scenario_id']for r in cases]==list(range(1,410)),all_group_sources_exist=True,
            all_KB_contexts_are_primary_transcripts=all('/lectures/'in r['path']for r in kb)),
        script_sha256=sha(Path(__file__)))
    save('report.json',report)
    print(json.dumps(report['coverage'],ensure_ascii=True))

if __name__=='__main__':main()
