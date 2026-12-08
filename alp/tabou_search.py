import random
import time

from . import feasibility, local_search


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
    fin = None if temps_max is None else debut + temps_max

    pistes = [list(piste) for piste in pistes_initiales]
    # Heures et coût de chaque piste : seules les pistes modifiées par un
    # mouvement sont replanifiées (voir local_search._voisins).
    heures_pistes, couts_pistes = local_search._initialiser(
        avions, separations, pistes, heures_initiales
    )

    meilleur = ([list(p) for p in pistes],
                local_search._fusionner(heures_pistes))
    meilleur_cout = sum(couts_pistes)

    # avion -> numéro d'itération jusqu'à laquelle il est tabou
    tabou_jusqua = {}

    for it in range(1, max_iter + 1):
        if fin is not None and time.time() > fin:
            break

        choix = None  # (cout, avion_deplace, changements)

        for cout_voisin, avion, changements in local_search._voisins(
            avions, separations, pistes, heures_pistes, couts_pistes, fin
        ):
            # Mouvement tabou : accepté seulement par aspiration.
            est_tabou = tabou_jusqua.get(avion, 0) >= it
            if est_tabou and cout_voisin >= meilleur_cout - 1e-9:
                continue

            if choix is None or cout_voisin < choix[0]:
                choix = (cout_voisin, avion, changements)

        if fin is not None and time.time() > fin:
            break  # voisinage parcouru en partie seulement : on s'arrête

        if choix is None:
            break  # aucun voisin faisable et autorisé

        cout, avion, changements = choix
        local_search._appliquer(avions, pistes, heures_pistes, couts_pistes,
                                changements)
        tabou_jusqua[avion] = it + rng.randint(tenure_min, tenure_max)

        if cout < meilleur_cout - 1e-9:
            meilleur = ([list(p) for p in pistes],
                        local_search._fusionner(heures_pistes))
            meilleur_cout = cout
            if verbose:
                print(f"  iter {it:4d} : nouveau meilleur coût {cout:.1f}")

    return meilleur
