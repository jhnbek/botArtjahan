"""Replay both reviewed BTC windows and verify the dated level evidence against the actual archived bars."""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent/'independent_level_checks_20261204'
sys.path.insert(0,str(STUDY))
from entry_cases import DAY, HOUR, TRAINING, digest, read, save, utc
from entry_scan import SCAN_PATH, run_job
from levels import get_frame
from frames import ROOT
from bar_chart import BLUE, VIOLET, Image, ImageDraw, caption, panel


def reviewed_btc():
    binding_file = HERE.parent/'remaining_levels/closed_D1_review.json'
    bindings = read(binding_file)
    baseline = read(STUDY/'local_confirmation_controls.json')
    scanner = runpy.run_path(str(SCAN_PATH))
    model = scanner['load_active_model']()
    comparisons = []
    for binding in bindings['entries']:
        authorized = {k:v for k,v in binding.items() if k!='question_id'}
        authorized.update(schema=bindings['schema'],explicit_author_supervision=True,
            source_ref=binding_file.relative_to(TRAINING).as_posix(),source_sha256=digest(binding_file))
        clock = authorized['daily_known_at_ms']
        day = next(r for r in baseline['rows'] if r['day']==utc(clock-DAY)[:10])
        name = 'local_100688_'+day['day']+'_supplied_author_family.json'
        prior = read(STUDY/'local_controls'/name)
        j = prior['job']
        assert j['permission']==clock and j['end']==clock+30*HOUR
        replay = run_job(j,scanner,model,family_review=authorized)
        automatic = run_job(j,scanner,model)
        first_auto = automatic['first_signal']
        auto_price = {k:first_auto[k] for k in ('entry','direction','utc','distance_pct')} if first_auto else None
        assert auto_price['entry']==day['current']['automatic']['entry']
        assert auto_price['utc']==day['current']['automatic']['utc']
        assert replay['sources']==prior['sources']==automatic['sources']
        assert replay['checked_minute_opens'] and replay['public_checks']
        expected = day['hypothetical_wait_after_confirmation']['first_observed_open']
        current = replay['first_signal']
        if expected:
            assert current and current['entry']==expected['price'] and current['utc'].replace('+00:00','Z')==expected['utc']
            assert current['condition']['confirmation_known_at_ms']==prior['first_signal']['observed_at_ms']
            assert current['condition']['trigger']=='observed_return_after_full_H1'
        else:
            assert current is None and replay['checked_minute_opens']==30*60
        save(HERE/name,replay)
        comparisons.append(dict(permission=day['permission'],family=binding['entry_family'],
            original_confirmation=day['current']['supplied_author_family'],
            automatic_without_supplied_family=auto_price,
            first_admissible={k:current[k] for k in ('entry','direction','utc','distance_pct')} if current else None,
            minute_opens=replay['checked_minute_opens'],public_checks=replay['public_checks'],
            source_review_sha256=digest(binding_file),replay=name,replay_sha256=digest(HERE/name)))
        print(day['day'],comparisons[-1]['first_admissible'],replay['checked_minute_opens'],flush=True)
    save(HERE/'BTC_results.json',comparisons)


