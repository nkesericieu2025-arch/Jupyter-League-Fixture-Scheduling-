"""Independent matrix MILP and saved-schedule validator (SciPy/HiGHS).

The course implementation is model.py (Pyomo). This independent implementation
checks the mathematics without importing Pyomo. It supports the same two stages
and simplified two-phase method. Execute from the project folder.
"""
import csv
import itertools
import json
import time
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parents[1]


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def load_data():
    def read(name):
        with (ROOT / 'data' / name).open(newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))
    teams = read('teams.csv')
    wishes = []
    for w in read('wishes_usecase.csv'):
        for r in range(1, 15) if w['round'] == 'all' else [int(w['round'])]:
            wishes.append(dict(id=f"{w['id']}-r{r}" if w['round'] == 'all' else w['id'],
                               rule=w['id'], type=w['type'], level=int(w['level']),
                               i=w['team_i'] or None, j=w['team_j'] or None, r=r,
                               stakeholder=w['stakeholder'], description=w['description'], group=''))
    return dict(teams=[t['code'] for t in teams], names={t['code']: t['name'] for t in teams},
                top=[t['code'] for t in teams if t['top'] == '1'],
                weights={int(w['level']): float(w['penalty']) for w in read('priority_weights.csv')},
                wishes=wishes)


def evaluate(matches, data):
    """Compute real violations directly from fixtures, independently of MILP v."""
    nr = 2 * (len(data['teams']) - 1)
    h = {(i, r): 0 for i in data['teams'] for r in range(1, nr + 1)}
    meets = set()
    top = set(data['top'])
    games = Counter()
    for i, j, r in matches:
        h[i, r] = 1
        meets.add((frozenset((i, j)), r))
        games[r] += int(i in top and j in top)
    violations = []
    for w in data['wishes']:
        i, j, r, k = w['i'], w['j'], w['r'], w['type']
        if k == 'A': amount = 1 - h[i, r]
        elif k == 'B': amount = h[i, r]
        elif k == 'C': amount = max(0, h[i, r] + h[j, r] - 1)
        elif k == 'D': amount = int((frozenset((i, j)), r) in meets)
        elif k == 'E': amount = max(0, games[r] - 1)
        else: raise ValueError(k)
        if amount:
            violations.append({**w, 'amount': amount, 'penalty': amount * data['weights'][w['level']]})
    breaks = sum(h[i, r] == h[i, r+1] for i in data['teams'] for r in range(1, nr))
    return sum(v['penalty'] for v in violations), breaks, violations, h


def validate(matches, data, mirror=True, max_run=2, edges=True):
    teams = data['teams']; nr = 2*(len(teams)-1); half = nr//2
    x = set(matches)
    failures = []
    if len(x) != len(matches) or len(x) != len(teams)*nr//2:
        failures.append('match count or duplicate fixture')
    for i in teams:
        for r in range(1, nr+1):
            if sum(r == k and i in (a,b) for a,b,k in x) != 1:
                failures.append(f'one match: {i}, {r}')
    for i,j in itertools.combinations(teams,2):
        for lo,hi in [(1,half),(half+1,nr)]:
            if sum({a,b}=={i,j} and lo<=r<=hi for a,b,r in x)!=1:
                failures.append(f'pair meeting: {i}, {j}, {lo}')
        if sum(a==i and b==j for a,b,r in x)!=1 or sum(a==j and b==i for a,b,r in x)!=1:
            failures.append(f'home balance: {i}, {j}')
    if mirror and any((j,i,r+half) not in x for i,j,r in x if r<=half):
        failures.append('mirror')
    _,_,_,h=evaluate(matches,data)
    for i in teams:
        if max_run and any(len({h[i,r+k] for k in range(max_run+1)})==1 for r in range(1,nr-max_run+1)):
            failures.append(f'maximum run: {i}')
        if edges and (h[i,1]==h[i,2] or h[i,nr-1]==h[i,nr]):
            failures.append(f'edge breaks: {i}')
    return failures


