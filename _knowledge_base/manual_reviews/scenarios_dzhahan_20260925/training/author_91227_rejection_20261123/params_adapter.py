from copy import deepcopy

def params_from_dict(d, values):
    values = deepcopy(values)
    for key in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[key] = tuple(tuple(v) if isinstance(v,list) else v for v in values[key])
    for key in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[key] = tuple(values[key])
    return d.DiscoveryParams(**values)

