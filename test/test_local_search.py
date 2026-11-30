import unittest

from alp import evaluation, feasibility, local_search


class RechercheLocaleTests(unittest.TestCase):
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
