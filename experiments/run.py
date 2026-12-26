"""python -m experiments.run --instances ta001 ta011 --seeds 10 --budget 100000"""
import argparse
import json
import pandas as pd
from flowshop import SOLVERS, taillard, TAILLARD

ap = argparse.ArgumentParser()
ap.add_argument("--instances", nargs="+", default=["ta001"], choices=list(TAILLARD))
ap.add_argument("--solvers", nargs="+", default=list(SOLVERS), choices=list(SOLVERS))
ap.add_argument("--seeds", type=int, default=10)
ap.add_argument("--budget", type=int, default=100_000)
ap.add_argument("--objective", default="makespan", choices=["makespan", "tardiness"])
ap.add_argument("--out", default="results/results.csv")
args = ap.parse_args()

# compilation Numba hors chronométrage
for solver in SOLVERS.values():
    solver(taillard("ta001"), budget=2, objective=args.objective).solve()

rows = []
for name in args.instances:
    inst = taillard(name)
    for label in args.solvers:
        for seed in range(1 if label == "neh" else args.seeds):
            r = SOLVERS[label](inst, budget=args.budget, seed=seed,
                               objective=args.objective).solve()
            rpd = None
            if args.objective == "makespan":
                rpd = 100 * (r.value - inst.best_known) / inst.best_known
            rows.append(dict(instance=name, solver=label, seed=seed, value=r.value,
                             rpd=rpd, evaluations=r.evaluations, time=r.time,
                             history=json.dumps(r.history)))
        print(name, label, "terminé", flush=True)
    pd.DataFrame(rows).to_csv(args.out, index=False)

df = pd.DataFrame(rows)
metric = "rpd" if args.objective == "makespan" else "value"
print(df.groupby(["instance", "solver"])[[metric, "time"]].mean().round(2))
