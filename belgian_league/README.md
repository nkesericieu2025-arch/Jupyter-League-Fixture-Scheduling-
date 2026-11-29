# Scheduling the Belgian Soccer League

**Optimization I project - Pablo Garma, Adam Bajer, Kristian Spassov and Noa Keseric**

An eight-team mirrored double round-robin with 14 rounds, five types of invented
stakeholder wishes, weighted penalties, and a second objective minimizing breaks.
Based on Goossens and Spieksma (2009), *Interfaces* 39(2), 109-118.

## Submission contents

- `documents/Belgian_League_Poster.pdf`: A1 landscape poster.
- `documents/Mathematical_Formulation.pdf`: all sets, variables, equations and explanations.
- `documents/Results_and_Insights.pdf`: complete calendar, results, what-if analysis,
  comparison with the article, assumptions and conclusion.
- `scripts/model.py`: required Pyomo implementation and simplified two-phase variant.
- `data/`: teams, priority weights and wish CSVs; all wishes are invented.
  Stale supplied random files referred to other clubs; these were regenerated
  from the eight actual team codes and their recorded seeds.
- `results/`: independent rerun results used in the PDFs and documents/FINDINGS.md.
- `results/original_reference/`: original supplied results, retained for provenance;
  **do not mix their numbers with the current rerun**.
- `scripts/verify_independent.py`: separate SciPy/HiGHS matrix MILP and fixture validator.
- `scripts/reproduce_independent.py`: all independent experiments.
- `tests/test_verification.py`: regression tests.
- `scripts/create_documents.py` and `document_sources/`: editable document/figure generators.

The supplied original results reported the same optimum (29 points, 18 breaks).
Different optimal templates and solver tie choices can change a benchmark average
or the identities of unmet equal-priority wishes. The delivered benchmark is frozen
in `data/baseline_template.csv`, so its exhaustive average is reproducible. The independent rerun in
`results/` is the source for every number in the delivered documents.

## Requirements and setup

Use **Python 3.12 or newer**. Some original scripts use Python 3.12 f-string syntax.
Open a terminal **inside this folder**.

```bash
python -m venv .venv
```

Activate the environment (`.venv\Scripts\activate` on Windows,
`source .venv/bin/activate` on macOS/Linux), then:

```bash
python -m pip install -r requirements/requirements.txt
```

If you only need the independent verifier, `python -m pip install scipy==1.17.0`
is sufficient. The primary Pyomo code requires `pyomo` and `highspy`.

## Run the course implementation (Pyomo + HiGHS)

```bash
python scripts/run_usecase.py
python scripts/baseline.py
python scripts/whatif.py
python scripts/influence.py
python scripts/two_phase_seeds.py --runs 50
python scripts/conflict_test.py --sizes 20 40 60 80 120 --seeds 5
python scripts/scaling.py --sizes 6 8 10 12 14 16 18 --seeds 2 --time-limit 60
```

These scripts overwrite relevant `results/` files. Run the complete set before
updating documents to avoid mixing outputs from different implementations.
The base solve must report `optimal / breaks: optimal` before claiming both
objectives are optimal. Time-limited feasible solutions are not proven optima.

## Reproduce the independent verification used for this submission

Pyomo and highspy could not be installed in the verification environment. The
mathematics and analyses were therefore solved independently using SciPy 1.17.0's
bundled HiGHS backend. This **does not constitute an execution test of Pyomo**.
The Pyomo model was inspected against the equations, and its Python syntax checked.

```bash
python scripts/reproduce_independent.py --part all
PYTHONPATH=scripts python -m unittest discover -s tests -v
python scripts/audit_results.py
```

The individual parts are `core`, `seeds`, `stress` and `scaling`. Scaling uses
60 seconds per primary solve; the other experiments require proven optimality.
Timings and seed outcomes depend on backend/version/hardware and are not directly
comparable with the supplied Mac results. Seed experiments measure sensitivity on
this one instance, not a population failure probability. The tested environment
is recorded in `results/verification_environment.json`.

To rebuild PDFs and figures after the experiments:

```bash
python -m pip install -r requirements/requirements-docs.txt
python scripts/create_documents.py
python scripts/build_findings.py
```

## Data and wish format

`data/teams.csv` defines codes, club names, cities and top-team membership.
`data/priority_weights.csv` defines penalties 15000, 500, 20, 4, 1.
`data/wishes_usecase.csv` has 21 rules; expanding `round=all` gives 60 constraints.

| Type | Meaning | Violation constraint |
|---|---|---|
| A | Team i requests home in round r | h[i,r] >= 1-v |
| B | Team i requests away in round r | h[i,r] <= v |
| C | Two teams should not both host | h[i,r]+h[j,r] <= 1+v |
| D | Two teams should not meet | x[i,j,r]+x[j,i,r] <= v |
| E | At most one top-team fixture | top fixtures in round r <= 1+v |

All requests, including stadium/police restrictions, are soft in this teaching
model. To prohibit a violation absolutely, fix its violation variable to zero.
Requests must not be presented as documented historical facts. The eight clubs
are from the 2006-07 Belgian First Division; the selected top-team set is an
explicit modelling assumption.

## Interpretation safeguards

- Penalties under changed weights are also rescored under base weights; these
  are separate columns and must not be confused.
- The baseline is an exhaustive club assignment to **one** generated valid
  template, not observed manual scheduling performance.
- Round 2 mirrors round 9. Forcing both Bruges clubs home in round 2 can create
  another stadium conflict in a different round; that second conflict is not
  caused by both being home in the mirrored round.
- Removing a wish measures its opportunity cost, not a linear-programming
  shadow price. Do not call every costly wish a formally binding constraint.
- Two-phase phase 1 retains fixture feasibility and is simpler than the paper's
  pattern construction and tabu-search procedure.
- Eighteen-team synthetic timing tests use only two instances per size. Report
  statuses/gaps and avoid general speed or safety claims.

## Verification and assistance disclosure

The independent verifier checks every scheduled fixture, the hard rules, actual
wish violations and objective values. Tests also cover a corrupted mirror,
missing fixtures, impossible identical patterns and skipping secondary
optimization after a primary time limit. AI assistance was used to review and
revise code, independently verify results, and draft the documents; the group
should review the final content and follow its course disclosure requirements.

## Reference

Goossens, D., and Spieksma, F. (2009). Scheduling the Belgian Soccer League.
*Interfaces*, 39(2), 109-118. https://doi.org/10.1287/inte.1080.0402.
