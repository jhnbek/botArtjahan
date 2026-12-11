"""Source-bound case312 clarification; creates new evidence only."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
C=T.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p,**extra):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),**extra)


def main():
    author_path=T/'author_h1_atr_corrections_20260928.json'
    author=json.loads(author_path.read_text(encoding='utf8'))
    instruction=next(row for row in author['instructions'] if row.get('scenario_id')==312)
    primary=ROOT/'knowledge/catalog/lectures/9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md'
    lines=primary.read_text(encoding='utf8').splitlines()
    minute_candidates=[]
    for p in ROOT.rglob('*TAO*1m*json'):
        if p.is_relative_to(OUT):continue
        data=json.loads(p.read_text(encoding='utf8'))
        identity=data.get('identity',{})
        minute_candidates.append(ref(p,identity=identity,
            overlaps_required_window=identity.get('start_ms',10**20)<1741154400000 and identity.get('end_ms_exclusive',0)>1741046400000))
    source=dict(schema='case312_author_and_primary_scope_review_v1',
        created_at_utc=datetime.now(timezone.utc).isoformat(),scenario_id=312,
        original_images=[ref(C/'images'/name,viewed_by_reviewer=True) for name in ('1D_312.jpg','1H_312.jpg')],
        original_caption=dict(authority='original_author_image_text_visually_read',
            daily_long='ПОДХОД ПН БАРОМ К УРОВНЮ',daily_short='ЗАКРЫТИЕ ЗА УРОВНЕМ',
            hourly='ТВХ: ПОСЛЕ ТОГО КАК БУДЕТ ПРОЙДЕН 1 АТР ПОД УРОВНЕМ',
            timing_arrow_is_daily_close_not_execution=True),
        saved_author_followup=ref(author_path,json_pointer='/instructions/8',
            authority='exact_saved_author_text_field_not_independently_reverified_chat_verbatim',
            instruction=instruction,general_text=author['author_general_text']),
        primary_context=ref(primary,context_read_lines=[539,607],relevant_lines=[565,571,589],
            excerpts={str(n):lines[n-1] for n in (565,571,589)},
            interpretation='The unfinished bar enters the ATR scale only after close. The lecture separately describes daily distance from the previous close; case312 explicitly measures its H1 ATR entry distance from the working level. Do not replace the latter origin with daily close.'),
        latest_formula=ref(T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt',
            context_read_lines=[1,100],relevant_lines=[6,7,8,38,40,43,60,80],
            interpretation='Latest supplied Pine defaults supersede the old report statement that only an excerpt was available. Last closed H1 author ATR is used; no TR14 fallback or trigger-hour future OHLC.'),
        earlier_status=[ref(T/'remaining_entry_audit_20261002/README.md',lines=[3,11,13],
            status='Only retrospective H1 reachability; exact minute explicitly unknown.'),
            ref(T/'main_work_resume_20261007/README.md',lines=[32,42],
            status='WAIT01:00 confirmed; synthetic threshold SHORT proved only executable branch, not actual minute.'),
            ref(T/'paranormal_range18_20261008/PN_boundary_predictions.json',
            status='Latest W only checks00:00/01:00 for312; both WAIT, does not resolve the minute.')],
        historical_context_index=dict(path=(T/'author_correction_kb_alignment_20261007/correction_context.py').relative_to(ROOT).as_posix(),
            command='correction_context.py --scenario312',
            actual_result='ValueError: stale_correction_source: knowledge_bot/scenario_entry_execution.py',
            resolution='Read A10 correction group, actual saved author file and primary source directly. Historical index/code bindings not rewritten.'),
        old_M1_caches=minute_candidates,
        old_M1_window_available=any(row['overlaps_required_window'] for row in minute_candidates),
        new_M1_download=ref(OUT/'minute_history.json',
            source='Bybit public GET /v5/market/kline',symbol='TAOUSDT',category='linear',
            start_ms=1741046400000,end_ms_exclusive=1741154400000,bars=1800,
            ordinary_attempt='WinError10013 permission denied; approved read-only network retry succeeded',
            prior_artifacts_rewritten=False),
        no_new_author_rule_or_runtime_changes=True,no_teacher_label_changes=True,
        scope='Resolve previously missing actual-minute evidence for existing entry rule; no level work,260 or adhesion work.',
        remaining_limitations=['Original chart has no exact execution arrow or tick timestamp. New M1 replay establishes observed quote time, not the author actual fill.',
            'Retrospective M1 low can identify a minute interval that reached the threshold but is never an earlier live quote input.',
            'This previously observed test scenario is diagnostic, not fresh independent quality or profitability evaluation.',
            'Original D1 caption names a PN approach. Current global range1.8 authorATR classifies the signal D1 non-PN (range63.27/ATR43.174=1.4655); this task does not force a new vote or override the later global definition.'])
    with (OUT/'source_review.json').open('x',encoding='utf8') as f:
        json.dump(source,f,ensure_ascii=False,indent=2);f.write('\n')
    print(sha(OUT/'source_review.json'))


if __name__=='__main__':main()