def verify_levels():
    sample = read(STUDY/'turn_sources/1000PEPEUSDT_2025-09-01.json')
    job = sample['configuration']['item']['job']
    prices = (.007268,.008289,.0089331)
    file = TRAINING.parent/job['source']
    assert digest(file)==job['source_sha256']
    bars = {b['open_time'][:10]:b for b in read(file)['bars']}
    third, fourth = bars['2024-11-03'],bars['2024-11-04']
    assert fourth['low']<third['low']<fourth['close']<third['close']
    assert all(p!=third['low'] for p in prices)
    nov = [r for r in sample['changes'] if r['price'] in (third['low'],fourth['low'])]
    assert len(nov)==2
    pepe = dict(market=job['symbol'],source=job['source'],source_sha256=digest(file),
        author_working_prices=prices,market_context='range',strong_trend_break=False,
        formal_origin='2024-11-03',formal_origin_price=third['low'],
        third_and_fourth=[{f:r[f] for f in ('open_time','open','high','low','close')} for r in (third,fourth)],
        previous_candidate_comparison=nov,selector_comparison_clock=job['key'],
        promotion_to_working_from_formal_origin=False)
    baseline = read(STUDY/'LDO_359_20260523.json')
    src = TRAINING.parent/baseline['source']
    assert digest(src)==baseline['source_sha256']
    bars = {b['open_time'][:10]:b for b in read(src)['bars'] if b['open_time'][:10]<'2026-06-04'}
    frame = get_frame('LDOUSDT_2026-06-04',['LDOUSDT_2026-06-04'])
    target = .3331
    row = next(r for r in frame['rows'] if r['price']==target)
    assert bars[row['origin']]['high']==target and row['origin']=='2026-06-02'
    assert bars['2026-02-19']['high']==.3330
    ldo = dict(scenario=359,market='LDOUSDT',as_of=baseline['chart_cutoff_utc'],source=baseline['source'],
        source_sha256=digest(src),chart=baseline['source_chart'],chart_sha256=baseline['source_chart_sha256'],
        author_working_price=target,old_pixel_estimate=baseline['adjacent_chart_line']['center'],
        previous_pixel_band=baseline['adjacent_chart_line']['pixel_band'],native_candidate=dict(
            price=row['price'],origin=row['origin'],decision=row['decision'],reasons=row['reasons'],
            own_contacts=row['touches'],reaction_episodes=row['rebounds']),
        earlier_experimental_price=.3248,author_classification_of_separate_03248=None,
        earlier_chop_on_its_own_invalidates_level=False,author_origin_known=True)
    dated = read(HERE/'ldo_author_bars.json')
    reply = next(a['label'] for a in read(HERE/'author_answers.json')
                 if a['question_id']=='LDO_359_03331_author_origin')
    assert dated['level']==ldo['author_working_price']==reply['price']
    assert [r['day'] for r in dated['author_bars']]==reply['bars']
    assert [r['day'] for r in dated['author_bars'] if r['author_highlighted_strong_start']]==reply['strong_starts']
    ldo.update(author_bars_available_at_scenario=[r['day'] for r in dated['author_bars']
                                                   if r['available_at_original_scenario']],
               later_author_confirmations=[r['day'] for r in dated['author_bars'] if not r['available_at_original_scenario']],
               author_strong_starts=reply['strong_starts'],dated_comparison='ldo_author_bars.json')

    anchors = [('0e9adc10',2,647),('00d0ea8',2,703),('78542e32',1,593)]
    kb=[]
    for prefix,unit,line in anchors:
        path=next((ROOT/'knowledge/catalog/lectures').glob(prefix+'*/source_unit-%04d.md'%unit))
        content=path.read_text(encoding='utf-8-sig').splitlines()[line-1]
        assert content.strip()
        kb.append(dict(path=path.relative_to(ROOT).as_posix(),source_sha256=digest(path),line=line))
    save(HERE/'level_evidence.json',dict(PEPE=pepe,LDO=ldo,knowledge_base_sources=kb))
    image=Image.new('RGB',(1280,830),'white')
    ink=ImageDraw.Draw(image)
    caption(ink,36,22,'LDOUSDT · Авторский уровень 0,3331 · Дневные бары',28,bold=True)
    caption(ink,36,69,'Синяя линия — 0,3331. Кружком отмечен максимум указанного дня. Данные до 4 июня 2026, UTC.',18)
    for top,start,end,mark,title in [
        (173,'2026-02-10','2026-02-26','2026-02-19','19 февраля · максимум 0,3330'),
        (529,'2026-05-19','2026-06-03','2026-06-02','2 июня · максимум 0,3331, закрытие 0,3020')]:
        section=[v for k,v in sorted(bars.items()) if start<=k<=end]
        idx=next(i for i,b in enumerate(section) if b['open_time'][:10]==mark)
        caption(ink,62,top-49,title,22,bold=True)
        labels=[(i,b['open_time'][8:10]+'.'+b['open_time'][5:7]) for i,b in enumerate(section)]
        panel(ink,(102,top,1220,top+222),section,levels=[(target,BLUE)],labels=labels,
              markers=[(idx,section[idx]['high'],VIOLET)],decimals=4)
    image.save(HERE/'LDO_03331_bars.png')
    from ldo_author_bars import market_history
    history,_ = market_history()
    current=Image.new('RGB',(1280,1100),'white')
    draw=ImageDraw.Draw(current)
    caption(draw,32,16,'№359 · LDOUSDT · Авторский уровень 0,3331',30,bold=True)
    caption(draw,32,65,'Дневные бары Bybit, UTC. Кружком отмечен максимум каждого указанного автором бара.',19)
    panels=[
        ('2026-05-26','2026-06-03','На момент разбора · 2 июня началось сильное снижение'),
        ('2026-07-29','2026-08-08','Позднее подтверждение · 2 августа и сильное снижение 4 августа'),
        ('2026-11-02','2026-11-10','Позднее подтверждение · 10 ноября')]
    for i,(start,end,title) in enumerate(panels):
        top=163+327*i
        section=[b for b in history if start<=b['open_time'][:10]<=end]
        caption(draw,57,top-52,title,22,bold=True)
        markers=[(j,b['high'],VIOLET) for j,b in enumerate(section) if b['open_time'][:10] in reply['bars']]
        assert len(markers)==(2 if i==1 else 1)
        labels=[(j,b['open_time'][8:10]+'.'+b['open_time'][5:7]) for j,b in enumerate(section)]
        panel(draw,(98,top,1222,top+206),section,levels=[(target,BLUE)],labels=labels,markers=markers,decimals=4)
    current.save(HERE/'LDO_03331_author_bars.png')


