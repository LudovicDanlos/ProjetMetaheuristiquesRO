import argparse
import csv
import json
import sys
import time
from pathlib import Path

from alp import evaluation, feasibility, instance, main


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHAMPS_CSV = (
    "instance",
    "algorithme",
    "cout_p1",
    "temps_secondes",
    "solution",
    "faisable",
)


def _afficher_progression(terminees, total, description, terminee=False):
    largeur = 30
    proportion = terminees / total
    remplissage = int(largeur * proportion)
    barre = "#" * remplissage + "-" * (largeur - remplissage)
    statut = "terminé" if terminee else "en cours"
    sys.stdout.write(
        f"\r[{barre}] {terminees}/{total} "
        f"({proportion:.0%}) {statut} : {description}"
    )
    if terminee and terminees == total:
        sys.stdout.write("\n")
    sys.stdout.flush()


def _executer_test(chemin_instance, identifiant_algorithme):
    data = instance.read_instance(chemin_instance)
    nom_algorithme, resoudre = main.ALGORITHMES[identifiant_algorithme]

    debut = time.perf_counter()
    solution = resoudre(data)
    duree = time.perf_counter() - debut

    cout = ""
    solution_json = ""
    est_faisable = False
    if solution is not None:
        pistes, heures = solution
        solution_json = json.dumps(
            {"pistes": pistes, "heures": heures},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        affectations = {
            avion: numero_piste
            for numero_piste, piste in enumerate(pistes, start=1)
            for avion in piste
        }
        est_faisable = feasibility.verifier_faisabilite(
            data["avions"],
            heures,
            affectations,
            data["separation"],
            data["nb_pistes"],
        )
        cout = evaluation.cout_p1(data["avions"], heures)

    return {
        "instance": chemin_instance.name,
        "algorithme": nom_algorithme,
        "cout_p1": cout,
        "temps_secondes": float(duree),
        "solution": solution_json,
        "faisable": est_faisable,
    }


def lancer_campagne(mode, chemin_csv, identifiant_algorithme=None,
                    nom_instance=None):
    instances = sorted(DATA_DIR.glob("*.dat"))
    algorithmes = main.ALGORITHMES

    if mode == "instances":
        if identifiant_algorithme not in algorithmes:
            raise ValueError("Un identifiant d'algorithme valide est requis.")
        if not instances:
            raise FileNotFoundError(f"Aucune instance .dat trouvée dans {DATA_DIR}")
        essais = [
            (chemin, identifiant_algorithme) for chemin in instances
        ]
    elif mode == "algorithmes":
        chemins_par_nom = {chemin.name: chemin for chemin in instances}
        if nom_instance not in chemins_par_nom:
            raise ValueError(
                f"Instance inconnue : {nom_instance}. "
                f"Instances disponibles : {', '.join(chemins_par_nom)}"
            )
        essais = [
            (chemins_par_nom[nom_instance], identifiant)
            for identifiant in algorithmes
        ]
    else:
        raise ValueError("Le mode doit être 'instances' ou 'algorithmes'.")

    resultats = []
    total = len(essais)
    for numero, (chemin, identifiant) in enumerate(essais, start=1):
        nom_algorithme = algorithmes[identifiant][0]
        description = f"{nom_algorithme} sur {chemin.name}"
        _afficher_progression(numero - 1, total, description)
        resultats.append(_executer_test(chemin, identifiant))
        _afficher_progression(numero, total, description, terminee=True)

    chemin_csv = Path(chemin_csv)
    chemin_csv.parent.mkdir(parents=True, exist_ok=True)
    with chemin_csv.open("w", newline="", encoding="utf-8") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=CHAMPS_CSV)
        writer.writeheader()
        for resultat in resultats:
            ligne = dict(resultat)
            ligne["temps_secondes"] = f"{resultat['temps_secondes']:.15f}"
            writer.writerow(ligne)

    return resultats


def main_cli():
    parser = argparse.ArgumentParser(
        description="Lance des campagnes de tests ALP et exporte les résultats en CSV."
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=("instances", "algorithmes"),
        help="'instances' : un algorithme sur toutes les instances ; "
        "'algorithmes' : tous les algorithmes sur une instance.",
    )
    parser.add_argument(
        "--algorithme",
        choices=tuple(main.ALGORITHMES),
        help="Identifiant d'algorithme (requis avec --mode instances).",
    )
    parser.add_argument(
        "--instance",
        choices=tuple(chemin.name for chemin in sorted(DATA_DIR.glob("*.dat"))),
        help="Nom d'instance (requis avec --mode algorithmes).",
    )
    parser.add_argument(
        "--sortie",
        type=Path,
        default=Path(__file__).resolve().parent / "resultats.csv",
        help="Chemin du CSV de sortie (défaut : lab/resultats.csv).",
    )
    args = parser.parse_args()

    if args.mode == "instances" and args.algorithme is None:
        parser.error("--algorithme est requis avec --mode instances.")
    if args.mode == "algorithmes" and args.instance is None:
        parser.error("--instance est requis avec --mode algorithmes.")

    resultats = lancer_campagne(
        args.mode,
        args.sortie,
        identifiant_algorithme=args.algorithme,
        nom_instance=args.instance,
    )
    print(f"{len(resultats)} test(s) enregistré(s) dans {args.sortie}")


if __name__ == "__main__":
    main_cli()
