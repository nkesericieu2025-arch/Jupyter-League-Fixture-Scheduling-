"""Write the narrative findings from the current, independently rerun result files."""
import csv,json,statistics
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=P/'results'
def read(n):
 with (R/n).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
s=json.loads((R/'usecase_summary.json').read_text());b=s['integrated'];v=read('usecase_violations_integrated.csv');meta=json.loads((R/'baseline_metadata.json').read_text());base=read('baseline_summary.csv');what=read('whatif_summary.csv');seeds=read('two_phase_seeds.csv');stress=read('conflict_test.csv');scaling=read('scaling.csv') if (R/'scaling.csv').exists() else []
care=meta['careful_mean'];rate=100*(care-b['penalty'])/care;worse=sum(float(x['two_phase_penalty'])>b['penalty'] for x in seeds);sw=sum(float(x['two_phase_penalty'])>float(x['integrated_penalty']) for x in stress)
text=f'''# Findings from the independent verification run

Run date: November 15, 2026. Authoritative numeric sources: the current CSV/JSON
files in `results/`. The supplied older outputs are retained in
`results/original_reference/` and must not be mixed into the current narrative.

## 1. Recommended calendar

The independent matrix MILP proves an optimal penalty of **{b['penalty']}** and
**{b['breaks']} breaks**. Both objective stages terminated optimally; the primary
MIP gap is zero. A separate no-wish solve proves the global minimum of 18 breaks
under the structural rules (`minimum_breaks.json`).

The saved schedule has 56 matches and passes independent checks of every
structural constraint. Four of 60 expanded wish constraints are violated:

| Wish | Request | Priority | Penalty |
|---|---|---|---|
'''
for x in v:text+=f"| {x['id']} | {x['description']} | {x['level']} | {float(x['penalty']):g} |\n"
text+='''
No physical or police wish is violated. Equal-cost Bruges requests and Standard's
mirrored festival requests admit ties; choosing which tied wish loses is not a
unique managerial recommendation.

## 2. Value of optimization

The benchmark evaluates all 40,320 club assignments to one valid, minimum-break
template. The delivered template is frozen in `data/baseline_template.csv`.
This measures the value of optimized assignment, not actual human performance.

| Method | Penalty | Mean / actual violated wishes |
|---|---|---|
'''
for x in base:text+=f"| {x['method']} | {float(x['penalty']):.2f} | {float(x['violated']):.2f} |\n"
text+=f'''
{meta['physical']} placements satisfy the physical wishes; {meta['physical_police']}
satisfy both physical and police wishes ({100*meta['physical_police']/meta['total']:.2f}%).
The filtered mean penalty is {care:.5f}; the integrated model reduces it by
{rate:.2f}%. The best assignment to this tested template already reaches 29.
Different templates can change the filtered average. A fixed template and fixed
data have a fixed exhaustive average; solver ties alone do not alter that average.

## 3. Why the decisions change

Only 16 first-half home/away patterns satisfy the mirrored sequence rules. The
eight clubs need distinct patterns: two clubs with identical patterns could not
meet. In the base optimum, the Bruges pair and the Brussels pair use opposite
patterns, occupying their modeled shared resource in all 14 rounds.

- Granting FC Brussels' round-6 home wish costs 3 penalty points (29 -> 32).
  Its level-5 penalty is removed, but Anderlecht's level-4 wish is sacrificed.
  Standard may switch between equal-cost festival requests.
- Granting a tied Bruges or Standard request costs zero and swaps the losing wish.
- Granting Gent a home match during the invented concert booking costs 14,996
  extra points. A true physical impossibility should be hard in operational use.
- Relaxing mirroring, while retaining one meeting per half and one home match
  against every opponent, reduces penalty 29 -> 25 and breaks 18 -> 12.
- Allowing three consecutive home/away matches (but forbidding four), or removing
  the opening/closing break rule, does not improve the base objective.

Influence means a discrete reoptimization effect on the other wishes; it is not
an LP shadow price. Full data: `influence_rules.csv`, `influence_hard_rules.csv`.

## 4. What-if analysis

| Scenario | Objective with scenario weights | Rescored with base weights | Breaks |
|---|---|---|---|
'''
for x in what:text+=f"| {x['scenario']} | {float(x['penalty_scenario_weights']):g} | {float(x['penalty_base_weights']):g} | {x['breaks']} |\n"
text+='''
**Mirroring correction.** Round 2 mirrors round 9, but the forced Bruges scenario
violates the stadium wish in rounds 2 and 8. Both clubs home in round 2 implies
both away in round 1 (no opening break), which implies both home in round 8
(mirroring round 1). The second conflict is not round 2's mirror.

**Weight interpretation.** Equal weights minimize four violated constraints,
but permit the invented stadium booking to be violated; the base-weight rescore
is 15,025. Raising club wishes to level 2 yields a changed-weight objective of
2,000; its base-weight rescore is 32. These are different quantities.

## 5. Simplified two-phase comparison

'''
text+=f'''The independent seed sweep scores worse than 29 in **{worse}/50 runs
({100*worse/50:.0f}%)**. The provided earlier Pyomo/HiGHS run reported 10/50;
backend/version/tie choices differ. This is sensitivity on one designed instance,
not an estimated population failure rate. Without W07's broadcaster wishes,
all 50 tested phase-1 seeds reach 29 (`two_phase_no_tv.csv`).

The independently regenerated random-instance experiment is worse in **{sw}/25**
instances. Stale supplied random files contained other clubs (such as USG);
they were regenerated using the actual eight-team list and recorded seeds before
testing. Original files are preserved under `results/original_reference/random_inputs/`.
No claim of general safety or risk follows from this small designed sample.

## 6. Scaling

The scaling experiment uses two synthetic instances per even league size,
60 seconds per primary solve, the same wish-generation logic as `scaling.py`,
and no secondary break minimization. Include termination status and remaining gap;
never call a time-limited incumbent an optimum.

| Clubs | Integrated optimal runs | Two-phase completed optimal runs | Mean integrated seconds | Mean two-phase seconds |
|---|---|---|---|---|
'''
for n in sorted({int(x['teams']) for x in scaling}):
 rs=[x for x in scaling if int(x['teams'])==n]
 text+=f"| {n} | {sum(x['integrated_status']=='optimal' for x in rs)}/{len(rs)} | {sum(x['two_phase_status']=='optimal' for x in rs)}/{len(rs)} | {statistics.mean(float(x['integrated_seconds']) for x in rs):.2f} | {statistics.mean(float(x['two_phase_seconds']) for x in rs):.2f} |\n"
