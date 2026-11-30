import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from alp import main


class MenuAlgorithmeTests(unittest.TestCase):
    def test_rejette_choix_invalide_puis_retourne_le_choix_valide(self):
        sortie = io.StringIO()
        with patch("builtins.input", side_effect=["invalide", "2"]):
            with redirect_stdout(sortie):
                choix = main.choisir_algorithme()

        self.assertEqual(choix, "2")
        self.assertIn("Choix invalide", sortie.getvalue())


if __name__ == "__main__":
    unittest.main()
