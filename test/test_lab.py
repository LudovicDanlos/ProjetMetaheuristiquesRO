import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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
        lignes_csv = self._lire_csv()
        self.assertEqual(len(lignes_csv), 2)
        self.assertEqual(
            list(lignes_csv[0])[:3],
            ["instance", "nb_pistes", "algorithme"],
        )
        self.assertEqual(lignes_csv[0]["nb_pistes"], "1")
        self.assertIn("100%", sortie_terminal.getvalue())
        self.assertIn("airland1.dat", sortie_terminal.getvalue())

    def test_campagne_ajoute_les_resultats_sans_repetition_entete(self):
        (self.data_dir / "airland1.dat").touch()

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(io.StringIO()):
            for _ in range(2):
                run_tests.lancer_campagne(
                    "algorithmes",
                    self.sortie,
                    nom_instance="airland1.dat",
                )

        with self.sortie.open(encoding="utf-8", newline="") as fichier:
            lignes = list(csv.reader(fichier))

        self.assertEqual(lignes.count(list(run_tests.CHAMPS_CSV)), 1)
        self.assertEqual(len(lignes), 1 + 2 * len(self.algorithmes))

    def test_campagne_transmet_le_nombre_de_pistes_surcharge(self):
        chemin_instance = self.data_dir / "airland1.dat"
        chemin_instance.touch()
        data_avec_trois_pistes = dict(self.data, nb_pistes=3)

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=data_avec_trois_pistes) as lire_instance, \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(io.StringIO()):
            run_tests.lancer_campagne(
                "instances",
                self.sortie,
                identifiant_algorithme="1",
                nb_pistes=3,
            )

        lire_instance.assert_called_once_with(
            chemin_instance, nb_pistes=3
        )
        self.assertEqual(self._lire_csv()[0]["nb_pistes"], "3")

    def test_cli_accepte_alias_m(self):
        with patch.object(
            sys, "argv",
            [
                "lab.run_tests",
                "--mode", "instances",
                "--m", "3",
                "--sortie", str(self.sortie),
            ],
        ), patch.object(run_tests, "lancer_campagne", return_value=[]) as lancer:
            run_tests.main_cli()

        self.assertEqual(lancer.call_args.kwargs["nb_pistes"], 3)

    def test_campagne_continue_et_enregistre_les_algorithmes_sans_solution(self):
        for nom in ("airland1.dat", "airland2.dat"):
            (self.data_dir / nom).touch()
        algorithmes = {"4": ("Tabou", lambda data: None)}

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", algorithmes), \
                redirect_stdout(io.StringIO()):
            resultats = run_tests.lancer_campagne(
                "instances", self.sortie, identifiant_algorithme="4"
            )

        self.assertEqual(len(resultats), 2)
        for ligne in self._lire_csv():
            self.assertEqual(ligne["solution"], "")
            self.assertEqual(ligne["cout_p1"], "")
            self.assertEqual(ligne["faisable"], "False")

    def test_campagne_refuse_un_entete_csv_incompatible(self):
        self.sortie.write_text("instance,algorithme\n", encoding="utf-8")
        (self.data_dir / "airland1.dat").touch()

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ValueError, "En-tête CSV incompatible"):
            run_tests.lancer_campagne(
                "algorithmes",
                self.sortie,
                nom_instance="airland1.dat",
            )

        self.assertEqual(
            self.sortie.read_text(encoding="utf-8"),
            "instance,algorithme\n",
        )

    def test_options_inconnues_utilisent_un_choix_par_defaut(self):
        (self.data_dir / "airland1.dat").touch()
        avertissements = io.StringIO()

        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                patch.object(run_tests.instance, "read_instance",
                             return_value=self.data), \
                patch.object(run_tests.main, "ALGORITHMES", self.algorithmes), \
                redirect_stdout(io.StringIO()), \
                redirect_stderr(avertissements):
            resultats = run_tests.lancer_campagne(
                "mode-inconnu",
                self.sortie,
                identifiant_algorithme="algo-inconnu",
            )

        self.assertEqual(len(resultats), 1)
        self.assertEqual(resultats[0]["algorithme"], "Algorithme A")
        self.assertIn("mode inconnu", avertissements.getvalue())
        self.assertIn("Algorithme inconnu", avertissements.getvalue())

    def test_aucune_instance_produit_un_csv_vide_sans_interrompre(self):
        with patch.object(run_tests, "DATA_DIR", self.data_dir), \
                redirect_stderr(io.StringIO()):
            resultats = run_tests.lancer_campagne(
                "instances", self.sortie, identifiant_algorithme="1"
            )

        self.assertEqual(resultats, [])
        self.assertEqual(self._lire_csv(), [])


if __name__ == "__main__":
    unittest.main()
