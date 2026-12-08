import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from alp import instance, main


class MenuAlgorithmeTests(unittest.TestCase):
    def test_rejette_choix_invalide_puis_retourne_le_choix_valide(self):
        sortie = io.StringIO()
        with patch("builtins.input", side_effect=["invalide", "2"]):
            with redirect_stdout(sortie):
                choix = main.choisir_algorithme()

        self.assertEqual(choix, "2")
        self.assertIn("Choix invalide", sortie.getvalue())


class NombrePistesTests(unittest.TestCase):
    def test_lecteur_utilise_le_nombre_de_pistes_surcharge(self):
        chemin_instance = (
            Path(__file__).resolve().parent.parent / "data" / "airland1.dat"
        )

        self.assertEqual(instance.read_instance(chemin_instance)["nb_pistes"], 2)
        self.assertEqual(
            instance.read_instance(chemin_instance, nb_pistes=3)["nb_pistes"],
            3,
        )
        with self.assertRaises(ValueError):
            instance.read_instance(chemin_instance, nb_pistes=0)

    def test_main_transmet_le_nombre_de_pistes_surcharge(self):
        data = {
            "avions": {
                1: {"E": 0, "T": 2, "L": 5, "cminus": 1, "cplus": 1}
            },
            "separation": {},
            "nb_pistes": 3,
        }
        solution = ([[1]], {1: 2})

        with patch.object(main, "choisir_algorithme", return_value="1"), \
                patch.object(
                    main, "ALGORITHMES", {"1": ("Test", lambda _: solution)}
                ), \
                patch.object(main.instance, "read_instance",
                             return_value=data) as lire_instance, \
                redirect_stdout(io.StringIO()):
            main.main(nb_pistes=3)

        lire_instance.assert_called_once_with(
            main.CHEMIN_INSTANCE, nb_pistes=3
        )

    def test_cli_accepte_alias_m(self):
        with patch.object(sys, "argv", ["alp.main", "-m", "3"]), \
                patch.object(main, "main") as lancer:
            main.main_cli()

        lancer.assert_called_once_with(
            nb_pistes=3, chemin_instance=main.CHEMIN_INSTANCE
        )

    def test_cli_accepte_une_instance(self):
        with patch.object(sys, "argv",
                          ["alp.main", "--instance", "data/airland8.dat"]), \
                patch.object(main, "main") as lancer:
            main.main_cli()

        lancer.assert_called_once_with(
            nb_pistes=None, chemin_instance="data/airland8.dat"
        )


if __name__ == "__main__":
    unittest.main()
