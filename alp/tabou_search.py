import random
import time

from . import evaluation, feasibility, local_search


def tabou(avions, separations, solution, max_iter=200, tenure_min=5,
          tenure_max=10, temps_max=None, seed=0, verbose=False):
    """Recherche tabou de base. Retourne (pistes, heures), ou None si l'initiale
    est absente ou infaisable.

    solution   : solution initiale faisable (pistes, heures).
    max_iter   : nombre maximal d'itérations.
    tenure_min, tenure_max : un avion déplacé reste tabou un nombre
                 d'itérations tiré au hasard dans [tenure_min, tenure_max].
                 Mettre à environ 10% du nombre d'avions pour les grandes instances.
    temps_max  : limite de temps en secondes (None = pas de limite). Mettre une
                 limite sur les grandes insatnces.

    Voisinage : déplacement d'un avion vers n'importe quelle position de
    n'importe quelle piste (le même que local_search.recherche_locale).
    À chaque itération on prend le MEILLEUR voisin non tabou, même s'il est
    pire que la solution courante : c'est ce qui permet de sortir des
    minima locaux. Critère d'aspiration : un mouvement tabou est quand même
    accepté s'il donne une solution meilleure que la meilleure connue.
    """
    if solution is None:
        return None

    pistes_initiales, heures_initiales = solution
    affectations = {
        avion: numero_piste
        for numero_piste, piste in enumerate(pistes_initiales, start=1)
        for avion in piste
    }
    if not feasibility.verifier_faisabilite(
        avions,
        heures_initiales,
        affectations,
        separations,
        len(pistes_initiales),
    ):
        return None

    rng = random.Random(seed)
    debut = time.time()

    pistes = [list(piste) for piste in pistes_initiales]
    heures = dict(heures_initiales)
    cout = evaluation.cout_p1(avions, heures)

    meilleur = ([list(p) for p in pistes], dict(heures))
    meilleur_cout = cout

    # avion -> numéro d'itération jusqu'à laquelle il est tabou
    tabou_jusqua = {}

    for it in range(1, max_iter + 1):
        if temps_max is not None and time.time() - debut > temps_max:
            break

        choix = None  # (cout, voisin, heures_voisin, avion_deplace)

        for piste_source, avions_source in enumerate(pistes):
            for position_source, avion in enumerate(avions_source):
                est_tabou = tabou_jusqua.get(avion, 0) >= it

                reduites = [list(p) for p in pistes]
                reduites[piste_source].pop(position_source)

                for piste_cible in range(len(pistes)):
                    for position_cible in range(len(reduites[piste_cible]) + 1):
                        voisin = [list(p) for p in reduites]
                        voisin[piste_cible].insert(position_cible, avion)

                        if voisin == pistes:
                            continue

                        heures_voisin = local_search._planifier_pistes(
                            avions, separations, voisin
                        )
                        if heures_voisin is None:
                            continue

                        cout_voisin = evaluation.cout_p1(avions, heures_voisin)

                        # Mouvement tabou : accepté seulement par aspiration.
                        if est_tabou and cout_voisin >= meilleur_cout - 1e-9:
                            continue

                        if choix is None or cout_voisin < choix[0]:
                            choix = (cout_voisin, voisin, heures_voisin, avion)

        if choix is None:
            break  # aucun voisin faisable et autorisé

        cout, pistes, heures, avion = choix
        tabou_jusqua[avion] = it + rng.randint(tenure_min, tenure_max)

        if cout < meilleur_cout - 1e-9:
            meilleur = ([list(p) for p in pistes], dict(heures))
            meilleur_cout = cout
            if verbose:
                print(f"  iter {it:4d} : nouveau meilleur coût {cout:.1f}")

    return meilleur
