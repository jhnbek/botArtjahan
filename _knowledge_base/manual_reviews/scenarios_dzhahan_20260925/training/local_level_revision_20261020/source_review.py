"""Primary-source interpretation of the revised local100688/weak101333 reply.

Writes source_review.json only. No prior report, algorithm, label or risk edits.
"""
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent;bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
def read(p):bind(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def passage(path,a,b,meaning,limit):
    p=ROOT/path;bind(p);lines=p.read_text(encoding='utf-8-sig').splitlines()
    return dict(path=path,sha256=sha(p),line_start=a,line_end=b,exact_context='\n'.join(lines[a-1:b]),supports=meaning,does_not_establish=limit)

def main():
    answer=read(HERE/'author_reply.json')
    old=read(T/'contact_density_review_20261020/author_100688_exclusion.json')
    optionalhigh=read(T/'collateral_level_review_20261019/author_reply_104203.json')
    prior=read(T/'neighbor_context_resume_20261020/primary_review.json')
    revoked=read(T/'revoke_btc_spacing_20261020/revocation.json')
    sources=[
        passage('knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',473,503,
          'The lecturer distinguishes stronger confirmed outer foundations from local internal lines, and explicitly says a local good level can also be traded while outer boundaries are more interesting.',
          'Local is not synonymous with nonexistent, permanently forbidden, or equal in strength to the primary boundary. No numerical stop, leverage, position size or mandatory inclusion rule is supplied.'),
        passage('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,405,
          'Local levels can sit between stronger movement-starting and movement-stopping boundaries; small reversal and a change in the broader balance of forces are different. The passage cautions about local-level entries and acknowledges local trading, including crypto contexts.',
          'Do not convert illustrative warnings into a blanket local-level prohibition. The text does not set a mechanical stop adjustment, a risk multiplier or a generic quantitative boundary classification.'),
        passage('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,95,
          'Repeated precise limit contacts and shorter intervals strengthen a limit, while historical occurrence and independent PN/inflection roles remain meaningful.',
          'The reviewed101333 weakness does not create a universal ban on one-bar foundations or an arbitrary minimum count; actual contact inventory must be checked separately.'),
    ]
    text=json.dumps(answer,ensure_ascii=False)
    checks={
        'latest_reply_contains_both_exact_reviewed_prices':'101333' in text and ('100688' in text or '100 688' in text or '100\u202f688' in text),
        'latest_reply_records_local_and_weak_qualification':'локальн' in text.lower() and 'слабый' in text.lower(),
        'old100688_exclusion_is_explicit_historical':old['working_selection'] is False and old['verbatim_answer'].startswith('Исключаем'),
        'primary_permits_local_trading_without_equating_major_strength':'Его можно торговать тоже' in sources[0]['exact_context'],
        'primary_distinguishes_local_from_major':'локальный' in sources[1]['exact_context'].lower() and 'сильный уровень' in sources[1]['exact_context'].lower(),
        'same_bar_High104203_previously_optional_not_rejected':optionalhigh['price']==104203.9 and optionalhigh['wick']=='H' and optionalhigh['interpretation']['working_selection_permitted'] is True and optionalhigh['interpretation']['author_rejected'] is False,
        'prior101333_unknown_scope_not_retroactively_rewritten':prior['next_author_bar_question_scope']['status']=='unknown in bounded prior author corpus',
        'revoked3_5_stays_revoked_no_replacement':revoked['enabled'] is False and revoked['fixed_ATR_multiple'] is None,
    }
    bind(Path(__file__))
    result=dict(schema='source_bound_local_level_revision_v1',review_date='2026-10-20',all_checks_passed=all(checks.values()),checks=checks,
        current_verbatim_record=answer,previous100688_decision_preserved=old,primary_contexts=sources,
        current_interpretation={
            '100688':dict(identity='BTCUSDT D1 Low12May2025 /100688',author_role='local level',local_working_selection_permitted=True,author_requested_local_retention=True,local_working_selection_required=False,primary_major_working_selection_required=False,
                stronger_than_neighbors_claimed=False,former_mandatory_exclusion_superseded=True,
                meaning='The latest reply permits and expresses a preference for keeping the reviewed line as a local level for more careful trading. It replaces the earlier categorical working exclusion in the current supervision; it does not establish a primary strong boundary or a required inclusion under all conditions. Optional primary-selection encoding must not erase the expressed local-retention preference.',
                caution='More careful trading is a qualitative qualification. No numeric stop, risk, leverage, size, target or entry-setting change has been supplied.'),
            '101333':dict(identity='BTCUSDT D1 Low15May2025 /101333',working_strength='weak in the reviewed context',working_selection=False,foundation_existence=None,
                asserted_no_other_contacts_as_verified_fact=False,
                meaning='The author calls the proposed line weak and questions whether it has any confirmation beyond the May15 low. Treat the reviewed working choice as negative; do not convert that into deletion of the raw origin or a universal price blacklist.',
                question_vs_fact='The wording about no further contacts is a question. The root contact audit must distinguish actual OHLC, exact/near contacts, LP events and automatic qualification; the reply alone does not prove zero later contacts.'),
        },
        supersession_contract=dict(latest_reply_wins=True,old_file_remains_historical=True,do_not_run_v21_100688_false_as_current_target=True,
            new_optional_permission_does_not_create_required_primary_positive=True,
            neighboring97963_and104203_status_unchanged=True,
            no_entire_bar_label='The accepted High104203.9 and rejected working Low101333 share a May15 bar but have distinct endpoint identities; do not transfer either decision to the other.'),
        evaluation_limits=['A binary selected100688 is now permitted, but does not prove that an automatic classifier recognizes its local role or correctly changes entry behavior.','An unselected optional100688 is not automatically a failed mandatory-inclusion target.','A newly selected101333 would violate this reviewed working-strength decision; its raw presence alone does not.','Prior reports describing101333 as unknown and100688 as excluded remain valid historical records of the sources available then.','Do not infer new universal contact counts, maximum contact ages, foreign-LP/chop vetoes or spacing thresholds.'],
        source_hashes=bindings,algorithm_changed=False,source_preference_file_modified=False,old_reports_modified=False,numeric_risk_or_stop_settings_added=False,revoked_spacing_restored=False,full_PN_or_discovery_run=False,production_promotion_allowed=False)
    (HERE/'source_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],bindings=len(bindings),sha256=sha(HERE/'source_review.json'))))

if __name__=='__main__':main()
