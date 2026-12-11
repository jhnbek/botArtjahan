"""Bounded source review of neighbor crowding; no detector or rule changes."""
import hashlib
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent;bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
def read(p):bind(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def context(path,a,b,meaning,limit):
    p=ROOT/path;bind(p);lines=p.read_text(encoding='utf-8-sig').splitlines()
    return dict(path=path,sha256=sha(p),line_start=a,line_end=b,exact_context='\n'.join(lines[a-1:b]),supports=meaning,does_not_establish=limit)

def main():
    sources=[
        context('knowledge/catalog/lectures/012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md',377,547,
          'Trade room is directional: a nearby next level obstructs the intended move; the upper line offers more room for long and the lower line for short. The passage discusses less than one calculated D1 ATR and resulting difficult lower-timeframe entries/stop-outs.',
          'This is not a direction-free instruction to delete every weaker raw level or a new confirmation of the current snapshot one-ATR ranking postfilter. A chart observation about insufficient room does not fix every future asset/time/cutoff policy.'),
        context('knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',473,503,
          'A confirmed PN foundation can be stronger than an adjacent local line. The local line still exists and can sometimes be traded, while clearer outer boundaries offer better movement space.',
          'No universal proximity radius, score function, mandatory deletion of all internal levels or blanket exemption for every PN tag is supplied.'),
    ]
    revocation=read(T/'revoke_btc_spacing_20261020/revocation.json')
    target=read(T/'contact_density_review_20261020/author_100688_exclusion.json')
    neighbors=read(T/'author_97963_roles_20261015/author_neighbor_reaffirmation.json')
    weak120=read(T/'level_review_resume_20261015/author_120321_removal.json')
    weak119=read(T/'neighbor_spacing_20261015/author_question_resolution.json')
    optional104=read(T/'collateral_level_review_20261019/author_reply_104203.json')
    oldatr=read(T/'author_97963_roles_20261015/neighbor_analysis/atr_postfilter_result.json')
    oldreview=read(T/'author_97963_roles_20261015/neighbor_analysis/independent_review.json')
    postpath=T/'contact_density_review_20261020/candidate/engine/neighbor_spacing.py';bind(postpath)
    postcode=postpath.read_text(encoding='utf-8-sig')
    snap=read(T/'contact_density_review_20261020/result/snapshot.json')
    rows={r['price']:r for r in snap['selection_audit']}
    current_atr=rows[100688.]['neighbor_ATR_postfilter']['author_ATR']
    geometry=[]
    for neighbor in (97963.2,104203.9):
        gap=abs(100688.-neighbor)
        geometry.append(dict(neighbor=neighbor,dollar_gap=gap,gap_percent_lower_price_denominator=gap/min(neighbor,100688.)*100,gap_in_inherited_snapshot_ATR=gap/current_atr,
            source_time='current saved selection snapshot; not May12 historical ATR',neighbor_selected=rows[neighbor]['decision']=='kept'))
    corpus=read(T/'collateral_level_review_20261019/source_review.json')
    matches=[];scanned=[];changed_since_manifest=[]
    for name in corpus['scope']['corpus_paths_actually_read']:
        p=ROOT/name
        if not p.exists():continue
        text=p.read_text(encoding='utf-8-sig');scanned.append(name)
        expected=corpus['source_hashes'].get(name)
        if expected is not None and sha(p)!=expected:changed_since_manifest.append(name)
        found=list(re.finditer(r'101(?:[\s\u202f\u00a0]*)333(?:[.,]0)?',text))
        if found:
            bind(p);matches.append(dict(path=name,occurrences=len(found),contexts=[text[max(0,m.start()-100):m.end()+170] for m in found]))
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl';bind(journal)
    outer=[];direct=[]
    for line_no,line in enumerate(journal.read_text(encoding='utf-8-sig').splitlines(),1):
        if '101333' not in line:continue
        r=json.loads(line);s=r.get('structure') or {}
        item=dict(line=line_no,price=r.get('price'),action=r.get('action'),bsu_time=s.get('bsu_time'),kind=s.get('kind'),reason_labels=r.get('reason_labels'))
        outer.append(item)
        if r.get('price')==101333.:direct.append(item)
    checks={
        'exact100688_working_exclusion_known_not_reasked':target['working_selection'] is False and target['foundation_existence'] is None,
        '3_5_revoked_no_replacement_multiple':revocation['enabled'] is False and revocation['fixed_ATR_multiple'] is None,
        'qualitative_strongest_neighbor_rule_has_no_new_number':neighbors['author_reaffirmed_selection_rule'] and neighbors['new_global_numeric_distance'] is None,
        'existing1ATR_consumer_explicitly_engineering':"universal_author_numeric_rule=False" in postcode and 'engineering transfer' in postcode and oldatr['author_numeric_rule_claim'] is False,
        'current100688_survives_existing_filters':rows[100688.]['decision']=='kept' and all(g['gap_in_inherited_snapshot_ATR']>1 for g in geometry),
        '104203_optional_not_required_or_rejected':optional104['interpretation']['working_selection_permitted'] is True and optional104['interpretation']['working_selection_required'] is False and optional104['interpretation']['author_rejected'] is False,
        '120321_near_weak_refusal_not_global2percent':weak120['approximate_two_percent_is_not_a_confirmed_universal_numeric_cutoff'] is True,
        '101333_no_direct_author_row_in_scanned_journal':not direct and len(outer)==1 and outer[0]['line']==238 and outer[0]['price']==103042.2 and outer[0]['bsu_time'].startswith('2025-05-16'),
        '101333_prior224scope_only_nested_two_file_hits':len(scanned)==224 and len(matches)==2 and sum(x['occurrences'] for x in matches)==6,
        'scanned_frozen_corpus_matches_prior_hash_manifest':not changed_since_manifest,
    }
    bind(Path(__file__))
    result=dict(schema='primary_neighbor_trade_room_strength_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        conclusion='The100688 exclusion is an explicit contextual working-selection requirement. KB supports measuring directional trade room and comparing independent foundation strength. It does not supply a new general numerical neighborhood radius or reaffirm the existing current-ATR postfilter as an author rule.',
        primary_contexts=sources,author_decisions=dict(current100688=target,qualitative_neighbor=neighbors,weak120321=weak120,weak119844=weak119,optional104203=optional104,revocation=revocation),
        inherited_postfilter=dict(path=postpath.relative_to(ROOT).as_posix(),status='existing research engineering policy, unchanged and not newly author-approved',operation='Monotone subset of already selected levels; strictly higher score and gap<one inherited current author D1 ATR. Equal score/equality at the distance do not trigger deletion; no resurrection.',
            temporal_scope='ATR excludes the last subject bar; scores use the current closed selection. Do not apply the current September2026 scale retrospectively to May2025.',current_ATR=current_atr,
            why_it_does_not_resolve100688=geometry,
            prior_evidence_scope=oldatr['limitations'],not_revalidated_as_universal=True),
        historical_counterweight=dict(pair=[123742.2,125849.7],previous_audit=oldreview['verdict'],interpretation='A simple2% experiment removed a previously accepted independently confirmed inflection. The bounded one-ATR result was favorable on those saved sets, which is validation scope rather than a universal principle. Do not tune a new radius solely to delete100688.'),
        operationalizable_evidence=[
            dict(feature='neighbor geometry at an explicit cutoff',measure='Sorted active prices, dollar/percent gaps, inherited ATR-normalized gap and ATR timestamp. Preserve the actual normalization and distinguish price denominator conventions.',limit='Descriptive measurements are not a new deletion threshold.'),
            dict(feature='directional obstruction',measure='For a specified long/short scenario, identify the next known level in that direction and available distance to it; distinguish upper/lower external boundary from an internal line.',limit='Without scenario direction the KB upper-for-long/lower-for-short preference cannot be reduced to one static winner.'),
            dict(feature='actual daily interference',measure='List closed D1 bars whose observed range spans both prices, with exact endpoint types, closes, touches/crosses and causal level-known times; inspect whether reactions stop before reaching the outer boundary.',limit='A D1 high/low spanning both prices does not prove temporal hit order, repeated whipsaw or entry failure. Entry chronology needs suitable lower-timeframe evidence, not a guessed sequence.'),
            dict(feature='independent strength provenance',measure='Compare own verified inflection/PN, clean held-side confirmations, precision, contact timing and actual origin/late departures. Preserve which line each reaction belongs to.',limit='A bare PN tag, large score or price proximity alone is not proof of the strongest line.'),
            dict(feature='new neighbor substitution audit',measure='When removing one selected line admits a nearby different origin, record its exact price/date/H-L identity and source status before declaring improvement.',limit='Removing100688 does not by itself approve101333; approval of High104203.9 does not label the Low of the same bar.'),
        ],
        next_author_bar_question_scope=dict(new_identity=dict(price=101333.,date='2025-05-15',wick='L'),status='unknown in bounded prior author corpus',
            journal_findings=outer,raw_occurrence_scan=matches,scanned_files=len(scanned),changed_since_prior_manifest=changed_since_manifest,
            nontransfer='J238 is a refusal of103042.2/Low16May, with101333 only nested as an automatic LP event. No exact rejection for101333 was found. Same-date High104203.9 is separately optionally accepted.',
            permissible_question='On the actual May15 bar, does Low101333 create a separate useful support or merely another internal line in this neighborhood, and which preceding/following bars distinguish it from the accepted High104203.9?',
            questions_not_to_repeat=['Whether100688 should be excluded: answered.','WhetherHigh15May104203.9 is permitted: answered.','A requested numeric percentage/ATR threshold: not needed to explain these bars.'],
            further_qualitative_uncertainty='If the new Low is rejected, obtain the visible bar-level reason distinguishing redundant crowding from a separate strong boundary; do not infer a universal radius from that single reply.'),
        source_hashes=bindings,candidate_modified=False,algorithm_replayed=False,PN_graph_or_discovery_run=False,new_numeric_rule=False,revoked_rule_restored=False,author_contact_or_origin_labels_modified=False,production_promotion_allowed=False)
    (HERE/'primary_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],bindings=len(bindings),sha256=sha(HERE/'primary_review.json'))))

if __name__=='__main__':main()
