# Calcul du coût d'une solution (P1)
def cout_p1(avions, heures):
    """
    Calcule le coût total des avances et retards (P1).

    avions : dictionnaire contenant T, cminus et cplus pour chaque avion.
    heures : dictionnaire contenant l'heure réelle d'atterrissage.

    Retourne le coût total des avions présents dans heures (tous les avions
    pour une solution complète, ceux d'une seule piste pour le coût d'une
    piste).
    """
    cout = 0

    for i, x in heures.items():
        T = avions[i]["T"]
        cminus = avions[i]["cminus"]
        cplus = avions[i]["cplus"]

        avance = max(0, T - x)
        retard = max(0, x - T)

        cout += cminus * avance + cplus * retard

    return cout