"""Research-only PN-edge origins with independently prefix-verified contacts.

No price, date, author review, or desired output enters detection. This is a
local geometric subset, NOT an origin selector ready for global exclusions:
whether the PN candle itself is a sweep of another older level is unresolved.
Neither ranking nor historical_protection is invoked by this module.

The frozen level_profile supplies contact-time proposals only. Every accepted
contact is re-read on its own closed prefix; aggregate strong/qualified_index
and later reaction quality never authorize or backdate a foundation. Proposals
are not an exhaustive streaming search, so earliest availability is not claimed.
"""
from copy import deepcopy
from datetime import datetime, timezone
import importlib
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
FROZEN = HERE/'candidate'
sys.path.insert(0, str(ROOT)) if str(ROOT) not in sys.path else None


def _load(name, path, package=False):
    if name in sys.modules:
        module = sys.modules[name]
        if Path(module.__file__).resolve() != path.resolve():
            raise RuntimeError('module_path_collision')
        return module
    spec = importlib.util.spec_from_file_location(name, path,
        submodule_search_locations=[str(path.parent)] if package else None)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_load('_chop_PN_geometry', FROZEN/'__init__.py', package=True)
geometry = importlib.import_module('_chop_PN_geometry.engine.level_structure')
pn = importlib.import_module('_chop_PN_geometry.pn')
Bar = importlib.import_module('_chop_PN_geometry.engine.scn002_strict_kb_backtest').Bar
historical_protection = _load('_chop_PN_scanner',
    HERE/'historical_protection.py')
DAY = 86400000


