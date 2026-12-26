"""Instances de Flow Shop : générateur de Taillard (1993) et dates dues."""
from dataclasses import dataclass
import numpy as np

# nom: (n jobs, m machines, graine, meilleur makespan connu)
TAILLARD = {
    "ta001": (20, 5, 873654221, 1278),
    "ta002": (20, 5, 379008056, 1359),
    "ta003": (20, 5, 1866992158, 1081),
    "ta011": (20, 10, 587595453, 1582),
    "ta021": (20, 20, 479340445, 2297),
    "ta031": (50, 5, 1328042058, 2724),
    "ta041": (50, 10, 1958948863, 2991),
}


@dataclass
class Instance:
    name: str
    p: np.ndarray            # p[job, machine]
    due: np.ndarray          # dates dues (pour la tardiness)
    best_known: int | None = None

    @property
    def n(self):
        return self.p.shape[0]

    @property
    def m(self):
        return self.p.shape[1]


def _taillard_times(n, m, seed):
    """Générateur congruentiel de Taillard ; temps uniformes dans [1, 99]."""
    p = np.zeros((n, m), dtype=np.int64)
    for i in range(m):
        for j in range(n):
            k = seed // 127773
            seed = 16807 * (seed - k * 127773) - 2836 * k
            if seed < 0:
                seed += 2147483647
            p[j, i] = 1 + int(seed / 2147483647 * 99)
    return p


def make_instance(name, p, best_known=None, tau=None):
    """Dates dues d_j = tau * somme des durées du job (tau = 1 + n/(2m) par défaut)."""
    p = np.asarray(p, dtype=np.int64)
    n, m = p.shape
    tau = 1 + n / (2 * m) if tau is None else tau
    due = np.round(tau * p.sum(axis=1)).astype(np.int64)
    return Instance(name, p, due, best_known)


def taillard(name, tau=None):
    n, m, seed, best = TAILLARD[name]
    return make_instance(name, _taillard_times(n, m, seed), best, tau)
