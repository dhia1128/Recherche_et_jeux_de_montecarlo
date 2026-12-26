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
}
