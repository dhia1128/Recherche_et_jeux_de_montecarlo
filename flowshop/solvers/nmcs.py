"""Nested Monte Carlo Search (Cazenave, 2009)."""
from .base import Solver


class NMCS(Solver):
    def __init__(self, *args, level=1, **kw):
        super().__init__(*args, **kw)
        self.level = level

    def nested(self, prefix, level):
        rest = [j for j in range(self.inst.n) if j not in set(prefix)]
        if level == 0:
            self.rng.shuffle(rest)
            seq = prefix + rest
            return self.evaluate(seq), seq
        best_v, best_s = float("inf"), None
        seq = prefix.copy()
        while len(seq) < self.inst.n:
            used = set(seq)
            for job in range(self.inst.n):
                if job in used:
                    continue
                v, s = self.nested(seq + [job], level - 1)
                if v < best_v:
                    best_v, best_s = v, s
            seq.append(best_s[len(seq)])      # suit la meilleure séquence mémorisée
        return best_v, best_s

    def run(self):
        while True:                           # relance tant qu'il reste du budget
            self.nested([], self.level)
