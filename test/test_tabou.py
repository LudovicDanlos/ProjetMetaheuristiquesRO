import unittest

from alp import tabou_search


class RechercheTabouTests(unittest.TestCase):
    def setUp(self):
        self.avions = {
            1: {"E": 0, "T": 2, "L": 5, "cminus": 1, "cplus": 1}
        }

    def test_retourne_none_sans_solution_initiale(self):
        self.assertIsNone(tabou_search.tabou(self.avions, {}, None))

    def test_retourne_none_si_la_solution_initiale_est_infaisable(self):
        solution = tabou_search.tabou(
            self.avions, {}, ([[1]], {1: 6})
        )

        self.assertIsNone(solution)

    def test_conserve_une_solution_initiale_faisable(self):
        solution_initiale = ([[1]], {1: 2})

        solution = tabou_search.tabou(
            self.avions, {}, solution_initiale, max_iter=0
        )

        self.assertEqual(solution, solution_initiale)


if __name__ == "__main__":
    unittest.main()