class MatrixModel:
    def __init__(self, data, wishes=None, fixed_home=None, hard_rules=(), mirror=True, max_run=2, edges=True):
        self.data = data; self.wishes = data['wishes'] if wishes is None else wishes
        T=data['teams']; nr=2*(len(T)-1); half=nr//2; self.nr=nr
        self.keys=[]; self.index={}; self.ub=[]
        def var(key,upper=1):
            self.index[key]=len(self.keys);self.keys.append(key);self.ub.append(upper)
        for i in T:
            for j in T:
                if i!=j:
                    for r in range(1,nr+1):var(('x',i,j,r))
        for i in T:
            for r in range(1,nr+1):var(('h',i,r))
        for i in T:
            for r in range(1,nr):var(('b',i,r))
        pairs=list(itertools.combinations(sorted(data['top']),2))
        for w,item in enumerate(self.wishes):var(('v',w),len(pairs) if item['type']=='E' else 1)
        self.ri=[];self.ci=[];self.coeff=[];self.lo=[];self.hi=[]
        def row(terms,lo=-np.inf,hi=np.inf):
            r=len(self.lo)
            for key,c in terms:
                self.ri.append(r);self.ci.append(self.index[key]);self.coeff.append(c)
            self.lo.append(lo);self.hi.append(hi)
        for i in T:
            for r in range(1,nr+1):
                row([(key,1) for j in T if j!=i for key in [('x',i,j,r),('x',j,i,r)]],1,1)
        for i,j in itertools.combinations(T,2):
            row([(key,1) for r in range(1,half+1) for key in [('x',i,j,r),('x',j,i,r)]],1,1)
            if not mirror:
                row([(key,1) for r in range(half+1,nr+1) for key in [('x',i,j,r),('x',j,i,r)]],1,1)
                row([(('x',i,j,r),1) for r in range(1,nr+1)],1,1)
                row([(('x',j,i,r),1) for r in range(1,nr+1)],1,1)
        if mirror:
            for i in T:
                for j in T:
                    if i!=j:
                        for r in range(1,half+1):row([(('x',i,j,r+half),1),(('x',j,i,r),-1)],0,0)
        for i in T:
            for r in range(1,nr+1):row([(('h',i,r),1)]+[(('x',i,j,r),-1) for j in T if j!=i],0,0)
            if max_run:
                for r in range(1,nr-max_run+1):row([(('h',i,r+k),1) for k in range(max_run+1)],1,max_run)
            for r in range(1,nr):
                b=('b',i,r);a=('h',i,r);c=('h',i,r+1)
                row([(b,1),(a,-1),(c,-1)],-1)
                row([(b,1),(a,1),(c,1)],1)
                row([(b,1),(a,-1),(c,1)],hi=1)
                row([(b,1),(a,1),(c,-1)],hi=1)
            if edges:
                row([(('b',i,1),1)],0,0);row([(('b',i,nr-1),1)],0,0)
        for w,item in enumerate(self.wishes):
            i,j,r,k=item['i'],item['j'],item['r'],item['type'];v=('v',w)
            if k=='A':row([(('h',i,r),1),(v,1)],1)
            elif k=='B':row([(('h',i,r),1),(v,-1)],hi=0)
            elif k=='C':row([(('h',i,r),1),(('h',j,r),1),(v,-1)],hi=1)
            elif k=='D':row([(('x',i,j,r),1),(('x',j,i,r),1),(v,-1)],hi=0)
            elif k=='E':row([(key,1) for a,c in pairs for key in [('x',a,c,r),('x',c,a,r)]]+[(v,-1)],hi=1)
            else:raise ValueError(k)
            if item['rule'] in hard_rules:row([(v,1)],0,0)
        for (i,r),value in (fixed_home or {}).items():row([(('h',i,r),1)],value,value)
        self.penalty=np.zeros(len(self.keys));self.breaks=np.zeros(len(self.keys))
        for w,item in enumerate(self.wishes):self.penalty[self.index['v',w]]=data['weights'][item['level']]
        for key,ix in self.index.items():
            if key[0]=='b':self.breaks[ix]=1
        self.A=coo_matrix((np.array(self.coeff,dtype=float),(self.ri,self.ci)),shape=(len(self.lo),len(self.keys))).tocsc()

    def solve(self, min_breaks=True, time_limit=60, seed=0):
        t=time.perf_counter();cons=LinearConstraint(self.A,np.array(self.lo),np.array(self.hi))
        opts=dict(time_limit=time_limit,mip_rel_gap=0,random_seed=seed,threads=1)
        def call(c,constraints):
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore',message='Unrecognized options detected')
                return milp(c,integrality=np.ones(len(self.keys)),bounds=Bounds(np.zeros(len(self.keys)),np.array(self.ub)),constraints=constraints,options=opts)
        one=call(self.penalty,cons);two=None;answer=one
        if one.status==0 and min_breaks:
            z=round(one.fun)
            pen=LinearConstraint(self.penalty[None,:],-np.inf,z+1e-6)
            two=call(self.breaks,[cons,pen])
            if two.x is not None:answer=two
        self.solution=answer.x
        status={0:'optimal',1:'time_limit',2:'infeasible',3:'unbounded',4:'solver_error'}
        out=dict(status=status.get(one.status,'unknown'),primary_optimal=one.status==0,
                 breaks_optimal=two.status==0 if two is not None else None,
                 penalty=None if answer.x is None else round(self.penalty@answer.x),
                 breaks=None if answer.x is None else round(self.breaks@answer.x),
                 seconds=round(time.perf_counter()-t,3),backend='SciPy/HiGHS',
                 primary_gap=None if one.x is None else float(getattr(one,'mip_gap',np.nan)))
        if two is not None:out['status']+=' / breaks: '+status.get(two.status,'unknown')
        return out

    def matches(self):
        if self.solution is None:return []
        return [(key[1],key[2],key[3]) for key,v in zip(self.keys,self.solution) if key[0]=='x' and v>0.5]


def solve_two_phase(data,seed=0,min_breaks=True,time_limit=60):
    t=time.perf_counter()
    wishes=[w for w in data['wishes'] if w['type'] in 'ABC']
    a=MatrixModel(data,wishes=wishes);r1=a.solve(min_breaks,time_limit,seed)
    if not r1['primary_optimal'] or a.solution is None:return None,dict(status='phase_1_not_optimal',penalty=None,breaks=None,seconds=round(time.perf_counter()-t,3))
    fixed={(k[1],k[2]):round(a.solution[ix]) for k,ix in a.index.items() if k[0]=='h'}
    b=MatrixModel(data,fixed_home=fixed);r2=b.solve(False,time_limit,seed);r2['seconds']=round(time.perf_counter()-t,3)
    return b,r2


if __name__=='__main__':
    d=load_data();m=MatrixModel(d);r=m.solve();matches=m.matches()
    errors=validate(matches,d)
    if errors:raise AssertionError(errors)
    pen,br,viol,h=evaluate(matches,d)
    assert pen==r['penalty'] and br==r['breaks']
    print(json.dumps(dict(solve=r,validation='passed',violations=[v['id'] for v in viol]),indent=2))
