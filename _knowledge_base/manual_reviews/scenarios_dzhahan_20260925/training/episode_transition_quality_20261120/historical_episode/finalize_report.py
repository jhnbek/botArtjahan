"""Freeze bounded findings; no hypothesis is promoted to native selection."""
from datetime import datetime,timezone
import json
from pathlib import Path
from diagnose import common,HERE,T,PREVIOUS,read,save,sha,rel

assert not (HERE/'report.json').exists()
diag=read(HERE/'diagnostic.json');producer=read(HERE/'producer_diagnostic.json')
availability=read(HERE/'availability_result.json');checks=read(HERE/'checks.json')
second=read(HERE/'second_crossing_result.json');rows=read(common.MARKET)['bars']
reports=[diag,producer,availability,checks,second]
bindings={}
for value in reports:
    for name,digest in value.get('source_hashes',{}).items():
        assert sha(common.ROOT/name)==digest,name
        if name in bindings:assert bindings[name]==digest,name
        bindings[name]=digest
kb=[common.ROOT/'knowledge/catalog/lectures/00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02'/f'source_unit-000{i}.md' for i in (2,3)]
kb.append(common.ROOT/'knowledge/catalog/lectures/68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/source_unit-0002.md')
common.package(PREVIOUS/'candidate','_historical_report_binding')
import own_mirror_foundation
sources=[*kb,Path(own_mirror_foundation.__file__),Path(__file__),T/'author_90597_rejection_20261120/author_answer.json',PREVIOUS/'integration_review/fallback_report.json',*(p for p in HERE.iterdir() if p.is_file())]
for p in sources:bindings[rel(p)]=sha(p)
positive1=next(r for r in diag['comparisons'] if r['comparison']['supported'])
positive2=next(r for r in second['comparisons'] if r['comparison']['supported'])
timeline=[]
for i in (439,456,459,460,461,462,463,464,465,466):
    r=rows[i];timeline.append(dict(index=i,date=r['open_time'],open=r['open'],high=r['high'],low=r['low'],close=r['close']))
