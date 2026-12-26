"""NRPA (Rosin, 2011) et GNRPA avec biais (Cazenave, 2020).

Codage des coups :
  "successor" : poids[job précédent, job]  (ligne n = début de séquence)
  "position"  : poids[position, job]
Biais GNRPA : -beta * temps mort créé par le job / durée moyenne.
beta = 0 donne le NRPA classique.
"""
import numpy as np
from numba import njit
from .base import Solver


@njit(cache=True)
def _seed(s):
    np.random.seed(s)


@njit(cache=True)
def _walk(policy, p, beta, successor, seq, alpha, new_policy, sample):
    """sample=True : tire une séquence. Sinon : adapte new_policy vers seq."""
    n, m = p.shape
    scale = p.mean()
    used = np.zeros(n, dtype=np.bool_)
    c = np.zeros(m, dtype=np.int64)
    logits = np.zeros(n)
    prev = n
    for step in range(n):
        row = prev if successor else step
        top = -np.inf
        for j in range(n):
            if used[j]:
                continue
            score = policy[row, j]
            if beta != 0.0:
                t = c[0] + p[j, 0]
                idle = 0
                for i in range(1, m):
                    idle += max(0, t - c[i])
                    t = max(t, c[i]) + p[j, i]
                score -= beta * idle / scale
            logits[j] = score
            top = max(top, score)
        total = 0.0
        for j in range(n):
            if not used[j]:
                logits[j] = np.exp(logits[j] - top)
                total += logits[j]
        if sample:
            r = np.random.random() * total
            for j in range(n):
                if not used[j]:
                    choice = j
                    r -= logits[j]
                    if r <= 0:
                        break
            seq[step] = choice
        else:
            choice = seq[step]
            for j in range(n):
                if not used[j]:
                    new_policy[row, j] -= alpha * logits[j] / total
            new_policy[row, choice] += alpha
        used[choice] = True
        c[0] += p[choice, 0]
        for i in range(1, m):
            c[i] = max(c[i], c[i - 1]) + p[choice, i]
        prev = choice


class NRPA(Solver):
    def __init__(self, *args, level=2, iterations=50, alpha=1.0,
                 coding="successor", beta=0.0, **kw):
        super().__init__(*args, **kw)
        self.level, self.iterations, self.alpha = level, iterations, alpha
        self.successor, self.beta = coding == "successor", float(beta)

    def nrpa(self, level, policy):
        if level == 0:
            seq = np.zeros(self.inst.n, dtype=np.int64)
            _walk(policy, self.inst.p, self.beta, self.successor, seq,
                  0.0, policy, True)
            return self.evaluate(seq), seq
        policy = policy.copy()
        best_v, best_s = float("inf"), None
        for _ in range(self.iterations):
            v, s = self.nrpa(level - 1, policy)
            if v <= best_v:
                best_v, best_s = v, s
            new = policy.copy()
            _walk(policy, self.inst.p, self.beta, self.successor, best_s,
                  self.alpha, new, False)
            policy = new
        return best_v, best_s

    def run(self):
        _seed(self.seed)
        while True:
            self.nrpa(self.level, np.zeros((self.inst.n + 1, self.inst.n)))
