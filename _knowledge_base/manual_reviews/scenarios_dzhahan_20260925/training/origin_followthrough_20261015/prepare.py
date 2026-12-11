"""Bind new author context and unchanged BTC history before feature work."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,shutil

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'local_chop_neighbor_20261015';Q=T/'level_chop_context_20261014'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    p=OUT/name
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']})
    quote=('объясняю: 19 мая бар не берется ,т.к. после него следует перехай (следующий бар закрывается выше  и хвост также выше). '
        'Это обычный бар, от которого не было сильной реакции т.д.\n\n'
        'Мой бар от 29 августа - развернул движение в другую сторону, следующий юар 30 августа не смог обновить лои '
        'и ушел в откат (лонг) и цена вернулась к уровню лишь 10 октября')
    write('author_instruction.json',dict(source_kind='direct_user_message_normalized_whitespace',exact_text=quote,
        recorded_utc=datetime.now(timezone.utc).isoformat(),symbol='BTCUSDT',year=2025,
        existing_pair='P107_MAY19',preferred_price=107432.6,disfavored_price=107134.3,
        preserved_rule='Meaningful own reversal differs from an ordinary bar inside continued movement.',
        interpretation_limits=['May20 closes above May19 close, but below the quoted May19 high.',
            'Do not overwrite own PN classification merely because the author calls the bar ordinary in movement role.',
            'August30 wick actually extends below August29; interpretation requested, not silently changed.',
            'August30/September1 contacts precede October10; possible formation-versus-later-return distinction is pending.']))
    source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(source)['bars'];stamp=lambda b:datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()
    by_date={stamp(b):b for b in raw}
    dates=['2025-05-18','2025-05-19','2025-05-20','2025-05-21','2025-08-28','2025-08-29','2025-08-30','2025-08-31','2025-09-01','2025-09-02','2025-09-11','2025-09-25','2025-10-10']
    price=107432.6
    write('OHLC_audit.json',dict(source=dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source)),
        time_zone='UTC',bars=[dict(date=d,**by_date[d]) for d in dates],
        level_contacts=[dict(date=d,**{k:b[k] for k in ['open','high','low','close']},
            low_below_level_percent=(price-b['low'])/price*100)
            for d,b in by_date.items() if '2025-08-30'<=d<='2025-10-10' and b['low']<=price<=b['high']],
        OHLC_modified=False,author_level_anchor_changed=False))
    contexts=[]
    for name,start,end in [
        ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,679),
        ('06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',455,493)]:
        path=ROOT/'knowledge/catalog/lectures'/name
        contexts.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),line_start=start,line_end=end,
            excerpt='\n'.join(path.read_text('utf8').splitlines()[start-1:end])))
    write('primary_contexts.json',contexts)
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [source,BASE/'snapshot.json',BASE/'preselection.json',BASE/'source_preferences_v8.json',
         T/'author_origin_stop_20261014/own_stop_feature.py',BASE/'P107_continuation_review.json']})
    print('Author clarification, exact OHLC, primary KB and protected checkpoints saved.')
if __name__=='__main__':main()
