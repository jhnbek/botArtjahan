"""Apply the fixed comparisons to five additional markets on the same historical morning."""
from pathlib import Path
import sys
from frames import DAY, HERE, TRAINING, date_of, discover_author_daily_levels, prepare, read, save
from price_check import run as compare_prices
from coverage_check import run as check_coverage

OUT=HERE/'transfer'
SYMBOLS=('BNBUSDT','LTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT')
END='2024-10-30'


def compute(symbol):
    source=TRAINING/f'bybit_history/bybit_linear_{symbol}_1d_1704067200000_1790467200000.json'
    bars=[b for b in read(source)['bars'] if '2024-01-01' <= b['open_time'][:10] < END]
    assert date_of(bars[-1]['open_time_ms']+DAY)==END and len(bars)==303
    snap=discover_author_daily_levels(bars,bars[-1]['open_time_ms']+DAY)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars)
    frame=prepare(symbol,source,bars,snap['selection_audit'])
    frame.update(symbol=symbol,history_ref=source.relative_to(TRAINING).as_posix())
    save(OUT/(symbol+'.json'),frame)
    print(symbol,len(frame['rows']),flush=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=='evaluate':
        frames=[read(OUT/(symbol+'.json')) for symbol in SYMBOLS]
        compare_prices(frames,OUT,check_labels=False)
        check_coverage(frames,OUT)
    else:
        for symbol in sys.argv[1:]:
            if symbol not in SYMBOLS:
                raise ValueError(symbol)
            compute(symbol)
