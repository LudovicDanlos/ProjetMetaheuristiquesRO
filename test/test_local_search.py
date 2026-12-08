import unittest
from pathlib import Path

from alp import constructive, evaluation, feasibility, instance, local_search


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _faisable(data, solution):
    pistes, heures = solution
    affectations = {
        avion: r for r, piste in enumerate(pistes, start=1) for avion in piste
    }
    return feasibility.verifier_faisabilite(
        data["avions"], heures, affectations, data["separation"],
        data["nb_pistes"],
    )


class PlanificationTests(unittest.TestCase):
    def test_vise_l_heure_cible_et_non_l_heure_au_plus_tot(self):
        avions = {1: {"E": 0, "T": 10, "L": 20, "cminus": 1, "cplus": 1}}

        heures = local_search._planifier_pistes(avions, {}, [[1]])

        self.assertEqual(heures, {1: 10})

    def test_avance_un_avion_si_cela_reduit_le_retard_du_suivant(self):
        # B serait en retard de 4 (coût 12) ; avancer A et B de 4 ne coûte
        # que 4 (avance de A).
        avions = {
            1: {"E": 0, "T": 10, "L": 20, "cminus": 1, "cplus": 1},
            2: {"E": 0, "T": 10, "L": 20, "cminus": 1, "cplus": 3},
        }
        separations = {(1, 2): 4, (2, 1): 4}

        heures = local_search._planifier_pistes(avions, separations, [[1, 2]])

        self.assertEqual(heures, {1: 6, 2: 10})

    def test_retourne_none_si_l_ordre_est_infaisable(self):
        avions = {
            1: {"E": 0, "T": 0, "L": 10, "cminus": 1, "cplus": 1},
            2: {"E": 0, "T": 0, "L": 3, "cminus": 1, "cplus": 1},
        }
        separations = {(1, 2): 5, (2, 1): 5}

        self.assertIsNone(
            local_search._planifier_pistes(avions, separations, [[1, 2]])
        )

    def test_reste_faisable_quand_viser_la_cible_bloquerait_la_suite(self):
        # Viser T=8 pour l'avion 1 rendrait l'avion 2 (L=5) infaisable.
        avions = {
            1: {"E": 0, "T": 8, "L": 20, "cminus": 1, "cplus": 1},
            2: {"E": 0, "T": 5, "L": 5, "cminus": 1, "cplus": 1},
        }
        separations = {(1, 2): 3, (2, 1): 3}

        heures = local_search._planifier_pistes(avions, separations, [[1, 2]])

        self.assertEqual(heures, {1: 2, 2: 5})


class InstancesTests(unittest.TestCase):
    def _resoudre(self, nom, nb_pistes):
        data = instance.read_instance(DATA_DIR / nom, nb_pistes=nb_pistes)
        initiale = constructive.construire_solution(
            data["avions"], data["separation"], nb_pistes
        )
        return data, initiale

    def test_glouton_faisable_sur_airland8(self):
        # Séparations non triangulaires : vérifier le seul dernier avion de
        # la piste donnait une solution infaisable.
        for nb_pistes in (1, 2, 3):
            data, initiale = self._resoudre("airland8.dat", nb_pistes)
            self.assertIsNotNone(initiale)
            self.assertTrue(_faisable(data, initiale))

    def test_recherche_locale_atteint_l_optimum_cplex_sur_airland1(self):
        # Optimums du modèle CPLEX (projet S8) : 700, 90 et 0.
        for nb_pistes, optimum in ((1, 700), (2, 90), (3, 0)):
            data, initiale = self._resoudre("airland1.dat", nb_pistes)
            solution = local_search.recherche_locale(
                data["avions"], data["separation"], initiale
            )
            self.assertTrue(_faisable(data, solution))
            self.assertAlmostEqual(
                evaluation.cout_p1(data["avions"], solution[1]), optimum
            )

    def test_recherche_locale_respecte_la_limite_de_temps(self):
        data, initiale = self._resoudre("airland13.dat", 1)
        solution = local_search.recherche_locale(
            data["avions"], data["separation"], initiale, temps_max=0
        )
        self.assertTrue(_faisable(data, solution))
        self.assertLessEqual(
            evaluation.cout_p1(data["avions"], solution[1]),
            evaluation.cout_p1(data["avions"], initiale[1]),
        )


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
