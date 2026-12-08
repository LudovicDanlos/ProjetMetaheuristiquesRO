import random
import time

from . import evaluation, local_search


def shake(avions, separations, pistes, k, rng, max_essais=50):
    """Point aléatoire faisable de N_k(pistes) : k déplacements d'un avion.

    Un déplacement qui rend la solution infaisable est rejeté et retiré au
    sort à nouveau, dans la limite de max_essais tentatives.
    Retourne (pistes, heures).
    """
    courant = [list(piste) for piste in pistes]
    heures = local_search._planifier_pistes(avions, separations, courant)
    if heures is None:
        return courant, None

    effectues = 0
    essais = 0
    while effectues < k and essais < max_essais:
        essais += 1
        voisin = [list(piste) for piste in courant]

        # Choisir un avion au hasard (piste source non vide).
        source = rng.choice([r for r, piste in enumerate(voisin) if piste])
        avion = voisin[source].pop(rng.randrange(len(voisin[source])))

        # L'insérer à une position aléatoire d'une piste aléatoire.
        cible = rng.randrange(len(voisin))
        voisin[cible].insert(rng.randint(0, len(voisin[cible])), avion)

        if voisin == courant:
            continue

        heures_voisin = local_search._planifier_pistes(
            avions, separations, voisin
        )
        if heures_voisin is None:
            continue

        courant, heures = voisin, heures_voisin
        effectues += 1

    return courant, heures


def vns(avions, separations, solution, k_max=5, max_iter=50, temps_max=None, seed=0, verbose=False):
    """VNS de base. Retourne (pistes, heures), ou None si l'initiale est infaisable.

    solution  : solution initiale faisable (pistes, heures)
    k_max     : nombre de voisinages (k = 1..k_max déplacements dans le shake)
    max_iter  : nombre de passes de la boucle externe
    temps_max : limite de temps en secondes (None = pas de limite)
    """
    rng = random.Random(seed)
    debut = time.time()

    def temps_restant():
        # La limite s'applique aussi aux recherches locales internes, sinon
        # une seule recherche locale peut dépasser temps_max sur les grandes
        # instances.
        if temps_max is None:
            return None
        return max(0.0, temps_max - (time.time() - debut))

    # On part d'un minimum local.
    x = local_search.recherche_locale(
        avions, separations, solution, temps_max=temps_restant()
    )
    if x is None:
        return None
    fx = evaluation.cout_p1(avions, x[1])

    for it in range(1, max_iter + 1):
        k = 1
        while k <= k_max:
            if temps_max is not None and time.time() - debut > temps_max:
                return x

            # 1) SHAKE : perturbation aléatoire dans N_k(x)
            pistes1, heures1 = shake(avions, separations, x[0], k, rng)
            if heures1 is None:
                k += 1
                continue

            # 2) RECHERCHE LOCALE depuis la solution perturbée
            x2 = local_search.recherche_locale(
                avions, separations, (pistes1, heures1),
                temps_max=temps_restant(),
            )
            if x2 is None:
                k += 1
                continue
            f2 = evaluation.cout_p1(avions, x2[1])

            # 3) CHANGEMENT DE VOISINAGE
            if f2 < fx - 1e-9:
                if verbose:
                    print(f"  passe {it:3d}, k={k} : {fx:.1f} -> {f2:.1f}")
                x, fx = x2, f2
                k = 1
            else:
                k += 1

    return x
