from functools import partial
from .classic import RandomSearch, NEH, SimulatedAnnealing, IteratedGreedy
from .uct import UCT
from .nmcs import NMCS
from .nrpa import NRPA

SOLVERS = {
    "random": RandomSearch,
    "neh": NEH,
    "sa": SimulatedAnnealing,
    "ig": IteratedGreedy,
    "uct": UCT,
    "nmcs1": partial(NMCS, level=1),
    "nmcs2": partial(NMCS, level=2),
    "nrpa": NRPA,
    "gnrpa": partial(NRPA, beta=1.0),
    # niveau 3 : 46**3 = 97 336 évaluations, adapté à un budget de 100 000
    "nrpa_l3": partial(NRPA, level=3, iterations=46),
    "gnrpa_l3": partial(NRPA, level=3, iterations=46, beta=1.0),
}
