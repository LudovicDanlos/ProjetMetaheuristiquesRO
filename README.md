# ProjetMetaheuristiquesRO

Projet de M2 TNSID dans le cadre du cours de Recherche Opérationnelle. L'objectif est de trouver une solution optimale ou approchée au problème ALP à l'aide de différentes heuristiques.

## Organisation

```text
alp/                      Code fonctionnel du projet
  main.py                 Menu de sélection et exécution des algorithmes
  constructive.py         Construction gloutonne d'une solution initiale
  local_search.py         Recherche locale par déplacement d'un avion
  vns.py                  Recherche à voisinage variable par déplacement de k avions
  instance.py             Lecture des instances au format OPL (.dat)
  feasibility.py          Vérification de la faisabilité d'une solution
  evaluation.py           Calcul du coût P1
data/                     Instances ALP au format .dat
test/                     Tests automatisés
```

## Exécution

Depuis la racine du dépôt :

```bash
python -m alp.main
```

Le menu propose l'algorithme glouton ou la recherche locale. Cette dernière
utilise la solution gloutonne comme point de départ.

## Tests

Depuis la racine du dépôt :

```bash
python -m unittest discover -s test -v
```

## Progression

| État | Étape |
|---|---|
| ✅ | 1. Formuler le problème (reprendre toute ou partie de la formulation de l’année dernière) |
| ✅ | 2. Concevoir et implémenter la lecture et la représentation des données (classes, méthodes, attributs; etc) |
| ✅ | 3. Implémenter une procédure (ou une classe) qui permet de vérifier si une solution est réalisable ou non |
| ✅ | 4. Implémenter une procédure/algo qui permet de construire une solution initiale (algo glouton) |
| ✅ | 5. Implémenter une procédure/algo de Recherche Locale + récupérer résultats d’expérience |
| ✅ | 6. Implémenter la procédure/algo VNS + récupérer résultats d’expérience |
| ❌ | 7. Implémenter la procédure/algo TS + récupérer résultats d’expérience |
| ❌ | 8. Faire le ptn de rapport (Description de l’implémentation des données et des algos, résultats de tests, analyses, conclusion etc) |
| ❌ | 9. Festoyer |

Sur l'instance `airland1.dat`, la recherche locale réduit le coût P1 de 3990
(solution gloutonne) à 2110.

> ### Palette
> ✅ ❌ ⏳

### TODO
