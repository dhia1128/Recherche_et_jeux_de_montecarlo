"""Références : aléatoire, NEH, recuit simulé, Iterated Greedy."""
import math
from .base import Solver


class RandomSearch(Solver):
    def run(self):
        while True:
            self.evaluate(self.rng.permutation(self.inst.n))


class NEH(Solver):
    """Heuristique déterministe. Les évaluations partielles ne sont pas décomptées."""
    def insert_best(self, seq, job):
        candidates = [seq[:k] + [job] + seq[k:] for k in range(len(seq) + 1)]
        return min(candidates, key=self.cost)

    def construct(self):
        if self.objective == "makespan":   # charge totale décroissante
            order = sorted(range(self.inst.n), key=lambda j: -self.inst.p[j].sum())
        else:                              # date due la plus proche (EDD)
            order = sorted(range(self.inst.n), key=lambda j: self.inst.due[j])
        seq = []
        for j in order:
            seq = self.insert_best(seq, j)
        return seq

    def run(self):
        self.evaluate(self.construct())


class SimulatedAnnealing(Solver):
    """Voisinage par insertion, refroidissement géométrique, départ aléatoire."""
    def __init__(self, *args, t0=20.0, t_end=1.0, **kw):
        super().__init__(*args, **kw)
        self.t0, self.t_end = t0, t_end

    def run(self):
        cur = [int(j) for j in self.rng.permutation(self.inst.n)]
        value = self.evaluate(cur)
        alpha = (self.t_end / self.t0) ** (1 / max(1, self.budget))
        t = self.t0
        while True:
            cand = cur.copy()
            a, b = self.rng.choice(self.inst.n, 2, replace=False)
            cand.insert(int(b), cand.pop(int(a)))
            v = self.evaluate(cand)
            if v <= value or self.rng.random() < math.exp((value - v) / t):
                cur, value = cand, v
            t *= alpha


class IteratedGreedy(NEH):
    """Ruiz & Stützle (2007). Chaque position d'insertion testée compte."""
    def __init__(self, *args, d=4, temperature=0.4, **kw):
        super().__init__(*args, **kw)
        self.d, self.temperature = d, temperature

    def insert_counted(self, seq, job):
        """Insère job à la meilleure position, en respectant le budget."""
        best, best_v = None, float("inf")
        for k in range(len(seq) + 1):
            cand = seq[:k] + [job] + seq[k:]
            if len(cand) == self.inst.n:
                v = self.evaluate(cand)
            else:
                v = self.cost(cand)
            if v < best_v:
                best, best_v = cand, v
        return best, best_v

    def run(self):
        cur = self.construct()
        value = self.evaluate(cur)
        t = self.temperature * self.inst.p.mean() / 10
        while True:
            partial = cur.copy()
            removed = [partial.pop(int(self.rng.integers(len(partial))))
                       for _ in range(min(self.d, self.inst.n - 1))]
            for job in removed:
                partial, v = self.insert_counted(partial, job)
            # recherche locale par réinsertion
            improved = True
            while improved:
                improved = False
                for job in self.rng.permutation(self.inst.n):
                    rest = [x for x in partial if x != job]
                    cand, cv = self.insert_counted(rest, int(job))
                    if cv < v:
                        partial, v, improved = cand, cv, True
            if v <= value or self.rng.random() < math.exp((value - v) / t):
                cur, value = partial, v
