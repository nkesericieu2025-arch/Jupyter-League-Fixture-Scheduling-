"""Reproduce the project using the independent SciPy/HiGHS matrix model.

python reproduce_independent.py --part core
python reproduce_independent.py --part seeds
python reproduce_independent.py --part stress
python reproduce_independent.py --part scaling
python reproduce_independent.py --part all
"""
import argparse
import copy
import csv
import itertools
import json
import platform
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

import scipy
from verify_independent import ROOT, MatrixModel, evaluate, load_data, solve_two_phase, validate, write_csv

OUT=ROOT/'results'

def ensure(result):
    if not result.get('primary_optimal'):
        raise RuntimeError('Primary optimality not established: '+str(result))
    if result.get('breaks_optimal') is False:
        raise RuntimeError('Secondary optimality not established: '+str(result))

def solve(data, **kwargs):
    m=MatrixModel(data, **kwargs);r=m.solve();ensure(r)
    errors=validate(m.matches(),data,mirror=kwargs.get('mirror',True),max_run=kwargs.get('max_run',2),edges=kwargs.get('edges',True))
    if errors:raise AssertionError(errors)
    return m,r

def schedule(m,d):
    return [dict(round=r,home=d['names'][i],away=d['names'][j],top_match=int(i in d['top'] and j in d['top'])) for i,j,r in sorted(m.matches(),key=lambda x:(x[2],x[0]))]

