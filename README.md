# ProjetMetaheuristiquesRO

Projet de M2 TNSID dans le cadre du cours de Recherche Opérationnelle. L'objectif est de trouver une solution optimale ou approchée au problème ALP à l'aide de différentes heuristiques.

## Organisation

```text
alp/                      Code fonctionnel du projet
  main.py                 Menu de sélection et exécution des algorithmes
  constructive.py         Construction gloutonne d'une solution initiale
  local_search.py         Calcul des heures pour un ordre fixé et recherche locale
                          par déplacement d'un avion
  vns.py                  Recherche à voisinage variable par déplacement de k avions
  tabou_search.py         Recherche tabou
  instance.py             Lecture des instances au format OPL (.dat)
  feasibility.py          Vérification de la faisabilité d'une solution
  evaluation.py           Calcul du coût P1
data/                     Instances ALP au format .dat
lab/
  run_tests.py            Lancement de campagnes de tests et génération de CSV
  compare_CPLEX.py        Comparaison des résultats avec ceux de CPLEX
  CPLEX_result.csv        Résultats CPLEX de référence
test/                     Tests automatisés
run_all.sh                Lancement de campagnes pour m=1, m=2 et m=3
```

## Exécution

Depuis la racine du dépôt :

```bash
python -m alp.main
```

Le menu propose l'algorithme glouton, la recherche locale, la VNS ou la
recherche tabou. Les trois derniers partent de la solution gloutonne.
L'instance résolue est `data/airland1.dat` par défaut ; une autre peut être
choisie avec `--instance` (ou `-i`), par exemple
`python -m alp.main --instance data/airland8.dat`.
Le nombre de pistes (`m`) défini dans l'instance peut être remplacé avec
`--nb-pistes` (ou `-m`), par exemple `python -m alp.main --nb-pistes 3`.

Une solution est une affectation des avions aux pistes et un ordre
d'atterrissage sur chaque piste. Pour un ordre fixé, les heures sont calculées
par `local_search._planifier_piste` : chaque avion vise son heure cible T
(et non son heure au plus tôt E), puis les groupes d'avions en retard sont
avancés tant que cela réduit le coût. Ces heures sont optimales pour l'ordre
donné lorsque les séparations respectent l'inégalité triangulaire
(toutes les instances sauf airland8, où elles restent réalisables).

## Tests

Depuis la racine du dépôt :

```bash
python -m unittest discover -s test -v
```

## Campagnes de tests

Depuis la racine du dépôt, `lab/run_tests.py` propose deux modes :

```bash
# Lancer la recherche locale sur toutes les instances
python -m lab.run_tests --mode instances --algorithme 2

# Lancer tous les algorithmes sur airland1.dat
python -m lab.run_tests --mode algorithmes --instance airland1.dat
```

Le nombre de pistes des instances peut être remplacé pour toute la campagne
avec `--nb-pistes` (ou `-m`), par exemple
`python -m lab.run_tests --mode instances --algorithme 2 --nb-pistes 3`.

Les identifiants d'algorithme sont ceux du menu (`1` : Glouton, `2` :
Recherche locale, `3` : VNS, `4` : Tabou). Les résultats sont écrits par
défaut dans `lab/resultats.csv`. Le chemin peut être remplacé avec
`--sortie chemin/vers/resultats.csv`. Le CSV contient l'instance, le nombre de
pistes utilisé (`nb_pistes`), l'algorithme, le coût P1, le temps CPU
d'exécution en secondes et la faisabilité de la solution. La colonne `nb_pistes` se trouve
entre `instance` et `algorithme` et contient le nombre effectif de pistes,
après application éventuelle de `--nb-pistes`. Les campagnes suivantes
ajoutent leurs résultats à la fin du fichier sans répéter l'en-tête.
Un fichier dont l'en-tête ne correspond pas au format attendu est refusé pour
éviter de mélanger des colonnes incompatibles.
La colonne `temps_secondes` est écrite en décimal fixe (sans notation
scientifique) et reste convertible en flottant. La colonne `solution`
contient la solution sous forme JSON (`pistes` et `heures`), ou reste vide si
l'algorithme n'a trouvé aucune solution.
Une barre de progression est affichée dans le terminal pendant la campagne.
Si le mode ou une option est manquant ou inconnu, le lanceur avertit dans le
terminal et utilise le premier choix disponible. S'il n'y a pas d'instance ou
d'algorithme, il écrit tout de même un CSV vide (avec son en-tête).

Pour lancer tous les algorithmes sur toutes les instances successivement avec
`m=1`, `m=2` et `m=3`, exécuter `bash run_all.sh`. Le script produit
`lab/resultats_tous_m1.csv`, `lab/resultats_tous_m2.csv` et
`lab/resultats_tous_m3.csv`. Un chemin de base différent peut être fourni,
par exemple `bash run_all.sh lab/campagne.csv`.

## Comparaison avec CPLEX

`lab/CPLEX_result.csv` contient les solutions CPLEX du problème 1 (projet de
S8) au même format que les campagnes (`algorithme` = `CPLEX`). Une ligne sans
coût signifie que CPLEX n'a pas trouvé de solution. Pour airland2 avec 2
pistes, le fichier de solution du S8 contenait en réalité la solution du
problème 2, la ligne est donc laissée vide.

```bash
python -m lab.compare_CPLEX lab/resultats.csv
python -m lab.compare_CPLEX lab/resultats.csv --sortie lab/comparaison.csv
```

Pour chaque instance, nombre de pistes et algorithme, le script indique si le
coût P1 est identique, meilleur ou moins bon que celui de CPLEX (écart absolu
et en %), si la solution est la même (mêmes heures et même ordre sur chaque
piste, au numéro de piste près), le nombre d'avions atterrissant à la même
heure, les temps d'exécution et la faisabilité, puis un bilan par algorithme.