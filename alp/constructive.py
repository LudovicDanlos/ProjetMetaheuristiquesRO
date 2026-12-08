# Algorithme glouton pour construire une solution initiale.
def construire_solution(avions, separations, nb_pistes):
    # Chaque piste contient une liste d'avions.
    pistes = [[] for _ in range(nb_pistes)]
    heures = {}

    # Commencer par les avions dont l'heure cible est la plus tôt.
    ordre = sorted(avions, key=lambda i: avions[i]["T"])

    for i in ordre:
        meilleur_choix = None

        for r in range(nb_pistes):
            # On vise l'heure cible : atterrir avant T coûte aussi (cminus).
            heure = avions[i]["T"]

            # Respecter la séparation avec TOUS les avions déjà sur la piste :
            # les séparations ne respectent pas toujours l'inégalité
            # triangulaire (airland8), le dernier avion ne suffit donc pas.
            for precedent in pistes[r]:
                heure = max(heure,
                            heures[precedent] + separations[(precedent, i)])

            if heure <= avions[i]["L"]:
                # Coût de l'avion sur cette piste (jamais en avance ici).
                cout = avions[i]["cplus"] * (heure - avions[i]["T"])
                choix = (cout, heure, r)

                if meilleur_choix is None or choix < meilleur_choix:
                    meilleur_choix = choix

        if meilleur_choix is None:
            return None  # Échec : aucune piste faisable trouvée.

        _, heure, r = meilleur_choix
        pistes[r].append(i)
        heures[i] = heure

    return pistes, heures