def core():
    d=load_data();m,r=solve(d);matches=m.matches();pen,br,viol,h=evaluate(matches,d)
    m2,r2=solve_two_phase(d);ensure(r2)
    write_csv(OUT/'usecase_schedule.csv',schedule(m,d))
    write_csv(OUT/'usecase_violations_integrated.csv',viol)
    write_csv(OUT/'usecase_violations_two_phase.csv',evaluate(m2.matches(),d)[2])
    patterns={d['names'][i]:''.join('H' if h[i,k] else 'A' for k in range(1,15)) for i in d['teams']}
    (OUT/'usecase_summary.json').write_text(json.dumps(dict(integrated=r,two_phase=r2,patterns_integrated=patterns),indent=2))
    print('Core:',r,flush=True)
    # Prove the minimum number of breaks separately, with no wishes.
    empty={**d,'wishes':[]};blank,lower=solve(empty)
    (OUT/'minimum_breaks.json').write_text(json.dumps(lower,indent=2))
    # Enumerate every club-to-slot assignment for one solver-generated template.
    template_matches=blank.matches()
    frozen=ROOT/'data'/'baseline_template.csv'
    if frozen.exists():
        inv={name:code for code,name in d['names'].items()}
        with frozen.open(newline='',encoding='utf-8') as f:
            template_matches=[(inv[z['home']],inv[z['away']],int(z['round'])) for z in csv.DictReader(f)]
        if validate(template_matches,d):raise AssertionError('Frozen benchmark template is invalid')
    placements=[]
    for perm in itertools.permutations(d['teams']):
        mapping=dict(zip(d['teams'],perm));mapped=[(mapping[i],mapping[j],k) for i,j,k in template_matches]
        value,_,vv,_=evaluate(mapped,d);cnt=Counter(v['level'] for v in vv)
        placements.append(dict(placement=' '.join(perm),penalty=int(value),violated=len(vv),**{f'violated_L{k}':cnt[k] for k in range(1,6)}))
    careful=[p for p in placements if p['violated_L1']==p['violated_L2']==0]
    physical=[p for p in placements if p['violated_L1']==0]
    def avg(rows):return statistics.mean(p['penalty'] for p in rows)
    best=min(placements,key=lambda x:x['penalty'])
    rows=[dict(method='Random assignment to one valid template (mean)',penalty=round(avg(placements),6),violated=round(statistics.mean(p['violated'] for p in placements),6),placements=len(placements)),
          dict(method='Assignments satisfying L1/L2 wishes (mean)',penalty=round(avg(careful),6),violated=round(statistics.mean(p['violated'] for p in careful),6),placements=len(careful)),
          dict(method='Best assignment to the same template',penalty=best['penalty'],violated=best['violated'],placements=1),
          dict(method='Integrated optimum',penalty=pen,violated=len(viol),placements=1)]
    write_csv(OUT/'baseline_summary.csv',rows);write_csv(OUT/'baseline_all_placements.csv',placements)
    write_csv(OUT/'baseline_template.csv',[dict(round=k,home=d['names'][i],away=d['names'][j],top_match=int(i in d['top'] and j in d['top'])) for i,j,k in sorted(template_matches,key=lambda x:(x[2],x[0]))])
    (OUT/'baseline_metadata.json').write_text(json.dumps(dict(total=len(placements),physical=len(physical),physical_police=len(careful),careful_mean=avg(careful),backend='SciPy/HiGHS',template='baseline_template.csv',interpretation='Illustrative assignment baselines, not observed human performance.'),indent=2))
    print('Baseline:',rows,flush=True)
    # What-if scenarios; report actual violations under unchanged base weights.
    what=[];scenarios=['base','hard_W14','hard_W09_W10','clubs_level2','tv_level1','equal_weights','allow_three','no_break_rule']
    for name in scenarios:
        alt=copy.deepcopy(d);kwargs={}
        if name=='hard_W14':kwargs['hard_rules']={'W14'}
        if name=='hard_W09_W10':kwargs['hard_rules']={'W09','W10'}
        if name=='clubs_level2':
            for w in alt['wishes']:
                if w['stakeholder']=='Club':w['level']=2
        if name=='tv_level1':
            for w in alt['wishes']:
                if w['rule']=='W07':w['level']=1
        if name=='equal_weights':alt['weights']={k:1 for k in alt['weights']}
        if name=='allow_three':kwargs['max_run']=3
        if name=='no_break_rule':kwargs['edges']=False
        mm,rr=solve(alt,**kwargs);bp,bb,vv,_=evaluate(mm.matches(),d)
        cnt=Counter(v['level'] for v in vv)
        what.append(dict(scenario=name,status=rr['status'],penalty_scenario_weights=rr['penalty'],penalty_base_weights=bp,violated=len(vv),**{f'L{k}':cnt[k] for k in range(1,6)},breaks=bb,violated_wishes=' '.join(v['id'] for v in vv)))
        write_csv(OUT/f'scenario_{name}_schedule.csv',schedule(mm,d))
        print('What-if',name,rr['penalty'],bp,flush=True)
    write_csv(OUT/'whatif_summary.csv',what)
    # Influence and price of every violated wish.
    influence=[];viol_rules={v['rule'] for v in viol}
    for rule in sorted({w['rule'] for w in d['wishes']}):
        ww=[w for w in d['wishes'] if w['rule']!=rule]
        reduced={**d,'wishes':ww};_,rr=solve(reduced)
        own=sum(v['penalty'] for v in viol if v['rule']==rule)
        price=''
        if rule in viol_rules:
            _,forced=solve(d,hard_rules={rule});price=forced['penalty']-pen
        influence.append(dict(rule=rule,violated_in_optimum=int(rule in viol_rules),influence_on_others=pen-own-rr['penalty'],price_to_grant=price))
    write_csv(OUT/'influence_rules.csv',influence)
    hard=[]
    for name,kw in [('mirrored second half',dict(mirror=False)),('max two home/away in a row',dict(max_run=3)),('no break at start/end',dict(edges=False))]:
        mm,rr=solve(d,**kw);hard.append(dict(hard_rule_relaxed=name,penalty=rr['penalty'],gain=pen-rr['penalty'],breaks=rr['breaks']))
    write_csv(OUT/'influence_hard_rules.csv',hard)
    valid=[]
    for first in itertools.product([1,0],repeat=7):
        full=list(first)+[1-v for v in first]
        if full[0]==full[1] or full[-2]==full[-1] or any(len(set(full[k:k+3]))==1 for k in range(12)):continue
        pat=''.join('H' if x else 'A' for x in first)
        valid.append(dict(pattern=pat,used_by=', '.join(name for name,s in patterns.items() if s[:7]==pat)))
    write_csv(OUT/'valid_patterns.csv',valid)
    scarcity=[]
    for k in range(1,15):scarcity.append(dict(round=k,home_slots=4,bruges_stadium_used=h['CLU',k]+h['CER',k],brussels_home_matches=h['AND',k]+h['FCB',k],top_matches=sum(i in d['top'] and j in d['top'] and r==k for i,j,r in matches)))
    write_csv(OUT/'scarcity.csv',scarcity)
    print('Core experiments finished; valid patterns',len(valid),'minimum breaks',lower['breaks'],flush=True)


