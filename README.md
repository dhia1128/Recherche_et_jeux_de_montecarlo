# Flow Shop par Monte Carlo Search

Ordonnancement d'un flow shop de permutation (instances de Taillard) avec des
méthodes de Monte Carlo Search, comparées à des méthodes classiques à budget égal.
Deux objectifs : le makespan et la tardiness totale.

Projet du cours « Recherche et Jeux de Monte Carlo » (Tristan Cazenave),
Université Paris-Dauphine, campus de Tunis, 2ème année IASD, 2026–2027.

**Auteurs :** Arfaoui Dhia Eddine et Bellazreg Walid

## Liens

- **Application en ligne :** https://flow-shop-montecarlo-simulation-dhia-walid.streamlit.app/
- **Code source :** https://github.com/dhia1128/flow_shop_Montecarlo_simulation

## Installation

    git clone https://github.com/dhia1128/flow_shop_Montecarlo_simulation.git
    cd flow_shop_Montecarlo_simulation
    pip install -r requirements.txt
    python -m pytest

## Algorithmes

| Nom | Description |
|---|---|
| `uct` | UCT (arbre de recherche, constante c = 0,4) |
| `nmcs1`, `nmcs2` | Nested Monte Carlo Search, niveaux 1 et 2 |
| `nrpa`, `gnrpa` | NRPA et GNRPA (avec biais, beta = 1), niveau 2, 50 itérations |
| `nrpa_l3`, `gnrpa_l3` | Niveau 3, 46 itérations, prévus pour un budget d'environ 100 000 |
| `random`, `neh`, `sa`, `ig` | Références : aléatoire, NEH, recuit simulé, Iterated Greedy |

Le biais de GNRPA pénalise les jobs qui créent du temps mort sur les machines.
Avec beta = 0, GNRPA redevient NRPA.

**Budget** : nombre de séquences complètes évaluées. Les évaluations partielles
(NEH, insertions de l'IG) et le biais de GNRPA ne sont pas décomptés : comparer
aussi les temps de calcul.

## Expériences

    python -m experiments.run --instances ta001 ta011 --seeds 10 --budget 100000
    python -m experiments.analyse results/results.csv

Ajouter `--objective tardiness` pour la tardiness totale (utiliser `--out` pour
ne pas écraser `results/results.csv`). Les dates dues valent
d_j = tau × (somme des durées du job j), avec tau = 1 + n / (2m).

## Interface graphique

    streamlit run app.py

- **Comparaison** : choix de l'instance, de l'objectif, des algorithmes et des
  paramètres, puis tableau, courbes de convergence et diagramme de Gantt.
- **Simulation** : animation de l'atelier pour une solution, l'ordre NEH ou un ordre saisi.
- **À propos** : présentation du problème, schémas des méthodes Monte Carlo
  (valeurs d'exemple, pas des résultats) et concepts en interactif.

## Résultats (`results/results.csv`)

7 instances (ta001, ta002, ta003, ta011, ta021, ta031, ta041), 10 graines,
budget 100 000, objectif makespan. Écart moyen au meilleur makespan connu (RPD, %) :

| ig | sa | gnrpa_l3 | gnrpa | nrpa_l3 | nrpa | neh | nmcs2 | nmcs1 | uct | random |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.47 | 0.68 | 1.80 | 2.08 | 2.15 | 2.93 | 3.51 | 3.84 | 4.24 | 4.27 | 6.48 |

Lecture :

- Parmi les méthodes Monte Carlo, GNRPA niveau 3 a la meilleure moyenne, mais IG
  et SA restent meilleurs, et plus rapides.
- La différence entre GNRPA et NRPA n'est pas significative (Wilcoxon apparié sur
  7 instances, p ≈ 0,22 au niveau 2 et 0,30 au niveau 3). Le biais n'aide pas partout : sur ta021, GNRPA est
  nettement moins bon que NRPA.
- UCT et NMCS font en moyenne moins bien que NEH.

### Influence de beta (GNRPA niveau 3)

Même protocole ; beta = 0 correspond à NRPA. Données pour beta = 0,25, 0,5, 2 et 5
dans `results/beta.csv` (beta = 0 et 1 dans `results/results.csv`).

| beta | 0 | 0,25 | 0,5 | 1 | 2 | 5 |
|---|---|---|---|---|---|---|
| RPD moyen (%) | 2.15 | 2.03 | 1.83 | 1.80 | 1.82 | 3.23 |

Le meilleur beta dépend de l'instance : sur ta021, augmenter beta dégrade le résultat,
alors que sur ta003 il l'améliore.

Pour reproduire le tableau principal :

    python -m experiments.run --instances ta001 ta002 ta003 ta011 ta021 ta031 ta041 --seeds 10 --budget 100000

## Limites

- Aucun résultat n'est encore fourni pour la tardiness. Le biais de GNRPA ignore
  les dates dues et la température du recuit simulé n'est pas adaptée à cette échelle.
- Peu d'instances : les tests statistiques ont peu de puissance, et les p-values
  ne sont pas corrigées pour les comparaisons multiples.

## Structure

    flowshop/          instances, évaluation, solveurs (solvers/)
    experiments/       lancement des essais et analyse
    tests/             tests (pytest)
    results/           résultats et courbes
    app.py             interface Streamlit
    app_gantt.py       diagramme de Gantt
