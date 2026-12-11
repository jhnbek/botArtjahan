"""Transactional research-signal memory; never an order, fill or position ledger.

``process`` persists consume_once's decision and memory BEFORE returning it.
The caller supplies a stable event ID distinguishing observations such as an
M1 close and the next M1 open, even at the same timestamp. An identical retry
never emits again; conflicting content under that ID is rejected. A strategy
ID must identify the caller's rule/model/policy version and intended stream.

SQLite transactions prevent a partial event/memory update and serialize writers.
A crash after commit but before return can lose the caller's notification:
read_event exposes the committed receipt for audit, not a new emission. This
is NOT exchange exactly-once delivery. Deleting/restoring an old database can
lose deduplication history; missing/corrupt journals are never silently reset.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3

from .scenario_entry_execution import SCHEMA as DECISION_SCHEMA, consume_once


JOURNAL_SCHEMA = "research_signal_journal_v1"
STREAM_SCHEMA = "research_signal_stream_v1"
VERSION = 1
APPLICATION_ID = 0x53474E4C
_EMPTY_MEMORY = dict(last_observed_at_ms=None, emitted_cycles=[])
_TABLES = (
    "CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "CREATE TABLE streams (stream_key TEXT PRIMARY KEY, identity_json TEXT NOT NULL, "
    "memory_json TEXT NOT NULL, memory_sha256 TEXT NOT NULL, last_sequence INTEGER)",
    "CREATE TABLE events (sequence INTEGER PRIMARY KEY AUTOINCREMENT, "
    "stream_key TEXT NOT NULL REFERENCES streams(stream_key), event_id TEXT NOT NULL, "
    "input_json TEXT NOT NULL, input_sha256 TEXT NOT NULL, result_json TEXT NOT NULL, "
    "result_sha256 TEXT NOT NULL, observed_at_ms INTEGER NOT NULL, "
    "setup_cycle TEXT NOT NULL, signal_recorded INTEGER NOT NULL CHECK(signal_recorded IN (0,1)), "
    "UNIQUE(stream_key,event_id))",
    "CREATE UNIQUE INDEX one_signal_per_cycle ON events(stream_key,setup_cycle) WHERE signal_recorded=1",
)


class JournalError(RuntimeError):
    """Journal storage or integrity failure; no automatic reset is allowed."""


class JournalCorruptionError(JournalError):
    pass


class JournalConflictError(ValueError):
    """An event/cycle identity was reused with incompatible content."""


def _text(value, name):
    if (not isinstance(value, str) or not value.strip() or value != value.strip()
            or any(ord(c) < 32 for c in value)):
        raise ValueError("invalid_signal_journal_" + name)
    return value


def _json(value):
    # JSON coerces non-string object keys silently; reject that ambiguity.
    def check(v):
        if isinstance(v, dict):
            if not all(isinstance(k, str) for k in v):
                raise ValueError("signal_journal_requires_string_JSON_keys")
            for item in v.values():
                check(item)
        elif isinstance(v, (list, tuple)):
            for item in v:
                check(item)
    check(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _sha(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def _decode(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate_JSON_key")
            result[key] = value
        return result
    value = json.loads(text, object_pairs_hook=pairs,
                       parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite_JSON")))
    if _json(value) != text:
        raise ValueError("noncanonical_journal_JSON")
    return value


def make_signal_stream(*, venue, market_symbol, market_category, level, strategy_id):
    """Stable identity; LONG/SHORT remain separate opaque setup_cycle values."""
    if (type(level) not in (int, float) or not math.isfinite(level) or level <= 0):
        raise ValueError("invalid_signal_journal_level")
    return dict(schema=STREAM_SCHEMA, venue=_text(venue, "venue"),
        market_symbol=_text(market_symbol, "market_symbol"),
        market_category=_text(market_category, "market_category"),
        level_hex=float(level).hex(), strategy_id=_text(strategy_id, "strategy_id"))


def _stream(stream):
    if not isinstance(stream, dict) or set(stream) != {
            "schema", "venue", "market_symbol", "market_category", "level_hex", "strategy_id"}:
        raise ValueError("invalid_signal_journal_stream_schema")
    if stream["schema"] != STREAM_SCHEMA or not isinstance(stream["level_hex"], str):
        raise ValueError("invalid_signal_journal_stream_version")
    expected = make_signal_stream(venue=stream["venue"], market_symbol=stream["market_symbol"],
        market_category=stream["market_category"], level=float.fromhex(stream["level_hex"]),
        strategy_id=stream["strategy_id"])
    if expected != stream:
        raise ValueError("noncanonical_signal_journal_stream")
    encoded = _json(stream)
    return _sha(encoded), encoded


def _decision(decision):
    if (not isinstance(decision, dict) or decision.get("schema") != DECISION_SCHEMA
            or decision.get("automatic_order_execution_allowed") is not False
            or type(decision.get("execution_signal")) is not bool
            or type(decision.get("observed_at_ms")) is not int
            or not 0 <= decision["observed_at_ms"] <= 2**63-1
            or decision.get("action") not in ("wait", "long", "short")
            or (decision["execution_signal"] != (decision["action"] != "wait"))
            or decision.get("fill_confirmed", False) is not False
            or "signal_journal" in decision):
        raise ValueError("invalid_signal_journal_decision")
    _text(decision.get("setup_cycle"), "setup_cycle")
    # Freeze a canonical JSON copy; a caller cannot mutate a persisted request.
    encoded = _json(decision)
    return _decode(encoded), encoded


def _memory(text, digest):
    if _sha(text) != digest:
        raise ValueError("memory_digest_mismatch")
    value = _decode(text)
    if (not isinstance(value, dict) or set(value) != set(_EMPTY_MEMORY)
            or (value["last_observed_at_ms"] is not None
                and (type(value["last_observed_at_ms"]) is not int or value["last_observed_at_ms"] < 0))
            or not isinstance(value["emitted_cycles"], list)
            or not all(isinstance(x, str) and x for x in value["emitted_cycles"])
            or len(set(value["emitted_cycles"])) != len(value["emitted_cycles"])):
        raise ValueError("invalid_journal_consume_once_memory")
    return value


def _event(row):
    if _sha(row["input_json"]) != row["input_sha256"] or _sha(row["result_json"]) != row["result_sha256"]:
        raise ValueError("event_digest_mismatch")
    request, _ = _decision(_decode(row["input_json"]))
    result = _decode(row["result_json"])
    if (not isinstance(result, dict)
            or row["observed_at_ms"] != request["observed_at_ms"]
            or row["setup_cycle"] != request["setup_cycle"]
            or result.get("execution_signal") is not bool(row["signal_recorded"])
            or result.get("fill_confirmed") is not False):
        raise ValueError("event_columns_mismatch")
    _text(row["event_id"], "event_id")
    return request, result


def _persist_memory(connection, stream_key, memory, sequence):
    encoded = _json(memory)
    connection.execute("UPDATE streams SET memory_json=?,memory_sha256=?,last_sequence=? WHERE stream_key=?",
                       (encoded, _sha(encoded), sequence, stream_key))


class SignalJournal:
    """Existing local SQLite journal. Creation is an explicit separate action.

    Instances keep no open connection and may be used from separate threads
    or processes. Writers reload current memory inside the write transaction.
    Use a local filesystem with SQLite locking, not a cloud-sync/network file.
    Payload SHA256 detects accidental mismatch; it is not tamper authentication.
    Access validates the stream's complete saved history. This deliberately
    favors fail-closed research replay over high-throughput live processing.
    """
    def __init__(self, path):
        self.path = Path(path).resolve()
        if not self.path.is_file():
            raise FileNotFoundError("signal_journal_missing_create_explicitly")
        try:
            with self._transaction(write=False) as connection:
                self._validate(connection)
        except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
            raise JournalCorruptionError("invalid_signal_journal: " + str(exc)) from exc

    @classmethod
    def create(cls, path):
        """Create exclusively; never overwrite an existing or corrupt journal."""
        path = Path(path).resolve()
        # O_EXCL closes the race between checking a filename and creating it.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        connection = None
        try:
            connection = sqlite3.connect(path.as_uri()+"?mode=rw", uri=True, isolation_level=None)
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN EXCLUSIVE")
            for statement in _TABLES:
                connection.execute(statement)
            connection.execute("INSERT INTO metadata VALUES('schema',?)", (JOURNAL_SCHEMA,))
            connection.execute("INSERT INTO metadata VALUES('version',?)", (str(VERSION),))
            connection.execute(f"PRAGMA application_id={APPLICATION_ID}")
            connection.execute(f"PRAGMA user_version={VERSION}")
            connection.commit()
        except Exception:
            if connection is not None:
                connection.rollback()
            # Keep failed initializations for inspection; never silently reset.
            raise
        finally:
            if connection is not None:
                connection.close()
        return cls(path)

    @contextmanager
    def _transaction(self, *, write):
        connection = None
        try:
            connection = sqlite3.connect(self.path.as_uri()+"?mode=rw", uri=True,
                                         isolation_level=None, timeout=10)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            connection.commit()
        except Exception:
            if connection is not None:
                connection.rollback()
            raise
        finally:
            if connection is not None:
                connection.close()

    def _validate_header(self, connection):
        if (connection.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID
                or connection.execute("PRAGMA user_version").fetchone()[0] != VERSION
                or dict(connection.execute("SELECT key,value FROM metadata")) !=
                   dict(schema=JOURNAL_SCHEMA, version=str(VERSION))):
            raise ValueError("journal_version_mismatch")
        actual_schema = {r[0] for r in connection.execute(
            "SELECT sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'") if r[0] is not None}
        if actual_schema != set(_TABLES):
            raise ValueError("journal_database_schema_mismatch")

    def _validate_stream(self, connection, stream):
        identity = _decode(stream["identity_json"])
        if _stream(identity)[0] != stream["stream_key"]:
            raise ValueError("stream_identity_mismatch")
        memory = deepcopy(_EMPTY_MEMORY)
        cycle_sides = {}
        last_sequence = None
        for row in connection.execute("SELECT * FROM events WHERE stream_key=? ORDER BY sequence",
                                       (stream["stream_key"],)):
            request, recorded = _event(row)
            if request["execution_signal"]:
                old_side = cycle_sides.get(request["setup_cycle"])
                if old_side is not None and old_side != request["action"]:
                    raise ValueError("cycle_direction_mismatch")
                cycle_sides[request["setup_cycle"]] = request["action"]
            expected, memory = consume_once(request, memory)
            if expected != recorded:
                raise ValueError("recorded_decision_does_not_match_consume_once")
            last_sequence = row["sequence"]
        if (memory != _memory(stream["memory_json"], stream["memory_sha256"])
                or last_sequence != stream["last_sequence"]):
            raise ValueError("journal_memory_event_history_mismatch")
        return memory

    def _validate(self, connection):
        self._validate_header(connection)
        if (connection.execute("PRAGMA quick_check").fetchall()[0][0] != "ok"
                or connection.execute("PRAGMA foreign_key_check").fetchone() is not None):
            raise ValueError("journal_integrity_check_failed")
        for stream in connection.execute("SELECT * FROM streams"):
            self._validate_stream(connection, stream)

    def _load_memory(self, connection, key, identity):
        try:
            self._validate_header(connection)
            row = connection.execute("SELECT * FROM streams WHERE stream_key=?", (key,)).fetchone()
            if row is None:
                if connection.execute("SELECT 1 FROM events WHERE stream_key=? LIMIT 1", (key,)).fetchone():
                    raise ValueError("orphaned_stream_events")
                return deepcopy(_EMPTY_MEMORY)
            if row["identity_json"] != identity:
                raise ValueError("signal_stream_identity_mismatch")
            return self._validate_stream(connection, row)
        except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
            raise JournalCorruptionError("invalid_signal_stream_memory: " + str(exc)) from exc

    @staticmethod
    def _metadata(key, event_id, sequence, digest, *, replayed, recorded):
        return dict(schema=JOURNAL_SCHEMA, stream_key=key, event_id=event_id,
            receipt_sequence=sequence, input_sha256=digest, event_replayed=replayed,
            new_signal_recorded=recorded, memory_committed_before_return=True,
            research_signal_only=True, fill_confirmed=False,
            order_or_position_created=False, exchange_exactly_once_guaranteed=False)

    def process(self, stream, event_id, decision):
        """Return consume_once's flat decision plus ``signal_journal`` metadata.

        Exact committed events may be replayed even after newer timestamps.
        A genuinely new out-of-order event is rejected by consume_once. The
        identity is supplied by the caller, never guessed from a timestamp.
        """
        key, identity = _stream(stream)
        _text(event_id, "event_id")
        request, encoded = _decision(decision)
        digest = _sha(encoded)
        with self._transaction(write=True) as connection:
            memory = self._load_memory(connection, key, identity)
            previous = connection.execute("SELECT * FROM events WHERE stream_key=? AND event_id=?",
                                          (key, event_id)).fetchone()
            if previous is not None:
                if previous["input_sha256"] != digest or previous["input_json"] != encoded:
                    raise JournalConflictError("committed_event_id_has_different_content")
                try:
                    _, result = _event(previous)
                except (ValueError, KeyError, TypeError) as exc:
                    raise JournalCorruptionError("invalid_committed_signal_event") from exc
                if request["execution_signal"]:
                    result.update(action="wait", predicts_entry=False, execution_signal=False,
                                  duplicate_signal_suppressed=True, reason="setup_signal_already_emitted")
                metadata = self._metadata(key, event_id, previous["sequence"], digest,
                                          replayed=True, recorded=False)
            else:
                if request["execution_signal"]:
                    existing = connection.execute("SELECT result_json,result_sha256 FROM events "
                        "WHERE stream_key=? AND setup_cycle=? AND signal_recorded=1",
                        (key, request["setup_cycle"])).fetchone()
                    if existing is not None:
                        if _sha(existing[0]) != existing[1]:
                            raise JournalCorruptionError("recorded_cycle_digest_mismatch")
                        if _decode(existing[0])["action"] != request["action"]:
                            raise JournalConflictError("setup_cycle_reused_for_opposite_direction")
                result, updated = consume_once(request, memory)
                empty = _json(_EMPTY_MEMORY)
                connection.execute("INSERT OR IGNORE INTO streams VALUES(?,?,?,?,NULL)",
                                   (key, identity, empty, _sha(empty)))
                recorded = _json(result)
                cursor = connection.execute("INSERT INTO events(stream_key,event_id,input_json,input_sha256,"
                    "result_json,result_sha256,observed_at_ms,setup_cycle,signal_recorded) VALUES(?,?,?,?,?,?,?,?,?)",
                    (key, event_id, encoded, digest, recorded, _sha(recorded), request["observed_at_ms"],
                     request["setup_cycle"], int(result["execution_signal"])))
                _persist_memory(connection, key, updated, cursor.lastrowid)
                metadata = self._metadata(key, event_id, cursor.lastrowid, digest,
                                          replayed=False, recorded=result["execution_signal"])
        # The transaction has committed before a new signal can leave this API.
        return {**result, "signal_journal": metadata}

    def read_memory(self, stream):
        key, identity = _stream(stream)
        with self._transaction(write=False) as connection:
            return self._load_memory(connection, key, identity)

    def read_event(self, stream, event_id):
        """Audit receipt only; retrieving it never emits or acknowledges a fill."""
        key, identity = _stream(stream)
        _text(event_id, "event_id")
        with self._transaction(write=False) as connection:
            self._load_memory(connection, key, identity)
            row = connection.execute("SELECT * FROM events WHERE stream_key=? AND event_id=?",
                                     (key, event_id)).fetchone()
            if row is None:
                return None
            try:
                _, recorded = _event(row)
            except (ValueError, KeyError, TypeError) as exc:
                raise JournalCorruptionError("invalid_audit_signal_event") from exc
            return dict(schema=JOURNAL_SCHEMA, stream=deepcopy(stream), event_id=event_id,
                receipt_sequence=row["sequence"], input_sha256=row["input_sha256"],
                recorded_decision=recorded, originally_recorded_signal=bool(row["signal_recorded"]),
                audit_only=True, new_signal_emitted=False, fill_confirmed=False,
                order_or_position_created=False)
