import numpy as np
import pytest
from flowshop import SOLVERS, taillard
from flowshop.evaluate import makespan, total_tardiness
from flowshop.instance import make_instance


def test_evaluation_a_la_main():
    inst = make_instance("mini", [[3, 2], [1, 4]])
    seq = np.array([0, 1])
    assert makespan(seq, inst.p) == 9
    assert total_tardiness(seq, inst.p, np.array([4, 8])) == 2


@pytest.mark.parametrize("label", list(SOLVERS))
def test_solveurs(label):
    inst = taillard("ta001")
    r = SOLVERS[label](inst, budget=500, seed=1).solve()
    assert sorted(r.sequence) == list(range(inst.n))
    assert r.value == makespan(np.array(r.sequence), inst.p)
    assert r.evaluations <= 500
    assert r.value >= inst.best_known
