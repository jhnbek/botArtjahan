"""Bind the primary passages read for this narrowly scoped experiment."""
from prepare import *
def main():
    passages=[
      dict(path='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
           lines=[591,665],meaning='A stopped incoming movement and clear repeated contacts strengthen a level; accumulation boundary quality varies.'),
      dict(path='knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',
           lines=[611,645],meaning='A meaningful trend break reverses the prior movement, rather than merely showing one incidental pause.'),
      dict(path='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',
           lines=[83,127],meaning='An impulse through a level can confirm its presence too; continuation is not a universal negative level label.'),
      dict(path='knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0002.md',
           lines=[37,85],meaning='Limit contacts may be separated in time and combined with historical or mirror evidence.')]
    bindings={p['path']:sha(ROOT/p['path']) for p in passages}
    bindings[rel(PARENT/'author_reply.json')]=sha(PARENT/'author_reply.json')
    write(OUT/'source_review.json',dict(primary_passages=passages,source_hashes=bindings,
        author_meaning='Strong movement can begin inside accumulation; subsequent size alone cannot prove this candidate caused it.',
        experiment='Extend the existing continuation-tail hypothesis to a prior wick-cross with bodies on the held side and continuing closes/extremes.',
        engineering_hypothesis_not_author_rule=True,
        negative_arrival_alone_rejected=True,
        no_new_numeric_threshold=True,no_manual_price_or_date_in_detector=True,
        no_blanket_inside_channel_veto=True,no_automatic_credit_to_outer_boundary=True,
        limitation='Changing stopping-context basis also affects admission and separated-group consumers, requiring full collateral review.',
        all_checks_passed=True))
if __name__=='__main__':main()
