"""Research-only origin contact contract with separate formation/score clocks.

The caller proves the boundary on a fresh prefix BEFORE the origin bar, then
revalidates that certificate and compares independent own strength AFTER the
origin closes. This module never discovers a boundary, changes a contact role,
or reconstructs PN guards. Passing this contract is not exclusive causality.
"""
from copy import deepcopy
from math import isfinite

DAY = 86400000


def eligible_origin_contact(event, context, subject_origin_index, count):
    index = event.get('index')
    return (type(subject_origin_index) is int and type(index) is int
            and 0 <= subject_origin_index == index < count - 1
            and event.get('kind') in ('H', 'L')
            and event.get('role') in ('touch', 'near_touch')
            and event.get('contact_rule') == 'close_wick'
            and event.get('confirms_level') is True
            and not event.get('entry_context_only')
            and type(event.get('known_index')) is int and event['known_index'] == index
            and isinstance(context, dict) and context.get('basis') == 'rejection_tail'
            and type(context.get('known_index')) is int and context['known_index'] == index
            and type(event.get('atr')) in (int, float)
            and isfinite(event['atr']) and event['atr'] > 0)


def _value(bar, key):
    return bar[key] if isinstance(bar, dict) else getattr(bar, key)


def _opening(bar):
    return bar['open_time_ms'] if isinstance(bar, dict) else bar.open_time


def origin_closed_boundary(subject, boundary, comparison, closed_origin_bars):
    """Attach closed-origin priority without contaminating older formation proof.

    `comparison` must be the result of NativeBoundaryPriority.compare with a
    freshly rebuilt origin-closed guarded frame. `boundary` is the separately
    built pre-origin certificate, already dependency-reviewed by the caller.
    The existing next-close/path observer remains a separate required step.
    """
    result = dict(schema='origin_closed_priority_contract_v1', accepted=False,
                  causal_ownership_proved=False, own_strength_changed=False,
                  entry_permission=False, automatic_promotion=False)
    def refuse(reason):
        return dict(result, reason=reason)
    if not all(isinstance(x, dict) for x in (subject, boundary, comparison)):
        return refuse('missing_structured_proof')
    origin, kind, price = (subject.get(k) for k in ('origin_index', 'kind', 'price'))
    if (type(origin) is not int or origin < 1 or kind not in ('H', 'L')
            or type(price) not in (int, float) or not isfinite(price) or price <= 0
            or len(closed_origin_bars) != origin + 1):
        return refuse('invalid_closed_origin_frame')
    current = closed_origin_bars[-1]
    if price != _value(current, 'high' if kind == 'H' else 'low'):
        return refuse('subject_not_exact_origin_wick')
    known_at = _opening(current) + DAY
    bindex, bkind, bprice = (boundary.get(k) for k in ('origin_index', 'origin_kind', 'price'))
    known, count, verified = (boundary.get(k) for k in ('known_index', 'source_closed_count', 'verification_known_index'))
    proofs = boundary.get('proof_indices')
    if (not all(type(x) is int for x in (bindex, known, count, verified))
            or not 0 <= bindex <= known < origin or count != origin or verified != origin - 1
            or bkind not in ('H', 'L')
            or type(bprice) not in (int, float) or not isfinite(bprice) or bprice <= 0
            or bprice != _value(closed_origin_bars[bindex], 'high' if bkind == 'H' else 'low')
            or boundary.get('known_at_ms') != _opening(closed_origin_bars[known]) + DAY
            or not isinstance(proofs, (list, tuple)) or not proofs or bindex not in proofs
            or any(type(i) is not int or not 0 <= i <= known for i in proofs)):
        return refuse('boundary_not_proved_on_independent_preorigin_frame')
    if (comparison.get('status') != 'supported' or comparison.get('supported') is not True
            or comparison.get('cutoff') != origin + 1 or comparison.get('as_of_ms') != known_at):
        return refuse('missing_stronger_origin_closed_priority')
    left, right = comparison.get('subject'), comparison.get('boundary')
    if not isinstance(left, dict) or not isinstance(right, dict):
        return refuse('missing_comparison_identities')
    expected = [(left, origin, kind, price), (right, bindex, bkind, bprice)]
    for view, index, side, quote in expected:
        identity = view.get('identity', {})
        if (view.get('status') != 'available' or view.get('cutoff') != origin + 1
                or view.get('as_of_ms') != known_at
                or identity.get('origin_index') != index or identity.get('kind') != side
                or identity.get('price') != quote
                or identity.get('origin_time_ms') != _opening(closed_origin_bars[index])
                or type(view.get('score')) not in (int, float) or not isfinite(view['score'])):
            return refuse('mismatched_comparison_identity_or_clock')
    if right['score'] <= left['score']:
        return refuse('boundary_not_strictly_stronger')
    proof_clock = comparison.get('proof_clock', {})
    if (proof_clock.get('known_index') != known or proof_clock.get('source_closed_count') != count
            or proof_clock.get('verification_known_index') != verified
            or proof_clock.get('known_at_ms') != boundary['known_at_ms']
            or list(proof_clock.get('proof_indices', [])) != list(proofs)):
        return refuse('comparison_did_not_validate_this_older_certificate')
    output = deepcopy(boundary)
    output.update(origin_closed_priority=deepcopy(comparison),
                  comparison_known_index=origin, comparison_known_at_ms=known_at,
                  comparison_proof_clock_separate_from_boundary_clock=True)
    return dict(result, accepted=True, reason='independent_preorigin_boundary_stronger_after_origin_close',
                boundary=output, required_next_step='next_close_cross_and_closed_path_partition',
                bounded_engineering_hypothesis=True)
