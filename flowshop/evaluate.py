"""Évaluation d'une séquence (complète ou partielle) en O(n*m)."""
import numpy as np
from numba import njit


@njit(cache=True)
def makespan(seq, p):
    c = np.zeros(p.shape[1], dtype=np.int64)
    for j in seq:
        c[0] += p[j, 0]
        for i in range(1, p.shape[1]):
            c[i] = max(c[i], c[i - 1]) + p[j, i]
    return c[-1]


@njit(cache=True)
def total_tardiness(seq, p, due):
    c = np.zeros(p.shape[1], dtype=np.int64)
    total = 0
    for j in seq:
        c[0] += p[j, 0]
        for i in range(1, p.shape[1]):
            c[i] = max(c[i], c[i - 1]) + p[j, i]
        total += max(0, c[-1] - due[j])
    return total
