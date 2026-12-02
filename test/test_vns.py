import random
import unittest

from alp import constructive, evaluation, feasibility, local_search, vns


def _instance():
    """Petite instance : 6 avions, 2 pistes, séparation de 3 partout."""
    rng = random.Random(1)
    avions = {}
    for i in range(1, 7):
        cible = rng.randint(0, 30)
        avions[i] = {"E": max(0, cible - 10), "T": cible, "L": cible + 100,
                     "cminus": rng.randint(1, 5), "cplus": rng.randint(1, 5)}
    separations = {(i, j): 3 for i in avions for j in avions if i != j}
    return avions, separations, 2


def _faisable(avions, separations, solution):
    pistes, heures = solution
    affectations = {a: r for r, piste in enumerate(pistes, start=1) for a in piste}
    return feasibility.verifier_faisabilite(
        avions, heures, affectations, separations, len(pistes)
    )


class VnsTests(unittest.TestCase):
    def setUp(self):
        self.avions, self.separations, nb_pistes = _instance()
        self.initiale = constructive.construire_solution(
            self.avions, self.separations, nb_pistes
        )

    def test_shake_garde_tous_les_avions_et_reste_faisable(self):
        pistes, heures = vns.shake(
            self.avions, self.separations, self.initiale[0], 3, random.Random(0)
        )
        self.assertEqual(sorted(a for p in pistes for a in p), sorted(self.avions))
        self.assertTrue(_faisable(self.avions, self.separations, (pistes, heures)))

    def test_vns_faisable_et_jamais_pire_que_la_recherche_locale(self):
        cout_rl = evaluation.cout_p1(
            self.avions,
            local_search.recherche_locale(
                self.avions, self.separations, self.initiale
            )[1],
        )
        solution = vns.vns(self.avions, self.separations, self.initiale,
                           k_max=3, max_iter=3, seed=0)

        self.assertTrue(_faisable(self.avions, self.separations, solution))
        self.assertLessEqual(evaluation.cout_p1(self.avions, solution[1]), cout_rl)

    def test_vns_ne_modifie_pas_la_solution_initiale(self):
        copie = ([list(p) for p in self.initiale[0]], dict(self.initiale[1]))
        vns.vns(self.avions, self.separations, self.initiale,
                k_max=2, max_iter=2, seed=0)
        self.assertEqual(self.initiale, copie)

    def test_vns_retourne_none_si_la_solution_initiale_est_infaisable(self):
        avions = {
            1: {"E": 0, "T": 2, "L": 5, "cminus": 1, "cplus": 1}
        }

        solution = vns.vns(avions, {}, ([[1]], {1: 6}))

        self.assertIsNone(solution)


if __name__ == "__main__":
    unittest.main()