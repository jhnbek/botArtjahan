"""Freeze the public result and document the one selection side effect."""
from prepare import *

def main():
    public = read(OUT/'public_result/verification.json')
    assert public['all_checks_passed']
    report = read(OUT/'result/verification.json')
    report.update(full_public_pipeline_verified=True,
        full_public_verification=rel(OUT/'public_result/verification.json'))
    write(OUT/'result/verification.json', report)
    before = read(BASE/'result_monotonic/snapshot.json')
    after = read(OUT/'result/snapshot.json')
    old = next(r for r in before['selection_audit'] if r['price']==63770.)
    new = next(r for r in after['selection_audit'] if r['price']==63770.)
    checks = dict(only_selected_addition=report['added']==[63770.] and not report['removed'],
        no_new_strength=old['strength_score']==new['strength_score'],
        no_new_foundation=old['origin_evidence']==new['origin_evidence'],
        no_new_reaction=old['reaction_episodes']==new['reaction_episodes'],
        all_existing_author_constraints=report['passes_all_author_constraints'])
    assert all(checks.values())
    paths=[BASE/'result_monotonic/snapshot.json',OUT/'result/snapshot.json',PREFS,
        OUT/'independent_review.json',OUT/'public_result/verification.json']
    write(OUT/'collateral_review.json',dict(
        schema='reaction_credit_selection_collateral_v1',price=63770.,
        source_bar='2026-08-02 UTC High',before=old,after=new,
        explanation='The former stronger neighbor64137.1 loses continuation reaction credit. '
            '63770 is released by competition with exactly its previous ordinary mirror/held '
            'evidence, reaction episodes and score. No new author approval or rejection was created.',
        author_status='unlabelled individual working candidate; preserve existing v32 only',
        nearby_rejections_not_transferred=[63869.5,64250.],
        accepted_channel_boundaries_not_a_binary_rejection_of_every_inner_line=[62240.,65770.],
        aggregate_score_caveat=read(OUT/'independent_review.json')['score_increases'],
        checks=checks,all_checks_passed=True,
        source_hashes={rel(p):sha(p) for p in paths},production_promoted=False))
    chart=read(OUT/'next_bar_review/chart.json')
    write(OUT/'questions.json',dict(schema='pending_author_level_question_v1',pending_count=1,
        questions=[dict(id='BTC_L19_71805_FEB4_MAR10_MAR23_BINDING',status='asked_pending',
            scope='association of bars to an already accepted area; not reapproval of the area',
            text='По ранее принятой области BTC около 71 805: минимум 4 февраля 2026 '
                '(71 805,2) — её основа, а максимумы 10 марта (71 762,8) и 23 марта '
                '(71 788) — подтверждения? Или основа другой бар? Три даты сохранились '
                'в старом разборе рядом с другой линией; требуется уточнить связь.',
            chart=rel(OUT/'next_bar_review/chart.png'),
            source=rel(OUT/'next_bar_review/chart.json'),
            source_sha256=sha(OUT/'next_bar_review/chart.json'))],
        author_labels_changed=False,independent_work_can_continue=True))
    print(dict(public_result_frozen=True,collateral_checks=checks,pending_questions=1))

if __name__=='__main__':main()
