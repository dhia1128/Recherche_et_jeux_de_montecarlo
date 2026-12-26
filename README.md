# Flow Shop par Monte Carlo Search

    pip install -r requirements.txt
    python -m pytest
    python -m experiments.run --instances ta001 ta011 --seeds 10 --budget 100000
    python -m experiments.analyse results/results.csv

Ajouter `--objective tardiness` pour la tardiness totale.

Budget : nombre de séquences complètes évaluées. Les évaluations partielles
(NEH, insertions de l'IG) et le biais de GNRPA ne sont pas décomptés :
comparer aussi les temps de calcul.

Interface graphique : `streamlit run app.py`
