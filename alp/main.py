import argparse

from . import constructive, evaluation, feasibility, instance, local_search, vns, tabou_search


# Instance utilisée par défaut (modifiable avec --instance).
CHEMIN_INSTANCE = "data/airland1.dat"


def _resoudre_glouton(data):
    return constructive.construire_solution(
        data["avions"], data["separation"], data["nb_pistes"]
    )


def _resoudre_recherche_locale(data):
    solution_initiale = _resoudre_glouton(data)
    if solution_initiale is None:
        return None

    return local_search.recherche_locale(
        data["avions"], data["separation"], solution_initiale
    )

def _resoudre_vns(data):
    solution_initiale = _resoudre_glouton(data)
    if solution_initiale is None:
        return None
    return vns.vns(
        data["avions"], data["separation"], solution_initiale,
        k_max=5, max_iter=50, temps_max=60,
    )

def _resoudre_tabou(data):
    solution_initiale = _resoudre_glouton(data)
    if solution_initiale is None:
        return None
    return tabou_search.tabou(
        data["avions"], data["separation"], solution_initiale,
        max_iter=200, temps_max=60,
    )


# Ajouter un algorithme ici en fournissant une fonction qui prend data
# et retourne (pistes, heures), ou None si aucune solution n'est trouvée.
ALGORITHMES = {
    "1": ("Glouton", _resoudre_glouton),
    "2": ("Recherche locale", _resoudre_recherche_locale),
    "3": ("VNS", _resoudre_vns),
    "4": ("Tabou", _resoudre_tabou)
}


def choisir_algorithme():
    print("Choisissez un algorithme :")
    for choix, (nom, _) in ALGORITHMES.items():
        print(f"{choix}. {nom}")

    while True:
        choix = input("Votre choix : ").strip()
        if choix in ALGORITHMES:
            return choix
        print("Choix invalide. Veuillez sélectionner un numéro du menu.")


def main(nb_pistes=None, chemin_instance=CHEMIN_INSTANCE):
    choix = choisir_algorithme()
    nom_algorithme, resoudre = ALGORITHMES[choix]

    data = instance.read_instance(chemin_instance, nb_pistes=nb_pistes)
    solution = resoudre(data)
    if solution is None:
        raise SystemExit("Aucune solution faisable n'a été trouvée.")

    pistes, heures = solution
    affectations = {
        avion: numero_piste
        for numero_piste, piste in enumerate(pistes, start=1)
        for avion in piste
    }

    if not feasibility.verifier_faisabilite(
        data["avions"], heures, affectations, data["separation"], data["nb_pistes"]
    ):
        print("La solution n'est pas faisable.")
    else:
        print("La solution est faisable.")

    cout = evaluation.cout_p1(data["avions"], heures)
    print(f"Algorithme choisi : {nom_algorithme}")
    print(f"Le coût de la solution est : {cout}")

    print("-" * 20)
    for numero_piste, piste in enumerate(pistes, start=1):
        print(f"Piste {numero_piste}: {piste}")


def main_cli():
    parser = argparse.ArgumentParser(
        description="Lance un algorithme ALP sur une instance."
    )
    parser.add_argument(
        "-m", "--m", "--nb-pistes",
        dest="nb_pistes",
        type=int,
        help="Remplace le nombre de pistes indiqué dans l'instance.",
    )
    parser.add_argument(
        "-i", "--instance",
        dest="chemin_instance",
        default=CHEMIN_INSTANCE,
        help=f"Chemin du fichier .dat à résoudre (défaut : {CHEMIN_INSTANCE}).",
    )
    args = parser.parse_args()
    main(nb_pistes=args.nb_pistes, chemin_instance=args.chemin_instance)


if __name__ == "__main__":
    main_cli()