def verify_chart_prices():
    charts = read(HERE.parent/'level_checks_100plus/blue_working_levels.json')
    labels = read(HERE/'author_answers.json')
    by_source = {c['source']:c for c in charts['charts']}
    reviewed = {}
    for answer in labels:
        facts = answer['label']
        if 'price_scope' not in facts:
            continue
        sid,tf = facts['scenario_id'],facts['timeframe']
        source = f'images/{tf}_{sid}.jpg'
        chart = by_source[source]
        assert source not in reviewed and chart['scenario']==sid and chart['market']==facts['market']
        assert digest(TRAINING.parent/source)==chart['image_sha256']
        prices = facts['working_prices']
        assert prices and len(prices)==len(set(prices)) and all(p>0 for p in prices)
        record = dict(author_answer=answer['question_id'],scenario=sid,market=facts['market'],
                      timeframe=tf,image_sha256=chart['image_sha256'],prices=prices,
                      price_scope=facts['price_scope'],original_line_count=len(chart['lines']))
        if facts['price_scope']=='original_chart_line':
            assert len(chart['lines'])==len(prices)==1
            record['original_line_y']=chart['lines'][0]['y']
        else:
            assert facts['price_scope']=='revised_scenario_levels'
            record['original_line_y']=None
        reviewed[source]=record
    assert set(reviewed)==set(charts['charts_without_accepted_price_calibration'])
    save(HERE/'chart_price_review.json',dict(author_source='author_answers.json',
         author_source_sha256=digest(HERE/'author_answers.json'),charts=reviewed,
         scope='Direct author price labels. Revised scenario levels have no dated assignment '
               'to the original image lines. Use labels for evaluation, never as historical market inputs.'))


if __name__=='__main__':
    if sys.argv[1:]==['levels']:
        verify_levels()
    elif sys.argv[1:]==['chart-prices']:
        verify_chart_prices()
    elif not sys.argv[1:]:
        reviewed_btc()
    else:
        raise ValueError(sys.argv[1:])
