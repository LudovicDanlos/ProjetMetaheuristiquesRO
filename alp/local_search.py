import time

from . import evaluation, feasibility


# Plus grand temps de séparation de l'instance courante, mis en cache avec le
# dictionnaire auquel il correspond (calculé une seule fois par instance).
_SEPARATION_MAX = (None, 0)


def _separation_max(separations):
    """Retourne le plus grand temps de séparation de separations."""
    global _SEPARATION_MAX
    if _SEPARATION_MAX[0] is not separations:
        _SEPARATION_MAX = (separations, max(separations.values(), default=0))
    return _SEPARATION_MAX[1]


def _borne_predecesseurs(separations, piste, heures, k, smax, borne):
    """Heure minimale de piste[k] imposée par les avions qui le précèdent.

    heures[q] est l'heure de piste[q] pour q < k. Les séparations ne
    respectant pas toujours l'inégalité triangulaire (airland8), tous les
    prédécesseurs comptent, pas seulement le dernier. Les heures étant
    croissantes le long de la piste, on remonte depuis le plus proche et on
    s'arrête dès qu'un prédécesseur ne peut plus imposer de contrainte
    (heure + séparation maximale <= borne actuelle) : O(w) au lieu de O(n),
    w étant le nombre d'avions dans une fenêtre de séparation maximale.
    """
    avion = piste[k]
    for q in range(k - 1, -1, -1):
        if heures[q] + smax <= borne:
            break
        borne = max(borne, heures[q] + separations[(piste[q], avion)])
    return borne


def _fermeture(separations, piste, heures, j, smax):
    """Positions des avions qu'il faut avancer pour pouvoir avancer piste[j].

    C'est piste[j] et, de proche en proche, tout prédécesseur dont la
    séparation avec un membre est saturée (x_k = x_q + s_qk).
    """
    membres = {j}
    a_traiter = [j]
    while a_traiter:
        k = a_traiter.pop()
        for q in range(k - 1, -1, -1):
            if heures[q] + smax < heures[k]:
                break
            if (q not in membres and heures[q]
                    + separations[(piste[q], piste[k])] == heures[k]):
                membres.add(q)
                a_traiter.append(q)
    return membres


def _planifier_piste(avions, separations, piste):
    """Calcule les heures d'atterrissage d'une piste pour un ordre fixé.

    Pour un ordre fixé, choisir les heures est un petit programme linéaire
    (minimiser les avances et retards pondérés sous les contraintes de
    fenêtres et de séparation). Il est résolu sans solveur, par décalage de
    blocs (principe de Garey, Tarjan et Wilfong) :
      1. heures au plus tôt : si l'une dépasse L, l'ordre est infaisable ;
      2. heures au plus tard compatibles avec les successeurs (bornes
         garantissant que la suite reste faisable) ;
      3. chaque avion est placé, dans l'ordre, au plus près de sa cible sans
         être en avance : x_j = max(T_j, contraintes des prédécesseurs),
         borné par son heure au plus tard ;
      4. si l'avion est en retard, on avance sa fermeture (lui et les avions
         dont il dépend) tant que le gain est positif :
         somme des cplus des membres en retard - somme des cminus des autres.
    Les heures obtenues sont optimales pour l'ordre donné lorsque les
    séparations respectent l'inégalité triangulaire (airland1-7, 9-13), et
    toujours réalisables sinon (airland8).

    Retourne un dictionnaire {avion: heure}, ou None si l'ordre est
    infaisable.
    """
    n = len(piste)
    smax = _separation_max(separations)
    E = [avions[avion]["E"] for avion in piste]
    T = [avions[avion]["T"] for avion in piste]
    L = [avions[avion]["L"] for avion in piste]

    # 1) Heures au plus tôt : test de faisabilité de l'ordre.
    au_plus_tot = []
    for k in range(n):
        heure = _borne_predecesseurs(
            separations, piste, au_plus_tot, k, smax, E[k]
        )
        if heure > L[k]:
            return None
        au_plus_tot.append(heure)

    # 2) Heures au plus tard compatibles avec les successeurs.
    au_plus_tard = [0] * n
    for k in range(n - 1, -1, -1):
        heure = L[k]
        for q in range(k + 1, n):
            if au_plus_tard[q] - smax >= heure:
                break
            heure = min(
                heure, au_plus_tard[q] - separations[(piste[k], piste[q])]
            )
        au_plus_tard[k] = heure

    # 3) et 4) Placement au plus près de la cible puis décalages à gauche.
    x = []
    for j in range(n):
        borne = _borne_predecesseurs(separations, piste, x, j, smax, E[j])
        x.append(min(max(T[j], borne), au_plus_tard[j]))

        while x[j] > T[j]:
            membres = _fermeture(separations, piste, x, j, smax)
            gain = sum(
                avions[piste[k]]["cplus"] if x[k] > T[k]
                else -avions[piste[k]]["cminus"]
                for k in membres
            )
            if gain <= 0:
                break

            # Décalage jusqu'au prochain point de rupture : un membre en
            # retard atteint sa cible, un membre atteint E, ou une séparation
            # avec un avion hors de la fermeture devient saturée.
            decalage = min(x[k] - E[k] for k in membres)
            for k in membres:
                if x[k] > T[k]:
                    decalage = min(decalage, x[k] - T[k])
                for q in range(k - 1, -1, -1):
                    if x[k] - x[q] - smax >= decalage:
                        break
                    if q not in membres:
                        decalage = min(
                            decalage,
                            x[k] - x[q] - separations[(piste[q], piste[k])],
                        )
            if decalage <= 0:
                break

            for k in membres:
                x[k] -= decalage

    return dict(zip(piste, x))


