"""UCT pour un jeu à un joueur : un coup = ajouter un job à la séquence."""
import math
from .base import Solver


class Node:
    __slots__ = ("children", "untried", "visits", "total")

    def __init__(self, untried):
        self.children, self.untried = {}, untried
        self.visits, self.total = 0, 0.0


class UCT(Solver):
    def __init__(self, *args, c=0.4, **kw):
        super().__init__(*args, **kw)
        self.c = c

    def run(self):
        jobs = list(range(self.inst.n))
        root = Node(jobs.copy())
        lo, hi = float("inf"), float("-inf")   # pour normaliser les coûts
        while True:
            node, seq, path = root, [], [root]
            # sélection
            while not node.untried and node.children:
                span = max(hi - lo, 1)
                log_n = math.log(node.visits)

                def ucb(item):
                    child = item[1]
                    mean = child.total / child.visits
                    reward = (hi - mean) / span        # 1 = meilleur
                    return reward + self.c * math.sqrt(log_n / child.visits)

                job, node = max(node.children.items(), key=ucb)
                seq.append(job)
                path.append(node)
            # expansion
            if node.untried:
                job = node.untried.pop(int(self.rng.integers(len(node.untried))))
                seq.append(job)
                used = set(seq)
                node.children[job] = Node([j for j in jobs if j not in used])
                node = node.children[job]
                path.append(node)
            # playout aléatoire
            used = set(seq)
            rest = [j for j in jobs if j not in used]
            self.rng.shuffle(rest)
            value = self.evaluate(seq + rest)
            lo, hi = min(lo, value), max(hi, value)
            # rétropropagation
            for nd in path:
                nd.visits += 1
                nd.total += value
