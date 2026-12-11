"""Isolated AST-extracted ranking controls; no discovery or OHLC replay."""
import ast
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
HASHES={}


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def tree(p):return ast.parse(bind(p).read_text(encoding='utf-8-sig'))
def function(t,name):return next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name==name)
def extract(node,namespace):
    module=ast.Module(body=[deepcopy(node)],type_ignores=[])
    exec(compile(ast.fix_missing_locations(module),'<exact-AST-function>','exec'),namespace)
    return namespace[node.name]
def dump(node):return ast.dump(node,include_attributes=False)


def main():
    before_tree=tree(STAGE/'candidate/engine/level_selection.py')
    after_tree=tree(STAGE/'candidate_priority/engine/level_selection.py')
    structure=tree(STAGE/'candidate_priority/engine/level_structure.py')
    priority=extract(function(structure,'profile_priority'),{})
    zone=extract(function(structure,'same_price_zone'),{})
    helper=function(after_tree,'working_priority')
    namespace={'profile_priority':priority,'profiles':{},'scores':{}}
    working=extract(helper,namespace)
    checks={}
    cases=[]
    def check(name,value,evidence=None):
        checks[name]=bool(value)
        if evidence is not None:cases.append({'name':name,'passed':bool(value),'evidence':evidence})
    def profile(price=100,**updates):
        result=dict(price=price,bsu_index=10,kind='L',exact_price_contact_count=1,
            reinforced_round_origin=False,clean_limit_group=None,precise_mirror=None,
            strength_score=1.,atr_at_bsu=10.)
        result.update(updates)
        return result
    def order(profiles,scores,reverse=False):
        namespace['profiles']={p['price']:p for p in profiles}
        namespace['scores']=scores
        levels=[SimpleNamespace(price=p['price']) for p in profiles]
        if reverse:levels.reverse()
        return [x.price for x in sorted(levels,key=working)]

    # Reversing the two intended AST edits must recreate the previous module exactly.
    class Restore(ast.NodeTransformer):
        def visit_FunctionDef(self,node):
            if node.name=='working_priority':return None
            return self.generic_visit(node)
        def visit_keyword(self,node):
            if node.arg=='key' and isinstance(node.value,ast.Name) and node.value.id=='working_priority':
                node.value=ast.parse('lambda v: profile_priority(profiles[v.price])',mode='eval').body
            return self.generic_visit(node)
    restored=Restore().visit(deepcopy(after_tree))
    check('exactly_nested_helper_and_sort_key_AST_delta',dump(restored)==dump(before_tree))
    old_structure=tree(STAGE/'candidate/engine/level_structure.py')
    check('profile_priority_AST_unchanged',dump(function(structure,'profile_priority'))==dump(function(old_structure,'profile_priority')))
    check('same_price_zone_AST_unchanged',dump(function(structure,'same_price_zone'))==dump(function(old_structure,'same_price_zone')))
    changed=[]
    old_files={p.relative_to(STAGE/'candidate').as_posix():p for p in (STAGE/'candidate').rglob('*.py')}
    new_files={p.relative_to(STAGE/'candidate_priority').as_posix():p for p in (STAGE/'candidate_priority').rglob('*.py')}
    for f in sorted(old_files.keys()|new_files.keys()):
        if f not in old_files or f not in new_files or old_files[f].read_bytes()!=new_files[f].read_bytes():changed.append(f)
    check('only_level_selection_source_changed',changed==['engine/level_selection.py'],changed)
    # Structural evidence must win even against an arbitrarily larger working score.
    priorities=[
        ('exact_price_votes',{'exact_price_contact_count':2},{}),
        ('reinforced_round',{'reinforced_round_origin':True},{}),
        ('clean_group_presence',{'clean_limit_group':{'indices':[20,40]}},{}),
        ('clean_group_contact_count',{'clean_limit_group':{'indices':[20,30,40]}},{'clean_limit_group':{'indices':[20,40]}}),
        ('clean_group_earlier_first_contact',{'clean_limit_group':{'indices':[10,40]}},{'clean_limit_group':{'indices':[20,40]}}),
        ('precise_mirror_presence',{'precise_mirror':{'known_index':50,'formation_atr':10.}},{}),
        ('precise_mirror_earlier_known',{'precise_mirror':{'known_index':40,'formation_atr':10.}},{'precise_mirror':{'known_index':50,'formation_atr':10.}}),
    ]
    for position,(label,better,worse) in enumerate(priorities):
        for higher_price in [False,True]:
            a=profile(101 if higher_price else 100,kind='H' if higher_price else 'L',strength_score=0.,**better)
            b=profile(100 if higher_price else 101,kind='L' if higher_price else 'H',strength_score=100.,**worse)
            original_a,original_b=priority(a),priority(b)
            expected_first_difference=next(i for i,(x,y) in enumerate(zip(original_a,original_b)) if x!=y)
            for reverse in [False,True]:
                got=order([a,b],{a['price']:1.,b['price']:100.},reverse)
                check(f'{label}_preserved_price{int(higher_price)}_reverse{int(reverse)}',got[0]==a['price'] and expected_first_difference==position,
                    {'first_different_slot':expected_first_difference,'winner_price':got[0],'stronger_working_but_lower_structural_price':b['price']})
    for kinds in itertools.product(['H','L'],repeat=2):
        for higher_price in [False,True]:
            a=profile(101 if higher_price else 100,kind=kinds[0],strength_score=1.)
            b=profile(100 if higher_price else 101,kind=kinds[1],strength_score=100.)
            for reverse in [False,True]:
                got=order([a,b],{a['price']:5.,b['price']:2.},reverse)
                check(f'working_score_wins_raw_opposition_{kinds[0]}{kinds[1]}_price{int(higher_price)}_reverse{int(reverse)}',got[0]==a['price'])
    a,b=profile(101,bsu_index=5,strength_score=0.),profile(100,bsu_index=10,strength_score=100.)
    check('equal_working_score_earlier_bsu_wins_despite_raw_opposition',order([a,b],{101:5.,100:5.})==[101,100])
    a,b=profile(101,strength_score=100.),profile(100,strength_score=0.)
    check('equal_working_score_and_bsu_lower_price_wins',order([a,b],{101:5.,100:5.})==[100,101])
    check('zero_score_tie_keeps_old_bsu_price_suffix',order([a,b],{101:0.,100:0.})==[100,101])
    example=profile(100,clean_limit_group={'indices':[12,19]},precise_mirror={'known_index':25,'formation_atr':5.})
    namespace['profiles']={100:example};namespace['scores']={100:8.}
    before=deepcopy((namespace['profiles'],namespace['scores']))
    old_key=priority(example);new_key=working(SimpleNamespace(price=100))
    check('tuple_length_10_preserved',len(old_key)==len(new_key)==10)
    check('all_seven_structural_fields_unchanged',old_key[:7]==new_key[:7])
    check('working_score_in_slot7',new_key[7]==-8.)
    check('bsu_price_suffix_unchanged',old_key[8:]==new_key[8:])
    check('helper_does_not_mutate_profiles_scores',(namespace['profiles'],namespace['scores'])==before)
    # The unchanged region-merging contract is greedy and non-transitive.
    def representatives(items,scores):
        prices=order(items,scores)
        byprice={x['price']:x for x in items};kept=[]
        for q in prices:
            if not any(zone(byprice[q],byprice[other],SimpleNamespace(merge_atr=.11)) for other in kept):kept.append(q)
        return kept
    chain=[profile(100),profile(101),profile(102)]
    center=representatives(chain,{100:1.,101:3.,102:2.})
    edges=representatives(chain,{100:3.,101:1.,102:2.})
    check('same_area_greedy_nontransitive_collateral_demonstrated',center==[101] and edges==[100,102],
        {'center_highest':center,'edge_highest':edges,'meaning':'Different valid tie-break winner can change later representative membership; full collateral replay remains necessary.'})
    check('farther_distinct_regions_survive',representatives([profile(100),profile(200)],{100:1.,200:50.})==[200,100])
    bind(Path(__file__))
    report={'all_checks_passed':all(checks.values()),'checks':checks,'check_count':len(checks),
        'source_hashes':HASHES,'cases':cases,'scope':'Exact AST function extraction; no rewritten substitute priority implementation; no selector/discovery/OHLC replay.',
        'changed_sources':changed,
        'first_seven_criteria':['more exact price contacts','reinforced round foundation','clean group exists','more group contacts','earlier first group contact','precise mirror exists','earlier mirror known index'],
        'new_eighth':'higher assessed working score','last_two_unchanged':['earlier bsu_index','lower price'],
        'author_strictly_weaker_rule_not_extended_to_equal_score_aliases':True,
        'scope_limitations':['Isolated comparator tests cannot validate underlying strength attribution.','Same-area merge is distinct from 1ATR spacing.','Equal working scores use existing bsu/price tie-break rather than raw structural score.','Greedy grouping can have collateral beyond one compared pair.']}
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'check_count':len(checks),'failed':[k for k,v in checks.items() if not v]},ensure_ascii=False))


if __name__=='__main__':main()
