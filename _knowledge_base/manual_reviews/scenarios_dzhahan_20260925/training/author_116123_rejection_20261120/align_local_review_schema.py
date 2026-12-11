"""Use the already established optional-local review type (as for100688)."""
from copy import deepcopy
from common import *


def main():
    path=OUT/'source_preferences_v40.json'
    prefs=read(path)
    source=OUT/'local_status_reply.json'
    reply=read(source)
    local=next(r for r in prefs['author_conditional_local_level_reviews'] if r['price']==114710.0)
    label=dict(id=reply['id'],symbol='BTCUSDT',interval='1d',price=114710.0,
        bsu_date='2025-07-25',wick='L',author_source=dict(path=rel(source),sha256=sha(source)),
        observed_origin_identity=deepcopy(local['observed_origin_identity']),
        foundation_accepted=True,working_selection_permitted=True,working_selection_required=False,
        author_requested_local_retention=True,author_rejected=False,usage_role='local',
        major_level_required=False,tradeability_caveat='Только очень хорошая ТВХ.',
        caution_execution_rule_defined=False,new_binary_required_selection_label=None,
        new_risk_stop_target_or_numeric_spacing_rule=None,
        supersedes_active_label_id=local['superseded_scoped_working_review'],
        runtime_override_authorized=False,automatic_entry_authorized=False)
    assert not any(r['id']==label['id'] for r in prefs['author_optional_working_level_reviews'])
    prefs['author_optional_working_level_reviews'].append(label)
    prefs['v40_extension']['existing_optional_local_schema_used']=True
    save(path,prefs)
    print('114710 aligned with existing optional local review schema; no mandatory working selection or entry.')


if __name__=='__main__':main()