result=dict(schema='historical_reaction_episode_transition_review_v1',status='bounded_diagnostic_complete_no_native_consumer_patch',
    latest_author_decision=dict(price=90597.,status='exclude',reason='Слишком мало касаний и этот уровень очень локальный',
        algorithm_blacklist_created=False,universal_contact_minimum_invented=False),
    findings=[
        'Physical historical endpoint456 is H90,542.2 on21January2026. It is not the later technical price90,597 of28January2026.',
        'The ordinary historical mirror439L90,599.9/456H90,542.2 is independently rebuilt onclosed460. Its geometric evidence is known456, before firstcross460.',
        'Boundary88,565.5 at429 has qualified prior proof[26,128,154,159,429]. Its own score exceeds the exact historical physical identity both beforefirstcross460 and beforesecondcross464.',
        'Close25January86625.6 crosses88,565.5down;27January89202.3 reclaims it;29January84599.8 crosses downagain. These events occur inside the historical456–466reaction path.',
        'Current full701 group439/463 shares actualprioranchor439 with the historical439/456mirror. This is a proven geometric provenance bridge, not proof that all later movement belongs exclusively to another boundary.',
        'Fresh464 normal18monthhistory hasoffset0. Neither native norindependentcurrent439/463mirror isadmittedthere; independentrefusal isforeign_chop_not_nonreturning_cross.',
        'Full701 haslocal549offset152. Owners44/127remainretainedinfullPN butareintentionallyomittedfromlocalprojection. Full701currentmirrorcertificate wasreproducedexactlywithoutrecomputing701PN.',
        'Formationknown463 isgeometric. Thecertificateexplicitlydoesnotclaimearliestfullengineavailability. Currentexistencein701isnotinvalidated, andhistoricalqualityevaluationat701isnotbyitselfanearlytrade/lookahead.',
        'The standaloneobserver isdiagnostic only. Itsavailable463usesgeometricgroupavailability andmustnotbeconsumedasanearliestnativeadmissionclock. Noownershiptransferorworkingselectionisproved.'],
    timeline=timeline,
    historical_pre_cross_comparison=dict(cutoff=460,subject=diag['physical_identity'],subject_score=positive1['comparison']['subject']['score'],
        boundary=positive1['certificate'],boundary_score=positive1['comparison']['boundary']['score']),
    historical_pre_second_cross_comparison=dict(cutoff=464,subject=second['subject'],subject_score=positive2['comparison']['subject']['score'],
        boundary=positive2['certificate'],boundary_score=positive2['comparison']['boundary']['score']),
    consumer_gap=dict(physical_path_known=True,current_historical_mirror_provenance_bridge=True,
        earliest_current_full_engine_admission_known=False,exclusive_new_episode_ownership_proved=False,
        universal_cross_reclaim_rule_present_in_KB=False,
        reason='A repeated crossing and stronger prior boundary support a bounded hypothesis. Existing rules do not yet define when that evidence terminates exclusive attribution to an older physical contact.'),
    next_implementation_proposal=dict(status='research_hypothesis_not_author_rule',
        route='retrospective_second_crossing_after_closed_reclaim_of_independently_qualified_boundary',
        candidate_conditions=[
            'Keep actual historical physical wick identity and its independently known mirror basis; never comparefuturecurrentpricebeforeitsorigin.',
            'Require oneexactearlierqualifiedboundary andindependentownscorepriority beforefirstcross andagain beforesecondcross.',
            'Observe firstclosedcross, thenclosedreclaim, thensecondclosedcross withinthesamephysicalreactionepisode. Do notresetonnewBSUalone.',
            'Bind currentgroup tohistoricalphysicalcontact through independentlyverified exactsharedprioranchor; keepdistinctidentityandavailabilityfields.',
            'If a later retrospective consumer partitions the oldepisode aftersecondcross, preserve all own contacts/groups and previouslyclosedreactioncredit; do notretroactivelyauthorizeanearlytrade.',
            'Testacceptedmirrorreactionepisodes, LP/chopguards, mirroredside, alternateexistingboundaries, missingPNprefix, and caseswhereolderlevelhasindependent laterreactionbeforefullmarketpromotion.'],
        not_implemented='No candidate/runtime/active consumer change. The report is not permission to remove90,597byengine. Prototype463transition is superseded as a native-clock proposal by the window-semantics finding.'),
    primary_KB=[
        dict(path=rel(kb[0]),times='01:44:09–01:46:22',anchors=['e-8698634076bdac1994f4e80e8be17805475781ed7df45c11595a609a1b4a91f9','e-ce123e7a800c404f5427e87253ba09fcfa2608fa7464de19aa3c0fc06f05fe35'],finding='Contacts can establish a local level between stronger boundaries without making it a working main level.'),
        dict(path=rel(kb[1]),times='01:46:23–01:46:52',finding='Nearby local levels require broader context. No automaticcross/reclaimownershipformula is specified.'),
        dict(path=rel(kb[2]),times='01:05:45–01:07:05',anchors=['e-281b3b54fd5d1949afacbca7f51a19b235f5f5bab5767f53a6f569ba742e3dbc','e-81becedd07d7e231ca47b67ea85a2e4df7da1d4b391ee8f82a5fc324b58ffe2d'],finding='Localfalsebreakout andreturntomainboundary canbecloseretest; severalfactors androomtomove matter. This is qualitative context, notexclusivecausalityproof.')],
    verification=dict(producer_checks=availability['checks'],observer_checks=checks['checks'],
        all_passed=availability['all_checks_passed'] and checks['all_checks_passed'],
        new_PN_runs=diag['PN_calls'],full701PN_replayed=False,
        accepted_controls_scope='Differentacceptedidentitiesdonottransfer; notfullalternativeepisoderegression.',
        failed_harnesses_preserved=[producer['earlier_harness_failure'],dict(script='availability_diagnostic.py',reason='Initialwindowassertioncaughtunfiltered702ndunclosedrow; correctedto701closedbarsbeforeanyreportwaswritten.')]),
    source_hashes=bindings,source_count=len(bindings),active_algorithm_changed=False,working_selection_changed=False)
save(HERE/'report.json',result)
print(json.dumps(dict(path=rel(HERE/'report.json'),sha256=sha(HERE/'report.json'),sources=len(bindings),all_checks=result['verification']['all_passed']),ensure_ascii=False))