def _planifier_pistes(avions, separations, pistes):
    """Calcule les heures de toutes les pistes pour un ordre donné.

    Retourne {avion: heure}, ou None si l'ordre d'une piste est infaisable.
    """
    heures = {}

    for piste in pistes:
        heures_piste = _planifier_piste(avions, separations, piste)
        if heures_piste is None:
            return None
        heures.update(heures_piste)

    return heures


def _initialiser(avions, separations, pistes, heures_initiales):
    """Heures et coût de chaque piste au départ d'une recherche.

    Chaque piste est replanifiée avec _planifier_piste ; on garde toutefois
    les heures initiales si elles sont meilleures.
    """
    heures_pistes = []
    couts_pistes = []
    for piste in pistes:
        heures_piste = {avion: heures_initiales[avion] for avion in piste}
        cout_piste = evaluation.cout_p1(avions, heures_piste)

        heures_planifiees = _planifier_piste(avions, separations, piste)
        if heures_planifiees is not None:
            cout_planifie = evaluation.cout_p1(avions, heures_planifiees)
            if cout_planifie < cout_piste:
                heures_piste, cout_piste = heures_planifiees, cout_planifie

        heures_pistes.append(heures_piste)
        couts_pistes.append(cout_piste)
    return heures_pistes, couts_pistes


def _voisins(avions, separations, pistes, heures_pistes, couts_pistes,
             fin=None):
    """Parcourt le voisinage « déplacer un avion » d'une solution.

    Un voisin retire un avion de sa piste et l'insère à une autre position,
    sur la même piste ou sur une autre. Seules les pistes modifiées sont
    replanifiées ; le coût des autres est repris de couts_pistes.

    Génère des triplets (cout, avion, changements), changements étant une
    liste de (numero_piste, nouvel_ordre, nouvelles_heures). Les voisins
    infaisables sont ignorés. Le parcours s'arrête si l'instant fin
    (time.time()) est dépassé.
    """
    cout_total = sum(couts_pistes)

    for piste_source, avions_source in enumerate(pistes):
        for position_source, avion in enumerate(avions_source):
            if fin is not None and time.time() > fin:
                return

            reduite = (avions_source[:position_source]
                       + avions_source[position_source + 1:])
            # Retirer un avion ne rend jamais une piste infaisable.
            heures_reduite = None

            for piste_cible in range(len(pistes)):
                meme_piste = piste_cible == piste_source
                base = reduite if meme_piste else pistes[piste_cible]

                for position_cible in range(len(base) + 1):
                    if meme_piste and position_cible == position_source:
                        continue  # on retrouverait la solution courante

                    nouvelle = (base[:position_cible] + [avion]
                                + base[position_cible:])
                    heures_cible = _planifier_piste(
                        avions, separations, nouvelle
                    )
                    if heures_cible is None:
                        continue

                    cout = (cout_total - couts_pistes[piste_cible]
                            + evaluation.cout_p1(avions, heures_cible))
                    changements = [(piste_cible, nouvelle, heures_cible)]

                    if not meme_piste:
                        if heures_reduite is None:
                            heures_reduite = _planifier_piste(
                                avions, separations, reduite
                            )
                            cout_reduite = evaluation.cout_p1(
                                avions, heures_reduite
                            )
                        cout += cout_reduite - couts_pistes[piste_source]
                        changements.append(
                            (piste_source, reduite, heures_reduite)
                        )

                    yield cout, avion, changements


def _appliquer(avions, pistes, heures_pistes, couts_pistes, changements):
    """Applique sur place les changements d'un voisin."""
    for numero_piste, ordre, heures_piste in changements:
        pistes[numero_piste] = ordre
        heures_pistes[numero_piste] = heures_piste
        couts_pistes[numero_piste] = evaluation.cout_p1(avions, heures_piste)


def _fusionner(heures_pistes):
    """Rassemble les heures de chaque piste en un seul dictionnaire."""
    heures = {}
    for heures_piste in heures_pistes:
        heures.update(heures_piste)
    return heures


def recherche_locale(avions, separations, solution, temps_max=None):
    """Améliore une solution par déplacements successifs d'un seul avion.

    Le voisinage comprend le déplacement d'un avion vers une autre position,
    sur sa piste actuelle ou sur une autre piste. À chaque itération, le
    meilleur voisin faisable de coût strictement inférieur est retenu.
    temps_max : limite de temps en secondes (None = pas de limite) ; une fois
    dépassée, la meilleure solution trouvée jusque-là est retournée.
    Retourne une paire (pistes, heures), comme construire_solution, ou None
    si la solution initiale n'est pas faisable.
    """
    pistes, heures_initiales = solution
    pistes = [list(piste) for piste in pistes]
    affectations = {
        avion: numero_piste
        for numero_piste, piste in enumerate(pistes, start=1)
        for avion in piste
    }

    if not feasibility.verifier_faisabilite(
        avions, heures_initiales, affectations, separations, len(pistes)
    ):
        return None

    fin = None if temps_max is None else time.time() + temps_max
    heures_pistes, couts_pistes = _initialiser(
        avions, separations, pistes, heures_initiales
    )

    while True:
        meilleur_voisin = None
        meilleur_voisin_cout = sum(couts_pistes)

        for cout_voisin, _, changements in _voisins(
            avions, separations, pistes, heures_pistes, couts_pistes, fin
        ):
            # Tolérance : les coûts sont des sommes de flottants.
            if cout_voisin < meilleur_voisin_cout - 1e-9:
                meilleur_voisin = changements
                meilleur_voisin_cout = cout_voisin

        if meilleur_voisin is None:
            return pistes, _fusionner(heures_pistes)

        _appliquer(avions, pistes, heures_pistes, couts_pistes,
                   meilleur_voisin)
