"""Compare un fichier de résultats de nos algorithmes avec les résultats CPLEX.

Usage, depuis la racine du dépôt :

    python -m lab.compare_CPLEX lab/resultats.csv
    python -m lab.compare_CPLEX lab/resultats.csv --sortie lab/comparaison.csv

Les deux fichiers ont le format produit par lab/run_tests.py (instance,
nb_pistes, algorithme, cout_p1, temps_secondes, solution, faisable). Pour
chaque ligne de résultats, la configuration CPLEX de même instance et de même
nombre de pistes est recherchée, puis on indique :
  - si le coût P1 est identique, meilleur ou moins bon que celui de CPLEX, et
    l'écart (absolu et en %) ;
  - si la solution est la même : mêmes heures d'atterrissage et même ordre sur
    chaque piste (les pistes étant interchangeables, leur numéro est ignoré) ;
  - le nombre d'avions atterrissant à la même heure que dans CPLEX ;
  - les temps d'exécution et la faisabilité des deux solutions.
Un bilan par algorithme est affiché à la fin.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path


CHEMIN_CPLEX = Path(__file__).resolve().parent / "CPLEX_result.csv"
COLONNES = ("instance", "nb_pistes", "algorithme", "cout_p1",
            "temps_secondes", "solution", "faisable")
# Deux coûts sont considérés égaux à cette tolérance relative près.
TOLERANCE = 1e-6

# Les solutions JSON des grandes instances dépassent la limite par défaut.
csv.field_size_limit(2**31 - 1)


def _lire(chemin):
    """Lit un CSV de résultats et retourne la liste de ses lignes."""
    chemin = Path(chemin)
    if not chemin.is_file():
        raise SystemExit(f"Fichier introuvable : {chemin}")
    with chemin.open(encoding="utf-8", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
        if manquantes:
            raise SystemExit(
                f"{chemin} : colonne(s) manquante(s) : {', '.join(manquantes)}"
            )
        return list(lecteur)


def _nombre(texte):
    """Convertit une cellule en flottant, ou None si elle est vide."""
    return float(texte) if texte not in ("", None) else None


def _solution(texte):
    """Retourne (pistes, heures) depuis la colonne JSON, ou None si vide."""
    if not texte:
        return None
    contenu = json.loads(texte)
    heures = {int(avion): heure for avion, heure in contenu["heures"].items()}
    return contenu["pistes"], heures


def _cle_instance(ligne):
    """Tri naturel : airland2 avant airland10, puis nombre de pistes."""
    numero = re.search(r"\d+", ligne["instance"])
    return (int(numero.group()) if numero else 0, ligne["instance"],
            int(ligne["nb_pistes"]))


def _comparer_couts(cout, cout_cplex):
    """Retourne (statut, écart absolu, écart en %) entre deux coûts."""
    if cout_cplex is None:
        return "pas de CPLEX", None, None
    if cout is None:
        return "pas de sol.", None, None

    ecart = cout - cout_cplex
    if abs(ecart) <= TOLERANCE * max(1.0, abs(cout_cplex)):
        statut, ecart = "identique", 0.0
    elif ecart < 0:
        statut = "meilleur"
    else:
        statut = "moins bon"

    ecart_pct = ecart / cout_cplex * 100 if cout_cplex > 0 else None
    if cout_cplex == 0 and ecart == 0:
        ecart_pct = 0.0
    return statut, ecart, ecart_pct


def _comparer_solutions(solution, solution_cplex):
    """Retourne (statut, nombre d'heures égales, nombre d'avions)."""
    if solution is None or solution_cplex is None:
        return "-", None, None

    pistes, heures = solution
    pistes_cplex, heures_cplex = solution_cplex
    heures_egales = sum(
        1 for avion, heure in heures_cplex.items()
        if avion in heures and heures[avion] == heure
    )
    nb_avions = len(heures_cplex)

    # Les pistes sont interchangeables : on compare les ordres sans tenir
    # compte du numéro de piste (ni des pistes vides).
    memes_ordres = (sorted(tuple(p) for p in pistes if p)
                    == sorted(tuple(p) for p in pistes_cplex if p))
    memes_heures = heures_egales == nb_avions and len(heures) == nb_avions

    if memes_ordres and memes_heures:
        statut = "identique"
    elif memes_ordres:
        statut = "meme ordre"
    elif memes_heures:
        statut = "memes heures"
    else:
        statut = "differente"
    return statut, heures_egales, nb_avions


def comparer(chemin_resultats, chemin_cplex=CHEMIN_CPLEX):
    """Compare chaque ligne de résultats avec la ligne CPLEX correspondante."""
    cplex = {
        (ligne["instance"], int(ligne["nb_pistes"])): ligne
        for ligne in _lire(chemin_cplex)
    }

    # Une seule ligne par (instance, pistes, algorithme) : la dernière, les
    # campagnes successives ajoutant leurs résultats à la fin du fichier.
    resultats = {}
    for ligne in _lire(chemin_resultats):
        if ligne["algorithme"] == "CPLEX":
            continue
        cle = (ligne["instance"], int(ligne["nb_pistes"]), ligne["algorithme"])
        if cle in resultats:
            print(f"Attention : plusieurs lignes pour {cle}, la dernière est "
                  "utilisée.", file=sys.stderr)
        resultats[cle] = ligne

    ordre_algorithmes = list(dict.fromkeys(cle[2] for cle in resultats))
    lignes = sorted(
        resultats.values(),
        key=lambda l: (_cle_instance(l), ordre_algorithmes.index(l["algorithme"])),
    )

    comparaisons = []
    for ligne in lignes:
        ref = cplex.get((ligne["instance"], int(ligne["nb_pistes"])), {})
        cout = _nombre(ligne["cout_p1"])
        cout_cplex = _nombre(ref.get("cout_p1"))
        statut_cout, ecart, ecart_pct = _comparer_couts(cout, cout_cplex)
        statut_solution, heures_egales, nb_avions = _comparer_solutions(
            _solution(ligne["solution"]), _solution(ref.get("solution"))
        )
        comparaisons.append({
            "instance": ligne["instance"],
            "nb_pistes": int(ligne["nb_pistes"]),
            "algorithme": ligne["algorithme"],
            "cout_p1": cout,
            "cout_cplex": cout_cplex,
            "statut_cout": statut_cout,
            "ecart": ecart,
            "ecart_pct": ecart_pct,
            "statut_solution": statut_solution,
            "heures_egales": heures_egales,
            "nb_avions": nb_avions,
            "temps": _nombre(ligne["temps_secondes"]),
            "temps_cplex": _nombre(ref.get("temps_secondes")),
            "faisable": ligne["faisable"] == "True",
            "faisable_cplex": ref.get("faisable") == "True",
        })
    return comparaisons


def _fmt(valeur, format_=".2f", vide="-"):
    return vide if valeur is None else format(valeur, format_)


def afficher(comparaisons):
    """Affiche le tableau de comparaison puis un bilan par algorithme."""
    colonnes = (
        ("Instance", 14), ("m", 2), ("Algorithme", 17), ("Cout P1", 10),
        ("CPLEX", 10), ("Ecart", 9), ("Ecart %", 8), ("Cout", 12),
        ("Solution", 13), ("Heures =", 9), ("Temps (s)", 10),
        ("CPLEX (s)", 10), ("Faisable", 9),
    )
    entete = " ".join(f"{nom:<{largeur}}" for nom, largeur in colonnes)
    print(entete)
    print("-" * len(entete))

    for c in comparaisons:
        heures = ("-" if c["heures_egales"] is None
                  else f"{c['heures_egales']}/{c['nb_avions']}")
        faisable = "oui" if c["faisable"] else "NON"
        if c["cout_cplex"] is not None and not c["faisable_cplex"]:
            faisable += " (CPLEX NON)"
        valeurs = (
            c["instance"], c["nb_pistes"], c["algorithme"],
            _fmt(c["cout_p1"]), _fmt(c["cout_cplex"]), _fmt(c["ecart"]),
            _fmt(c["ecart_pct"]), c["statut_cout"], c["statut_solution"],
            heures, _fmt(c["temps"], ".3f"), _fmt(c["temps_cplex"], ".3f"),
            faisable,
        )
        print(" ".join(f"{str(v):<{largeur}}"
                       for v, (_, largeur) in zip(valeurs, colonnes)))

    print()
    print("Bilan par algorithme (configurations ayant une solution CPLEX) :")
    for algorithme in dict.fromkeys(c["algorithme"] for c in comparaisons):
        lignes = [c for c in comparaisons
                  if c["algorithme"] == algorithme and c["cout_cplex"] is not None]
        sans_cplex = sum(1 for c in comparaisons
                         if c["algorithme"] == algorithme
                         and c["cout_cplex"] is None)
        compte = {statut: sum(1 for c in lignes if c["statut_cout"] == statut)
                  for statut in ("identique", "meilleur", "moins bon",
                                 "pas de sol.")}
        solutions = sum(1 for c in lignes if c["statut_solution"] == "identique")
        ecarts = [c["ecart_pct"] for c in lignes if c["ecart_pct"] is not None]
        ecart_moyen = sum(ecarts) / len(ecarts) if ecarts else None
        print(
            f"  {algorithme} : {len(lignes)} comparaison(s) | cout identique "
            f"{compte['identique']}, meilleur {compte['meilleur']}, moins bon "
            f"{compte['moins bon']}, sans solution {compte['pas de sol.']} | "
            f"solution identique {solutions} | ecart moyen "
            f"{_fmt(ecart_moyen)} % | sans CPLEX : {sans_cplex}"
        )

    if any(c["statut_cout"] == "meilleur" for c in comparaisons):
        print()
        print("Note : un coût meilleur que CPLEX signifie que CPLEX n'a pas "
              "prouvé l'optimalité (limite de temps ou tolérance) ou que les "
              "deux solutions ne sont pas évaluées sur les mêmes données.")


def enregistrer(comparaisons, chemin):
    """Écrit les comparaisons dans un CSV."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=list(comparaisons[0])
                                if comparaisons else ["instance"])
        writer.writeheader()
        writer.writerows(comparaisons)


def main_cli():
    parser = argparse.ArgumentParser(
        description="Compare un fichier de résultats avec les résultats CPLEX."
    )
    parser.add_argument(
        "resultats", type=Path,
        help="CSV de résultats à comparer (format de lab/run_tests.py).",
    )
    parser.add_argument(
        "--cplex", type=Path, default=CHEMIN_CPLEX,
        help="CSV des résultats CPLEX (défaut : lab/CPLEX_result.csv).",
    )
    parser.add_argument(
        "--sortie", type=Path,
        help="Enregistre aussi la comparaison dans ce fichier CSV.",
    )
    args = parser.parse_args()

    comparaisons = comparer(args.resultats, args.cplex)
    if not comparaisons:
        raise SystemExit(f"Aucun résultat à comparer dans {args.resultats}.")
    afficher(comparaisons)
    if args.sortie:
        enregistrer(comparaisons, args.sortie)
        print(f"\nComparaison enregistrée dans {args.sortie}")


if __name__ == "__main__":
    main_cli()
