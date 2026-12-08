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
    "nb_pistes",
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


def _avertir(message):
    print(f"Attention : {message}", file=sys.stderr)


def _executer_test(chemin_instance, identifiant_algorithme, nb_pistes=None):
    data = instance.read_instance(chemin_instance, nb_pistes=nb_pistes)
    nom_algorithme, resoudre = main.ALGORITHMES[identifiant_algorithme]

    # Temps CPU (demandé par le sujet), et non temps réel.
    debut = time.process_time()
    solution = resoudre(data)
    duree = time.process_time() - debut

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
        "nb_pistes": data["nb_pistes"],
        "algorithme": nom_algorithme,
        "cout_p1": cout,
        "temps_secondes": float(duree),
        "solution": solution_json,
        "faisable": est_faisable,
    }


def lancer_campagne(mode, chemin_csv, identifiant_algorithme=None,
                    nom_instance=None, nb_pistes=None):
    instances = sorted(DATA_DIR.glob("*.dat"))
    algorithmes = main.ALGORITHMES

    if mode not in ("instances", "algorithmes"):
        _avertir(
            f"mode inconnu ({mode!r}), le mode 'instances' sera utilisé."
        )
        mode = "instances"

    if not instances:
        _avertir(f"Aucune instance .dat trouvée dans {DATA_DIR}.")

    if not algorithmes:
        _avertir("Aucun algorithme n'est configuré.")

    if mode == "instances":
        if identifiant_algorithme not in algorithmes:
            identifiant_par_defaut = next(iter(algorithmes), None)
            if identifiant_par_defaut is None:
                _avertir("Aucune campagne ne peut être lancée sans algorithme.")
            else:
                _avertir(
                    f"Algorithme inconnu ({identifiant_algorithme!r}), "
                    f"'{identifiant_par_defaut}' sera utilisé."
                )
                identifiant_algorithme = identifiant_par_defaut
        essais = [
            (chemin, identifiant_algorithme) for chemin in instances
        ] if identifiant_algorithme in algorithmes else []
    elif mode == "algorithmes":
        chemins_par_nom = {chemin.name: chemin for chemin in instances}
        if nom_instance not in chemins_par_nom:
            instance_par_defaut = next(iter(chemins_par_nom), None)
            if instance_par_defaut is None:
                _avertir("Aucune campagne ne peut être lancée sans instance.")
            else:
                _avertir(
                    f"Instance inconnue ({nom_instance!r}), "
                    f"'{instance_par_defaut}' sera utilisée."
                )
                nom_instance = instance_par_defaut
        essais = (
            [
                (chemins_par_nom[nom_instance], identifiant)
                for identifiant in algorithmes
            ]
            if nom_instance in chemins_par_nom
            else []
        )

    resultats = []
    total = len(essais)
    for numero, (chemin, identifiant) in enumerate(essais, start=1):
        nom_algorithme = algorithmes[identifiant][0]
        description = f"{nom_algorithme} sur {chemin.name}"
        _afficher_progression(numero - 1, total, description)
        resultats.append(_executer_test(chemin, identifiant, nb_pistes))
        _afficher_progression(numero, total, description, terminee=True)

    chemin_csv = Path(chemin_csv)
    chemin_csv.parent.mkdir(parents=True, exist_ok=True)
    with chemin_csv.open("a+", newline="", encoding="utf-8") as fichier:
        fichier.seek(0)
        entete_existante = next(csv.reader(fichier), None)
        if (
            entete_existante is not None
            and tuple(entete_existante) != CHAMPS_CSV
        ):
            raise ValueError(
                f"En-tête CSV incompatible dans {chemin_csv}."
            )

        fichier.seek(0, 2)
        writer = csv.DictWriter(fichier, fieldnames=CHAMPS_CSV)
        if entete_existante is None:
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
        default="instances",
        help="'instances' : un algorithme sur toutes les instances ; "
        "'algorithmes' : tous les algorithmes sur une instance.",
    )
    parser.add_argument(
        "--algorithme",
        help="Identifiant d'algorithme ; le premier est utilisé par défaut.",
    )
    parser.add_argument(
        "--instance",
        help="Nom d'instance ; la première est utilisée par défaut.",
    )
    parser.add_argument(
        "-m", "--m", "--nb-pistes",
        dest="nb_pistes",
        type=int,
        help="Remplace le nombre de pistes indiqué dans chaque instance.",
    )
    parser.add_argument(
        "--sortie",
        type=Path,
        default=Path(__file__).resolve().parent / "resultats.csv",
        help="Chemin du CSV de sortie (défaut : lab/resultats.csv).",
    )
    args = parser.parse_args()

    resultats = lancer_campagne(
        args.mode,
        args.sortie,
        identifiant_algorithme=args.algorithme,
        nom_instance=args.instance,
        nb_pistes=args.nb_pistes,
    )
    print(f"{len(resultats)} test(s) enregistré(s) dans {args.sortie}")


if __name__ == "__main__":
    main_cli()
