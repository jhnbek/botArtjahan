"""Availability of the existing relaxed reaction threshold, not new geometry."""


def reaction_minimum(bars, profile, params):
    """An already produced group may admit old movement only after its proof.

    The historical 1.5 ATR threshold is retained. This records the dependency
    instead of pretending that later holding was known on the reaction date.
    Stronger reactions meeting the ordinary minimum need no such dependency.
    """
    proofs = []
    for name in ('clean_limit_group', 'reinforced_round_origin'):
        proof = profile.get(name)
        if not isinstance(proof, dict):
            continue
        known, indices = proof.get('known_index'), proof.get('indices')
        if (type(known) is not int or not 0 <= known < len(bars)
                or not isinstance(indices, (list, tuple)) or not indices
                or any(type(i) is not int or not 0 <= i <= known for i in indices)
                or proof.get('kind') not in ('H', 'L')):
            continue
        proofs.append({'basis': name, 'known_index': known,
                       'indices': list(indices), 'kind': proof['kind']})
    if not proofs:
        return params.working_min_reaction_atr, None
    proof = min(proofs, key=lambda x: (x['known_index'], x['basis']))
    return 1.5, proof
