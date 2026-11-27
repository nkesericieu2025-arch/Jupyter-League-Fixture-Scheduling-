# Changes in the completed submission

- Kept the Pyomo course implementation; protected stage 2 from unproved primary optima.
- Made single-threaded solver seed defaults explicit and propagated the seed to phase 2.
- Made influence.py genuinely allow three but forbid four consecutive home/away games.
- Regenerated stale random wishes with the actual eight clubs and fixed generator state leakage.
- Independently solved the matrix MILP, all eight what-if cases, 50-seed sweeps with and without TV wishes, 25 generated instances, and two scaling instances per size 6-18.
- Froze the benchmark template for reproducible exhaustive assignment averages.
- Corrected the Bruges mirroring explanation and separated scenario objectives from base-weight rescores.
- Retained supplied results separately and updated every final numerical claim from current reruns.
- Added a poster, full formulation, supporting report, figures, tests, fixture audit and reproducible document sources.
- Verification limitation: Pyomo/highspy could not be installed here; Pyomo source/syntax were reviewed, and numerical validation used independent SciPy/HiGHS.
