import unittest

from alp import evaluation, feasibility, local_search


class RechercheLocaleTests(unittest.TestCase):
    def test_planifie_en_respectant_les_separations_non_adjacentes(self):
        avions = {
            avion: {"E": 0, "T": 0, "L": 20, "cminus": 1, "cplus": 1}
            for avion in (1, 2, 3)
        }
        separations = {
            (i, j): 1 for i in avions for j in avions if i != j
        }
        separations[(1, 3)] = 10

        heures = local_search._planifier_pistes(
            avions, separations, [[1, 2, 3]]
        )

        self.assertEqual(heures, {1: 0, 2: 1, 3: 10})

    def test_retourne_none_si_la_solution_initiale_est_infaisable(self):
        avions = {
            1: {"E": 0, "T": 2, "L": 5, "cminus": 1, "cplus": 1}
        }

        solution = local_search.recherche_locale(
            avions, {}, ([[1]], {1: 6})
        )

        self.assertIsNone(solution)

    def test_deplace_un_avion_pour_reduire_le_cout_sans_modifier_l_entree(self):
        avions = {
            1: {"E": 0, "T": 10, "L": 20, "cminus": 1, "cplus": 1},
            2: {"E": 0, "T": 0, "L": 20, "cminus": 1, "cplus": 1},
        }
        separations = {(1, 2): 1, (2, 1): 1}
        solution_initiale = ([[1, 2]], {1: 0, 2: 1})
        cout_initial = evaluation.cout_p1(avions, solution_initiale[1])

        pistes, heures = local_search.recherche_locale(
            avions, separations, solution_initiale
        )

        self.assertEqual(solution_initiale, ([[1, 2]], {1: 0, 2: 1}))
        self.assertLess(evaluation.cout_p1(avions, heures), cout_initial)
        affectations = {
            avion: numero_piste
            for numero_piste, piste in enumerate(pistes, start=1)
            for avion in piste
        }
        self.assertTrue(
            feasibility.verifier_faisabilite(
                avions, heures, affectations, separations, len(pistes)
            )
        )


if __name__ == "__main__":
    unittest.main()