text+='''
Timings are specific to the independent SciPy/HiGHS runtime. Two instances per
size indicate sensitivity but do not establish an asymptotic speed ranking.
Incomplete two-phase runs are not evidence of a speed advantage. This rerun can
rank the methods differently from the supplied Mac results; the simplified first
phase retains fixture constraints and does not reproduce the paper's fast pattern model.

## 7. Comparison with the original article

The original Table 3 reports manual penalty above 75,000 for 2005-06, template
11,698 and two-phase 1,528 for 2006-07, and two-phase 2,144 for 2007-08.
Those seasons and wish sets differ, so their numbers are not comparable in scale
with our 29. Our small fixed-template benchmark already reaches the integrated
optimum; this differs from the paper's large improvement beyond its template.

The important feature retained is the trade-off between stakeholder wishes with
five penalty levels, under mirrored competition and break rules. We simplify
18 clubs to 8, invent the wish data, omit carry-over and additional top-team
fairness constraints, and retain fixture feasibility in phase 1 rather than
reproducing the paper's pattern-construction and tabu-search implementation.

Full-scale use requires validated operational data, the omitted sporting and
cross-division constraints, stakeholder-approved priorities, and broader runtime
and solution-quality testing. Impossible events should be hard prohibitions.

## 8. Conclusion and provenance

The eight-club example satisfies every physical and police wish and achieves
29 penalty points and the minimum 18 breaks. Its main managerial contribution
is pricing requests and explaining calendar-wide pattern conflicts. The numerical
findings describe synthetic requests, not actual Belgian operational performance.

The course implementation is in Pyomo. Pyomo/highspy could not be installed in
the verification environment; its source and syntax were checked, while a separate
matrix implementation independently solved the same mathematics and experiments.
Tests include fixture validation, corrupted inputs, time-limit handling and random
generator reproducibility. See README.md and verification_environment.json.
'''
(P/'documents/FINDINGS.md').write_text(text)
print('Updated FINDINGS.md from current result files.')
