"""Load a verified historical catalog for display; no discovery or order calls."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from math import isfinite
from pathlib import Path

DAY = 86_400_000
ROOT = Path(__file__).resolve().parents[1]
TRAINING_REL = Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')


def _read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def _inside(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError('Недопустимый путь сохранённого каталога.')
    path = (root / relative).resolve()
    if not path.is_relative_to((root / TRAINING_REL).resolve()):
        raise ValueError('Каталог должен находиться в папке обучения.')
    return path


def _bound_json(root, binding):
    path = _inside(root, binding['path'])
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != binding['sha256']:
        raise ValueError('Сохранённые данные изменились. Обновите проверенный расчёт каталога.')
    return json.loads(data.decode('utf-8-sig'))


def utc_label(value, date_only=False):
    return datetime.fromtimestamp(value / 1000, timezone.utc).strftime(
        '%d.%m.%Y' if date_only else '%d.%m.%Y %H:%M UTC')


def _number(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def _contact_matches(contact, bars):
    if not isinstance(contact, dict):
        return False
    i = contact.get('index')
    if type(i) is not int or not 0 <= i < len(bars) or contact.get('kind') not in ('H', 'L'):
        return False
    try:
        stamp = datetime.fromisoformat(contact['time'].replace('Z', '+00:00'))
    except (KeyError, AttributeError, TypeError, ValueError):
        return False
    if stamp.tzinfo is None:
        return False
    return (int(stamp.timestamp() * 1000) == bars[i]['open_time_ms']
            and contact.get('price') == bars[i]['high' if contact['kind'] == 'H' else 'low'])


def load_catalog_review(*, root=ROOT, manifest_path=None):
    """Return display rows and their historical readiness, never a strategy input."""
    from catalog_readiness import classify_catalog_entry_readiness, PN_HELD_SCHEMA
    root = Path(root).resolve()
    if manifest_path is None:
        state = _read(root / TRAINING_REL / 'TRAINING_STATE.json')
        value = state.get('current_level_catalog_display_manifest')
        if not value:
            raise ValueError('Проверенный каталог для просмотра ещё не сохранён.')
        manifest_path = _inside(root, (TRAINING_REL / value).as_posix())
    else:
        manifest_path = Path(manifest_path).resolve()
        if not manifest_path.is_relative_to((root / TRAINING_REL).resolve()):
            raise ValueError('Манифест находится вне папки обучения.')
    manifest = _read(manifest_path)
    if manifest.get('schema') != 'saved_formation_catalog_display_v1':
        raise ValueError('Неизвестный формат каталога.')
    snapshot = _bound_json(root, manifest['snapshot'])
    market = _bound_json(root, manifest['market'])
    scope = manifest['scope']
    if (scope != market['scope'] or scope.get('interval') != '1d'
            or scope.get('candle_timezone') != 'UTC'
            or any(not scope.get(k) for k in ('exchange', 'market', 'symbol'))):
        raise ValueError('Инструмент или таймфрейм не соответствует сохранённой истории.')
    as_of = snapshot.get('as_of_ms')
    if type(as_of) is not int or as_of != manifest['as_of_ms']:
        raise ValueError('Дата каталога не соответствует расчёту.')
    bars = []
    for bar in market['bars']:
        opening = bar.get('open_time_ms')
        if type(opening) is not int or opening < 0 or opening % DAY:
            raise ValueError('Некорректная дата дневного бара.')
        if opening + DAY > as_of:
            continue
        o, h, low, c = (bar.get(k) for k in ('open', 'high', 'low', 'close'))
        if not all(_number(v) for v in (o, h, low, c)) or h < max(o, c) or low > min(o, c):
            raise ValueError('Некорректные цены дневного бара.')
        if bars and opening != bars[-1]['open_time_ms'] + DAY:
            raise ValueError('Нарушена последовательность дневных баров.')
        bars.append(deepcopy(bar))
    if not bars or len(bars) != snapshot['closed_D1_count'] or bars[-1]['open_time_ms'] != snapshot['last_closed_D1_open']:
        raise ValueError('История не соответствует снимку каталога.')
    catalog = snapshot.get('formation_catalog', {})
    if (catalog.get('schema') != 'formation_catalog_v1' or catalog.get('data_only') is not True
            or catalog.get('reference_only') is not True or catalog.get('automatic_orders_allowed') is not False
            or catalog.get('index_coordinates') != 'original_supplied_bar_sequence'):
        raise ValueError('Снимок не является каталогом для просмотра.')
    audit = {(r['price'], r['bsu_index']): r for r in snapshot['selection_audit']}
    rows = []
    for record in catalog['native_working_records']:
        i, price = record['bsu_index'], record['price']
        native = audit.get((price, i), {})
        kind = record['kind']
        if kind is None and type(i) is int and 0 <= i < len(bars):
            # Old native records may omit the wick kind. Resolve only an exact,
            # unique OHLC match for display, preserving the source record.
            kinds = [k for k, field in (('H', 'high'), ('L', 'low')) if bars[i][field] == price]
            kind = kinds[0] if len(kinds) == 1 else None
        if (native.get('decision') != 'kept' or native.get('bsu_time') != record.get('bsu_time')
                or not _contact_matches(dict(index=i, kind=kind, price=price,
                                             time=record['bsu_time']), bars)):
            raise ValueError('Рабочая линия не соответствует проверенному отбору.')
        rows.append(dict(price=price, group='working', group_label='Рабочий набор',
            origin_index=i, contacts=[dict(index=i, kind=kind, price=price,
                label='Опора рабочего уровня')], known_at_ms=None,
            readiness=classify_catalog_entry_readiness(snapshot, record, as_of_ms=as_of)))
    for record in catalog['proved_formation_records']:
        proof = record['certificate']
        endpoint = proof['technical_price_endpoint']
        contacts = proof['ordinary_contacts']
        if (not _contact_matches(endpoint, bars) or record['price'] != endpoint['price']
                or not contacts or not all(_contact_matches(c, bars) for c in contacts)):
            raise ValueError('Касания группы не соответствуют биржевой истории.')
        if proof.get('schema') == PN_HELD_SCHEMA:
            # The new certificate retains its foreign PN owner separately.
            # Check those saved identities too; this does not rerun or promote
            # the owner's formation, score or trading status.
            owners = proof.get('foreign_context_evidence')
            if not isinstance(owners, list) or not owners:
                raise ValueError('Не сохранены источники контекста группы.')
            for owner in owners:
                if not isinstance(owner, dict) or not _contact_matches(dict(
                        index=owner.get('origin_index'), kind=owner.get('origin_kind'),
                        price=owner.get('origin_price'), time=owner.get('origin_time')), bars):
                    raise ValueError('Опора контекста группы не соответствует истории.')
                contacts_owned = owner.get('suppressed_contacts')
                if not isinstance(contacts_owned, list) or not contacts_owned or not all(
                        _contact_matches(c, bars) for c in contacts_owned):
                    raise ValueError('Связанные касания группы не соответствуют истории.')
        readiness = classify_catalog_entry_readiness(snapshot, record, as_of_ms=as_of)
        rows.append(dict(price=record['price'], group='formation', group_label='Подтверждённая группа',
            origin_index=endpoint['index'],
            contacts=[dict(index=c['index'], kind=c['kind'], price=c['price'],
                label='Касание группы') for c in contacts], known_at_ms=proof['known_at_ms'],
            readiness=readiness))
    if any(r['readiness']['entry_allowed'] is not False for r in rows):
        raise ValueError('Просмотр каталога не может разрешать входы.')
    if any(r['readiness']['status'] in ('unknown_invalid_evidence', 'blocked_future_evidence',
                                       'unknown_stale_snapshot') for r in rows):
        raise ValueError('Нельзя подтвердить основания или дату доступности каталога.')
    rows.sort(key=lambda r: r['price'])
    return dict(schema='catalog_review_display_v1', scope=deepcopy(scope), as_of_ms=as_of,
        as_of_label=utc_label(as_of), bars=bars, rows=rows,
        historical_review=True, entry_allowed=False, automatic_orders_allowed=False,
        partial_catalog=catalog['partial_coverage'],
        pending_candidate_count=len(catalog['pending_candidates']),
        provenance=dict(manifest=str(manifest_path), snapshot=deepcopy(manifest['snapshot']),
                        market=deepcopy(manifest['market'])))
