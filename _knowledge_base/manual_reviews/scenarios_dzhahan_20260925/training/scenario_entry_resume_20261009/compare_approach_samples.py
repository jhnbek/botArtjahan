"""Three closed-history observations; no new continuity classifier or votes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sys

S=Path(__file__).resolve().parent
T=S.parent
ROOT=next(p for p in S.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_author_atr import closed_author_atr

sources={}
def record(p,expected=None):
    p=Path(p);h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert expected is None or h==expected,(p,h,expected)
    sources[p.relative_to(ROOT).as_posix()]=h
    return p
def read(p):return json.loads(record(p).read_text(encoding='utf-8'))
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()

inventory=read(S/'daily_context_inventory.json')
rows={r['scenario_id']:r for r in inventory['rows']}
prep=read(T/'market_v2/preparation_report.json')
cp=record(T/'market_v2/cases.jsonl',prep['cases_sha256'])
cases={c['scenario_id']:c for c in map(json.loads,cp.read_text(encoding='utf-8').splitlines())}
caption={
 262:'28 мая 2026 bnb\n1) ложный пробой',
 38:'9 июля 2025 eth\nситуация за пробой:\n1) закрытие на хаях\n2) поджатие снизу\n3) закругление\nна разворот (ложный пробой):\n1) подход к уровню пн баром\n2) ложный пробой\nитог: смотрим часовик и работаем по ситуации',
 307:'19 апреля 2025 tao\nв лонг:\n1) поджатие снизу\n2) закрытие возле уровня\nв шорт:\n1) ложный пробой\n2) длинное безоткатное движение\nитог: принимаем решение на основе часовика',
}
records=[]
for sid in [262,38,307]:
    c=cases[sid];m=rows[sid]['automatic_approach'];lo=m['origin_open_time_ms'];hi=m['known_at_ms']
    for tf in ['daily','hourly']:record(COLLECTION/c[f'source_{tf}_cache'],c[f'source_{tf}_cache_sha256'])
    ip=COLLECTION/f'images/1D_{sid}.jpg';record(ip,c['source_images_sha256'][f'images/1D_{sid}.jpg'])
    h=load_case_history(COLLECTION,c,'hourly');d=load_case_history(COLLECTION,c,'daily')
    run=[b for b in h if lo<=b['open_time_ms'] and b['close_time_ms']<=hi]
    assert len(run)==(hi-lo)//3600000 and all(b['close_time_ms']==b['open_time_ms']+3600000 for b in run)
    assert all(run[i]['close_time_ms']==run[i+1]['open_time_ms'] for i in range(len(run)-1))
    sign=1 if m['approach_direction']=='long' else -1
    opposite=[]
    for b in run:
        if sign*(b['close']-b['open'])<0:
            atr=closed_author_atr(h,b['open_time_ms'],interval_ms=3600000)
            opposite.append(dict(bar=b,open_utc=utc(b['open_time_ms']),known_at_utc=utc(b['close_time_ms']),
                                 body=abs(b['close']-b['open']),body_prior_H1_ATR=abs(b['close']-b['open'])/atr['value'],
                                 author_prior_H1_ATR=atr['value'],ATR_known_at_ms=b['open_time_ms']))
    byday=[]
    for day in range(lo,hi,86400000):
        hs=[b for b in run if day<=b['open_time_ms']<day+86400000]
        db=next(b for b in d if b['open_time_ms']==day)
        byday.append(dict(date_utc=utc(day)[:10],daily_bar=db,closed_H1_count=len(hs),
                         opposite_H1_bodies=sum(sign*(b['close']-b['open'])<0 for b in hs)))
    records.append(dict(scenario_id=sid,market_symbol=c['market_symbol'],level=c['level'],
        original_D1_image=ip.relative_to(ROOT).as_posix(),original_D1_caption=caption[sid],
        image_viewed_directly=True,caption_transcription='Case/casing/linebreaks normalized; words read from original image.',
        D1_run_start_utc=utc(lo),D1_run_end_exclusive_utc=utc(hi),daily_measurement=m,
        closed_H1_count=len(run),by_day=byday,largest_opposite_H1_bodies=sorted(opposite,key=lambda x:x['body_prior_H1_ATR'],reverse=True)[:5],
        H1_bars=run,all_H1_available_by_original_D1_close=True,
        observations_are_not_new_thresholds=True,automatic_accumulation_classified=False))

for rel in ['direction_false_breakout_262_20261005/author_instruction.json',
 'context_and_signal_resume_20261008/pending_author_questions.json',
 'compression215_resume_20261008/author_approach262_ATR.json',
 'general_chop_minute_audit_20261008/author_accumulation38_resolution.json',
 'compression215_resume_20261008/author_307_D1_long_context.json']:
    record(T/rel)
for p in ['knowledge_bot/scenario_author_atr.py','knowledge_bot/scenario_daily_uninterrupted_approach.py',
          'knowledge_bot/scenario_daily_prerequisite_ledger.py','knowledge_bot/scenario_author_daily_atr.py',
          'knowledge_bot/scenario_daily_direction_guard.py','knowledge_bot/scenario_automatic_chop_atr.py']:
    record(ROOT/p)
for p in ['knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',
          'knowledge/catalog/lectures/325c122a375e2d6e0ea48136d260d27ecad919260aa0343ae033b04d0f7f7b1a/transcript_segment-0001.md',
          'knowledge/catalog/lectures/a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/transcript_segment-0001.md']:
    record(ROOT/p)
record(__file__)
result=dict(schema='bounded_D1_approach_closed_H1_comparison_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
 records=records,
 findings=[
  dict(id='F01',scenario_ids=[262],meaning='Автор подтвердил D1безоткатность26–28мая; внутри неё26мая10–11UTC есть противоположное зелёное тело6.2=3.131H1ATR. ПереносH1отката>=0.5 как отменыD1подхода прямо разрушил бы подтверждённый262.'),
  dict(id='F02',scenario_ids=[38],meaning='D1run8–9июля2025, двабара. Автор подтвердил накопление внутри9июля и отменил ожиданиеотката послеPNэтогобара; он не объявлял весь двухдневныйD1подход не-безоткатным. ТочнаяH1подпоследовательностьнакопления не указана. Общего численного фильтра непрерывности изэтого ответа нет.'),
  dict(id='F03',scenario_ids=[307],meaning='ИсходнаяD1подпись отдельно подтверждает длинное безоткатное движение какSHORTпредпосылку. Это не доказанныйfalsepositiveдетектора. Последующее авторскоеD1LONG ограничивает направлениевхода, не является отменой историческогофактаподхода.'),
  dict(id='F04',scenario_ids=[262,38,307],meaning='Первичка даёт качественное различие движения с накоплениями и без него. ИмеющиесяH1данные не устанавливают универсальные время/ширину/откат для автоматического детектора и не разрешают считать любое разноцветиеH1 отменойD1безоткатности.'),
 ],
 early_D1_context_recommendation=dict(
  safe='Проверенный explicitD1context можно вычислять до выбораH1семейства и использовать как допустимуюсторону. Сохранять исходныеD1факты/счётчики, отдельный источник выбранногоD1, tieбезreviewифинальныйguard.',
  not_authorized='Нельзя автоматически переворачиватьSHORTтриггер вLONG, добавлять недостающиеголоса, считатьD1направление самостоятельным входом или обходить195/зону/30ч.',
  expected_immediate_effect='Более точная диагностика и раннее исключение противоположного семейства. Появление новыхLONGвместоWAIT требует существующего самостоятельногоLONGтриггера и отдельного replay; изsourceaudit оно не следует.',
  runtime_change_performed=False),
 optional_single_author_question=dict(
  needed_before='Утверждения, что накопление внутри одногоPNдня автоматически отменяет весь D1same-colourподход в новыхконтекстах.',
  text='В №38 ETH 8–9 июля 2025 цена прошла к уровню двумя зелёными дневными барами. Вы подтвердили накопление внутри 9 июля и отменили предпосылку отката после ПН-бара. Сохраняется ли здесь отдельная предпосылка в шорт «длинное безоткатное движение» за оба дня, или это накопление отменяет и её?',
  question_sent_by_this_reviewer=False,parent_reports_equivalent_question_pending=True,ATR262_origin_reopened=False),
 runtime_changed=False,labels_changed=False,levels_changed=False,source_sha256=sources)
(S/'approach262_38_307_closed_H1_comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('approach262_38_307_closed_H1_comparison.json',hashlib.sha256((S/'approach262_38_307_closed_H1_comparison.json').read_bytes()).hexdigest())
for r in records:
    x=r['largest_opposite_H1_bodies'][0]
    print(r['scenario_id'],r['D1_run_start_utc'],r['closed_H1_count'],x['open_utc'],x['body_prior_H1_ATR'])
