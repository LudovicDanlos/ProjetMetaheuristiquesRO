from . import evaluation, feasibility


def _planifier_pistes(avions, separations, pistes):
    """Recalcule les heures au plus tôt pour un ordre donné sur chaque piste."""
    heures = {}

    for piste in pistes:
        for position, avion in enumerate(piste):
            heure = avions[avion]["E"]

            if position > 0:
                precedent = piste[position - 1]
                heure = max(
                    heure,
                    heures[precedent] + separations[(precedent, avion)],
                )

            if heure > avions[avion]["L"]:
                return None

            heures[avion] = heure

    return heures


def recherche_locale(avions, separations, solution):
    """Améliore une solution par déplacements successifs d'un seul avion.

    Le voisinage comprend le déplacement d'un avion vers une autre position,
    sur sa piste actuelle ou sur une autre piste. À chaque itération, le
    meilleur voisin faisable de coût strictement inférieur est retenu.
    Retourne une paire (pistes, heures), comme construire_solution.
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
        raise ValueError("La recherche locale requiert une solution initiale faisable.")

    heures = dict(heures_initiales)
    meilleur_cout = evaluation.cout_p1(avions, heures)

    while True:
        meilleur_voisin = None
        meilleur_voisin_heures = None
        meilleur_voisin_cout = meilleur_cout

        for piste_source, avions_source in enumerate(pistes):
            for position_source, avion in enumerate(avions_source):
                pistes_reduites = [list(piste) for piste in pistes]
                pistes_reduites[piste_source].pop(position_source)

                for piste_cible in range(len(pistes)):
                    for position_cible in range(
                        len(pistes_reduites[piste_cible]) + 1
                    ):
                        voisin = [list(piste) for piste in pistes_reduites]
                        voisin[piste_cible].insert(position_cible, avion)

                        if voisin == pistes:
                            continue

                        heures_voisin = _planifier_pistes(
                            avions, separations, voisin
                        )
                        if heures_voisin is None:
                            continue

                        cout_voisin = evaluation.cout_p1(
                            avions, heures_voisin
                        )
                        if cout_voisin < meilleur_voisin_cout:
                            meilleur_voisin = voisin
                            meilleur_voisin_heures = heures_voisin
                            meilleur_voisin_cout = cout_voisin

        if meilleur_voisin is None:
            return pistes, heures

        pistes = meilleur_voisin
        heures = meilleur_voisin_heures
        meilleur_cout = meilleur_voisin_cout