def _time(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()


def _ordinary_events(profile, origin_index, length):
    events = profile['events']
    forbidden = {i for e in events if e.get('entry_context_only') or e.get('role') == 'chop'
                 for i in e.get('indices', [e['index']])}
    for event in events:
        i, known = event.get('index'), event.get('known_index')
        if (type(i) is int and type(known) is int and origin_index < i <= known < length
                and i not in forbidden and event.get('confirms_level') is True
                and not event.get('entry_context_only')
                and event.get('role') in ('touch', 'near_touch')
                and event.get('kind') in ('H', 'L')):
            yield event


def _verify_proposal(bars, atrs, origin_index, kind, price, proposal, params):
    known = max(origin_index, proposal['known_index'])
    replays = []
    while True:
        prefix = bars[:known+1]
        profile = geometry.level_profile(prefix, price, origin_index, kind, params, atrs[:known+1])
        replays.append(dict(closed_count=len(prefix), cutoff_ms=prefix[-1].open_time+DAY,
                            contact_found=False))
        # The PN edge itself is a basis, but must not be entry context relative
        # to this line. An ordinary contact cannot qualify its own origin bar.
        forbidden = {i for e in profile['events']
                     if e.get('entry_context_only') or e.get('role') == 'chop'
                     for i in e.get('indices', [e['index']])}
        if origin_index in forbidden:
            return None, 'origin_is_entry_context_relative_to_own_line', replays
        matching = [e for e in _ordinary_events(profile, origin_index, len(prefix))
                    if (e['index'], e['kind']) == (proposal['index'], proposal['kind'])]
        replays[-1]['contact_found'] = bool(matching)
        if not matching:
            return None, 'contact_not_confirmed_in_its_proposed_closed_prefix', replays
        contact = min(matching, key=lambda e: e['known_index'])
        ready = max(origin_index, contact['known_index'])
        if ready < known:
            # Recheck any earlier claim on that earlier prefix as well.
            known = ready
            continue
        assert ready == known
        witness = {k: deepcopy(contact[k]) for k in (
            'index', 'kind', 'price', 'role', 'known_index', 'contact_rule', 'gap_atr',
            'atr', 'distance_limit_atr', 'distance_limit_price_fraction') if k in contact}
        witness.update(known_at_ms=bars[known].open_time+DAY,
                       time=_time(bars[contact['index']].open_time),
                       ordinary_means_non_LP_not_necessarily_non_PN=True,
                       reaction_required_by_contact_geometry=contact['contact_rule'] != 'close_wick')
        return witness, None, replays


def discover_confirmed_PN_origins(bars, *, as_of_ms):
    """Discover a provisional PN+non-LP-contact subset on explicit closed D1.

The caller owns the history window; all supplied closed bars are used, with
ten prior bars needed for ATR. There is no hidden calendar slicing or fallback.
Future OHLC is ignored before validation. Returned origin coordinates remain
those of the supplied closed history and include actual wick prices.
"""
    if type(as_of_ms) is not int or as_of_ms < DAY:
        raise ValueError('explicit_D1_as_of_ms_required')
    closed_input = historical_protection._closed_prefix(bars, as_of_ms, DAY)
    get = historical_protection._get
    closed = [Bar(get(b, 'open_time'), *(get(b, key) for key in ('open', 'high', 'low', 'close')), 0.)
              for b in closed_input]
    if any(b.open_time % DAY for b in closed):
        raise ValueError('D1_requires_UTC_day_open')
    params = geometry.StructureParams()
    observations = [pn.paranormal_observation(closed, i, interval_ms=DAY)
                    for i in range(len(closed))]
    atrs = [o['scale']['value'] for o in observations]
    origins, pending, candidates, unknown, rejected_proposals = [], [], [], [], []
    profile_calls = 0
    for i, bar in enumerate(closed):
        observation = observations[i]
        if observation['confirmed'] is None:
            unknown.append(dict(index=i, reason=observation['scale'].get('reason')))
            continue
        if not observation['confirmed']:
            continue
        for kind, price in [('H', bar.high), ('L', bar.low)]:
            candidate = dict(index=i, kind=kind, price=price, time=_time(bar.open_time),
                             PN_known_at_ms=bar.open_time+DAY, PN=observation)
            candidates.append(candidate)
            profile = geometry.level_profile(closed, price, i, kind, params, atrs)
            profile_calls += 1
            proposals = sorted(_ordinary_events(profile, i, len(closed)),
                               key=lambda e: (e['known_index'], e['index'], e['kind']))
            accepted = None
            for proposal in proposals:
                witness, reason, checks = _verify_proposal(closed, atrs, i, kind, price, proposal, params)
                profile_calls += len(checks)
                if witness is None:
                    rejected_proposals.append(dict(origin_index=i, origin_kind=kind, price=price,
                        contact_index=proposal['index'], reason=reason, prefix_checks=checks))
                    continue
                known = max(i, witness['known_index'])
                accepted = dict(**candidate, known_index=known,
                    known_at_ms=closed[known].open_time+DAY,
                    evidence=dict(basis='PN_edge_with_independent_ordinary_contact',
                        confirmation=witness, prefix_checks=checks,
                        qualified_index_from_full_profile_used=False,
                        future_aggregate_strength_used=False, own_reaction_required=False,
                        own_reaction_fabricated=False, LP_positive_strength_contribution=False),
                    independently_verified_local_geometry=True,
                    provisional_for_historical_protection=True,
                    eligible_for_global_origin_exclusion=False,
                    unresolved_scope=['PN_bar_may_itself_sweep_another_earlier_boundary',
                                      'global_origin_lifecycle_and_competing_boundaries_not_resolved'],
                    earliest_availability_claimed=False)
                break
            if accepted:
                origins.append(accepted)
            else:
                pending.append(dict(**candidate, reason='no_independent_prefix_verified_contact_in_proposal_subset',
                                    not_a_negative_author_label=True))
    return dict(schema='research_provisional_PN_ordinary_origins_v1', as_of_ms=as_of_ms,
        closed_count=len(closed), last_closed_open_ms=closed[-1].open_time if closed else None,
        history_window='all_supplied_closed_D1_no_calendar_slicing',
        PN_candidates=candidates, origins=origins, pending_candidates=pending,
        diagnostics=dict(unknown_PN_prefix=unknown, rejected_contact_proposals=rejected_proposals,
            profile_calls=profile_calls, candidate_known_times_are_proposals_only=True,
            fresh_prefix_validation=True, no_exhaustive_earliest_search=True,
            no_author_inputs=True, no_selection_or_ranking=True,
            no_automatic_historical_protection_connection=True,
            no_legacy_ATR_fallback=True, ordinary_contact_thresholds_inherited_unchanged=True),
        ready_for_global_exclusion=False, production_promoted=False)
