import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lab import run_tests


class CampagneTests(unittest.TestCase):
    def setUp(self):
        self.repertoire_temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(self.repertoire_temporaire.cleanup)
        self.data_dir = Path(self.repertoire_temporaire.name) / "data"
        self.data_dir.mkdir()
        self.sortie = Path(self.repertoire_temporaire.name) / "resultats.csv"
        self.data = {
            "avions": {
                1: {"E": 0, "T": 2, "L": 5, "cminus": 1, "cplus": 1}
            },
            "separation": {},
            "nb_pistes": 1,
        }
        self.algorithmes = {
            "1": ("Algorithme A", lambda data: ([[1]], {1: 2})),
            "2": ("Algorithme B", lambda data: ([[1]], {1: 3})),
        }

    def _lire_csv(self):
        with self.sortie.open(encoding="utf-8", newline="") as fichier:
            return list(csv.DictReader(fichier))

    def test_un_algorithme_sur_toutes_les_instances(self):
        for nom in ("airland1.dat", "airland2.dat"):
            (self.data_dir / nom).touch()

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(io.StringIO()):
            resultats = run_tests.lancer_campagne(
                "instances", self.sortie, identifiant_algorithme="1"
            )

        self.assertEqual(len(resultats), 2)
        self.assertEqual(
            [ligne["instance"] for ligne in self._lire_csv()],
            ["airland1.dat", "airland2.dat"],
        )
        lignes_csv = self._lire_csv()
        self.assertTrue(all(ligne["faisable"] == "True" for ligne in lignes_csv))
        self.assertIsInstance(resultats[0]["temps_secondes"], float)
        for ligne in lignes_csv:
            self.assertNotIn("e", ligne["temps_secondes"].lower())
            self.assertIsInstance(float(ligne["temps_secondes"]), float)
        self.assertEqual(
            json.loads(resultats[0]["solution"]),
            {"pistes": [[1]], "heures": {"1": 2}},
        )

    def test_tous_les_algorithmes_sur_une_instance(self):
        (self.data_dir / "airland1.dat").touch()

        sortie_terminal = io.StringIO()
        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(sortie_terminal):
            resultats = run_tests.lancer_campagne(
                "algorithmes", self.sortie, nom_instance="airland1.dat"
            )

        self.assertEqual(
            [ligne["algorithme"] for ligne in resultats],
            ["Algorithme A", "Algorithme B"],
        )
        self.assertEqual(len(self._lire_csv()), 2)
        self.assertIn("100%", sortie_terminal.getvalue())
        self.assertIn("airland1.dat", sortie_terminal.getvalue())


if __name__ == "__main__":
    unittest.main()
