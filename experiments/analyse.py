"""python -m experiments.analyse results/results.csv"""
import json
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/results.csv")

for name, group in df.groupby("instance"):
    plt.figure(figsize=(8, 5))
    for solver, runs in group.groupby("solver"):
        if solver == "neh":
            plt.axhline(runs.value.mean(), ls="--", color="gray", label="neh")
            continue
        grid = np.unique(np.geomspace(1, runs.evaluations.max(), 200).astype(int))
        curves = []
        for h in runs.history:
            x, y = np.array(json.loads(h)).T
            curves.append(y[np.searchsorted(x, grid, side="right") - 1])
        plt.plot(grid, np.mean(curves, axis=0), label=solver)
    plt.xscale("log")
    plt.xlabel("évaluations")
    plt.ylabel("meilleure valeur (moyenne)")
    plt.title(name)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"results/convergence_{name}.png", dpi=150)
    plt.close()

df.boxplot(column="rpd" if df.rpd.notna().any() else "value", by="solver")
plt.savefig("results/comparaison.png", dpi=150)

# Wilcoxon apparié sur les moyennes par instance (utile à partir d'environ 6 instances)
table = df.groupby(["instance", "solver"]).value.mean().unstack()
if len(table) >= 6 and "nrpa" in table:
    for other in table.columns.drop("nrpa"):
        diff = table["nrpa"] - table[other]
        if (diff != 0).any():
            print(f"nrpa vs {other}: p = {wilcoxon(diff).pvalue:.4f}")
