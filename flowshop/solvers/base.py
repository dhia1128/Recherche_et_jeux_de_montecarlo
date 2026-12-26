"""Interface commune : même objectif, même budget, même historique."""
import time
from dataclasses import dataclass
import numpy as np
from ..evaluate import makespan, total_tardiness


class BudgetExhausted(Exception):
    pass


@dataclass
class Result:
    sequence: list
    value: int
    evaluations: int
    time: float
    history: list          # [(évaluation, meilleure valeur), ...]


class Solver:
    def __init__(self, instance, budget=10_000, seed=0, objective="makespan"):
        if objective not in ("makespan", "tardiness"):
            raise ValueError(objective)
        self.inst, self.budget, self.objective = instance, budget, objective
        self.rng = np.random.default_rng(seed)
        self.seed = seed

    def cost(self, seq):
        seq = np.asarray(seq, dtype=np.int64)
        if self.objective == "makespan":
            return int(makespan(seq, self.inst.p))
        return int(total_tardiness(seq, self.inst.p, self.inst.due))

    def evaluate(self, seq):
        """Évalue une permutation COMPLÈTE, consomme 1 unité de budget."""
        if self.count >= self.budget:
            raise BudgetExhausted
        value = self.cost(seq)
        self.count += 1
        if value < self.best_value:
            self.best_value = value
            self.best_seq = [int(j) for j in seq]
            self.history.append((self.count, value))
        return value

    def solve(self):
        self.count, self.history = 0, []
        self.best_value, self.best_seq = float("inf"), None
        start = time.perf_counter()
        try:
            self.run()
        except BudgetExhausted:
            pass
        return Result(self.best_seq, self.best_value, self.count,
                      time.perf_counter() - start, self.history)

    def run(self):
        raise NotImplementedError
