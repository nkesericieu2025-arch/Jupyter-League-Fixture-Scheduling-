"""Check result files against actual saved fixtures, independently of solver v."""
import csv,json
from verify_independent import ROOT,load_data,evaluate,validate

def rows(path):
 with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def fixtures(path,data):
 inverse={name:code for code,name in data['names'].items()}
 return [(inverse[r['home']],inverse[r['away']],int(r['round'])) for r in rows(path)]

def main():
 data=load_data();out=ROOT/'results';checks=[]
 for row in rows(out/'whatif_summary.csv'):
  name=row['scenario'];matches=fixtures(out/f'scenario_{name}_schedule.csv',data)
  errors=validate(matches,data,max_run=3 if name=='allow_three' else 2,edges=name!='no_break_rule')
  assert not errors,(name,errors)
  pen,breaks,viol,_=evaluate(matches,data)
  assert pen==float(row['penalty_base_weights']),(name,pen)
  assert breaks==int(row['breaks']),(name,breaks)
  if name=='hard_W14':assert 'W14' not in {v['rule'] for v in viol}
  if name=='hard_W09_W10':assert not {'W09','W10'} & {v['rule'] for v in viol}
  checks.append(dict(scenario=name,structural_rules='passed',base_weight_penalty=pen,breaks=breaks))
 results=rows(out/'baseline_all_placements.csv');meta=json.loads((out/'baseline_metadata.json').read_text())
 filtered=[r for r in results if int(r['violated_L1'])==int(r['violated_L2'])==0]
 assert len(results)==40320 and len(filtered)==meta['physical_police']
 assert abs(sum(float(r['penalty']) for r in filtered)/len(filtered)-meta['careful_mean'])<1e-9
 assert not validate(fixtures(ROOT/'data'/'baseline_template.csv',data),data)
 final=dict(base_schedule='passed',whatif_checks=checks,baseline_exhaustive_average='passed',expanded_wishes=len(data['wishes']),notes='Objective checks use fixture evaluation; optimality statuses come from the independent MILP solves.')
 (out/'final_validation.json').write_text(json.dumps(final,indent=2))
 print('Validated all 8 saved what-if schedules and the exhaustive baseline summary.')

if __name__=='__main__':main()
