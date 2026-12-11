"""Append the explicit LP-as-entry-opportunity clarification before evaluation."""
from common import *


def main():
    path=OUT/'lp_entry_confirmation.json'
    assert not path.exists()
    answer=dict(id='A20261120_LP_CONFIRMS_ENTRY_OPPORTUNITY',
        verbatim='верно ты нашел в базе данных информацию про ЛП, т.к. лп может усиливать уровень ( о чем я и говорил). Т.к. лп - это подтверждение того, что уровень дал ТВХ, а если уровень дает ТВХ, то значит он нам выгоден, нежели уровень, который не дает ТВХ или дает очень мало ТВХ',
        LP_is_level_strength_confirmation=True,LP_is_entry_opportunity_confirmation=True,
        greater_entry_opportunity_count_is_positive_comparison_evidence=True,
        profitable_trade_outcome_or_win_rate_provided=False,numeric_weight_provided=False,
        ordinary_reaction_credit_or_new_LP_tail_origin_authorized=False)
    save(path,answer)
    prefs=read(OUT/'source_preferences_v41.json')
    prefs['sources'][answer['id']]=dict(path=rel(path),sha256=sha(path),json_pointer='/verbatim',
        quote=answer['verbatim'],source_kind='direct_user_clarification',verified_verbatim_chat=True)
    prefs['author_touch_and_entry_quality_reviews'][-1].update(
        LP_entry_confirmation_source_id=answer['id'],LP_confirms_entry_opportunity=True,
        entry_opportunity_not_profitable_trade_outcome=True)
    save(OUT/'source_preferences_v41.json',prefs)
    print('Explicit LP entry opportunity confirmation bound to v41.')


if __name__=='__main__':main()