def seeds():
    d=load_data();m,r=solve(d);rows=[]
    for seed in range(1,51):
        _,rr=solve_two_phase(d,seed=seed);ensure(rr)
        rows.append(dict(seed=seed,two_phase_penalty=rr['penalty'],integrated_penalty=r['penalty'],status=rr['status']))
        if seed%10==0:print('Seed sweep',seed,'of 50',flush=True)
    write_csv(OUT/'two_phase_seeds.csv',rows)
    # Isolate the effect of broadcaster wishes.
    d2={**d,'wishes':[w for w in d['wishes'] if w['rule']!='W07']};no_tv=[]
    for seed in range(1,51):
        _,rr=solve_two_phase(d2,seed=seed);ensure(rr);no_tv.append(dict(seed=seed,penalty=rr['penalty']))
    write_csv(OUT/'two_phase_no_tv.csv',no_tv)
    print('Two-phase distribution',dict(Counter(x['two_phase_penalty'] for x in rows)),flush=True)


def stress():
    d=load_data();rows=[]
    for n in [20,40,60,80,120]:
        for seed in range(1,6):
            path=ROOT/'data'/'random'/f'wishes_n{n}_seed{seed}.csv'
            with path.open(newline='') as f:source=list(csv.DictReader(f))
            add=[dict(id=w['id'],rule=w['id'],type=w['type'],level=int(w['level']),i=w['team_i'] or None,j=w['team_j'] or None,r=int(w['round']),stakeholder=w['stakeholder'],description=w['description'],group=w.get('conflict_group','')) for w in source]
            alt={**d,'wishes':d['wishes']+add};mm=MatrixModel(alt);rr=mm.solve(False);ensure(rr)
            _,tp=solve_two_phase(alt,min_breaks=False);ensure(tp)
            rows.append(dict(n_random=n,seed=seed,integrated_penalty=rr['penalty'],two_phase_penalty=tp['penalty'],integrated_status=rr['status'],two_phase_status=tp['status']))
            print('Stress',n,seed,rr['penalty'],tp['penalty'],flush=True)
    write_csv(OUT/'conflict_test.csv',rows)


def scaling():
    rows=[]
    for n in [6,8,10,12,14,16,18]:
        for seed in [1,2]:
            rng=random.Random(seed);T=[f'T{k:02d}' for k in range(1,n+1)];nr=2*(n-1);w=[]
            def add(rule,typ,lvl,i,j,r):w.append(dict(id=f'{rule}-r{r}',rule=rule,type=typ,level=lvl,i=i,j=j,r=r,stakeholder='',description='',group=''))
            for r in range(1,nr+1):
                add('stadium','C',1,T[0],T[1],r);add('police','C',2,T[2],T[3],r);add('tv','E',3,None,None,r)
            for k in range(5*n):
                typ=rng.choice('AABBCD');i,j=rng.sample(T,2);add(f'R{k}',typ,rng.choice([2,3,4,4,5,5]),i,j if typ in 'CD' else None,rng.randint(1,nr))
            d=dict(teams=T,names={i:i for i in T},top=T[:4],weights={1:15000,2:500,3:20,4:4,5:1},wishes=w)
            mm=MatrixModel(d);rr=mm.solve(False,time_limit=60)
            _,tp=solve_two_phase(d,min_breaks=False,time_limit=60)
            rows.append(dict(teams=n,rounds=nr,seed=seed,binary_vars=len(mm.keys)-len(w),wish_constraints=len(w),integrated_status=rr['status'],integrated_penalty=rr['penalty'],integrated_gap=rr['primary_gap'],integrated_seconds=rr['seconds'],two_phase_status=tp['status'],two_phase_penalty=tp['penalty'],two_phase_seconds=tp['seconds']))
            write_csv(OUT/'scaling.csv',rows)
            print('Scaling',n,seed,rr['status'],rr['seconds'],'s; two-phase',tp['seconds'],'s',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--part',choices=['core','seeds','stress','scaling','all'],default='core');a=ap.parse_args()
    OUT.mkdir(exist_ok=True)
    for part in ['core','seeds','stress','scaling'] if a.part=='all' else [a.part]:globals()[part]()
    (OUT/'verification_environment.json').write_text(json.dumps(dict(python=sys.version,scipy=scipy.__version__,platform=platform.platform(),backend='SciPy/HiGHS',date='2026-11-15',note='Pyomo/highspy could not be installed in this environment; matrix MILP solved independently.'),indent=2))
