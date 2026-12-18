"""Tests automatiques. Lancer depuis la racine du projet :

    python -m unittest discover -s tests -v
"""

import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import modelisation
import n_reines
import solveur_sat
from logique import (Equivaut, Et, Implique, Non, Ou, Var, distribuer, eliminer_implications,
                     evaluer, evaluer_cnf, pousser_negations, vers_cnf)


def toutes_les_valeurs(nb_variables):
    """Toutes les affectations possibles de x1..xn (table de vérité)."""
    for combinaison in itertools.product([False, True], repeat=nb_variables):
        yield {i + 1: v for i, v in enumerate(combinaison)}


class TestConversionCNF(unittest.TestCase):
    """La CNF doit avoir exactement la même table de vérité que la formule."""

    def verifie_equivalence(self, formule, nb_variables):
        cnf = vers_cnf(formule)
        for valeurs in toutes_les_valeurs(nb_variables):
            self.assertEqual(evaluer(formule, valeurs), evaluer_cnf(cnf, valeurs), (formule, valeurs))

    def test_implication(self):
        p, q = Var(1), Var(2)
        self.assertEqual(vers_cnf(Implique(p, q)), {frozenset({-1, 2})})

    def test_implication_vers_negation(self):
        p, q = Var(1), Var(2)
        self.assertEqual(vers_cnf(Implique(p, Non(q))), {frozenset({-1, -2})})

    def test_de_morgan(self):
        p, q = Var(1), Var(2)
        self.assertEqual(vers_cnf(Non(Et((p, q)))), {frozenset({-1, -2})})
        self.assertEqual(vers_cnf(Non(Ou((p, q)))), {frozenset({-1}), frozenset({-2})})

    def test_distributivite(self):
        p, q, r = Var(1), Var(2), Var(3)
        # p ∨ (q ∧ r) = (p ∨ q) ∧ (p ∨ r)
        self.assertEqual(vers_cnf(Ou((p, Et((q, r))))), {frozenset({1, 2}), frozenset({1, 3})})

    def test_double_negation(self):
        self.assertEqual(vers_cnf(Non(Non(Var(1)))), {frozenset({1})})

    def test_equivalence_logique(self):
        p, q = Var(1), Var(2)
        self.assertEqual(vers_cnf(Equivaut(p, q)), {frozenset({-1, 2}), frozenset({-2, 1})})

    def test_tautologie_supprimee(self):
        p = Var(1)
        self.assertEqual(vers_cnf(Ou((p, Non(p)))), set())

    def test_etapes_separees(self):
        p, q = Var(1), Var(2)
        f = Implique(p, q)
        self.assertEqual(eliminer_implications(f), Ou((Non(p), q)))
        self.assertEqual(pousser_negations(Non(Et((p, q)))), Ou((Non(p), Non(q))))
        self.assertEqual(distribuer(Ou((p, q))), {frozenset({1, 2})})

    def test_formules_compliquees(self):
        p, q, r = Var(1), Var(2), Var(3)
        formules = [
            Equivaut(Implique(p, q), Ou((Non(p), q))),
            Non(Implique(Et((p, q)), r)),
            Ou((Et((p, q)), Et((Non(p), r)))),
            Equivaut(p, Equivaut(q, r)),
            Non(Equivaut(Ou((p, q)), Non(r))),
        ]
        for f in formules:
            self.verifie_equivalence(f, 3)


class TestSolveurSAT(unittest.TestCase):
    def test_satisfiable(self):
        modele = solveur_sat.resoudre(3, [[1, 2], [-1, 3], [-2, -3]])
        self.assertIsNotNone(modele)
        self.assertTrue(evaluer_cnf([{1, 2}, {-1, 3}, {-2, -3}], modele))

    def test_insatisfiable(self):
        self.assertIsNone(solveur_sat.resoudre(1, [[1], [-1]]))
        self.assertIsNone(solveur_sat.resoudre(2, [[1, 2], [-1, 2], [1, -2], [-1, -2]]))

    def test_clause_vide(self):
        self.assertIsNone(solveur_sat.resoudre(2, [[1, 2], []]))

    def test_aucune_clause(self):
        self.assertIsNotNone(solveur_sat.resoudre(3, []))

    def test_propagation_unitaire_en_chaine(self):
        # x1, x1→x2, x2→x3, x3→x4 force tout à vrai
        modele = solveur_sat.resoudre(4, [[1], [-1, 2], [-2, 3], [-3, 4]])
        self.assertEqual([modele[v] for v in (1, 2, 3, 4)], [True] * 4)

    def test_contre_table_de_verite(self):
        """Le solveur doit être d'accord avec la force brute sur des CNF aléatoires."""
        import random
        hasard = random.Random(12345)
        for _ in range(300):
            nb = hasard.randint(1, 6)
            clauses = []
            for _ in range(hasard.randint(1, 12)):
                taille = hasard.randint(1, 3)
                clauses.append([hasard.choice([-1, 1]) * hasard.randint(1, nb) for _ in range(taille)])
            force_brute = any(evaluer_cnf(clauses, v) for v in toutes_les_valeurs(nb))
            modele = solveur_sat.resoudre(nb, clauses)
            self.assertEqual(modele is not None, force_brute, clauses)
            if modele is not None:
                self.assertTrue(evaluer_cnf(clauses, modele), clauses)

    def test_enumeration(self):
        # x1 ∨ x2 a trois modèles sur deux variables
        self.assertEqual(len(list(solveur_sat.toutes_les_solutions(2, [[1, 2]]))), 3)


class TestNReines(unittest.TestCase):
    def test_numerotation(self):
        for n in (1, 4, 8):
            for i in range(1, n + 1):
                for j in range(1, n + 1):
                    self.assertEqual(modelisation.case(modelisation.numero(i, j, n), n), (i, j))

    def test_pas_de_solution_pour_2_et_3(self):
        self.assertIsNone(n_reines.resoudre_n_reines(2))
        self.assertIsNone(n_reines.resoudre_n_reines(3))

    def test_solutions_valides(self):
        for n in (1, 4, 5, 6, 7, 8, 9, 10, 12):
            positions = n_reines.resoudre_n_reines(n)
            self.assertIsNotNone(positions, n)
            self.assertEqual(len(positions), n)
            self.assertTrue(modelisation.est_solution_valide(positions, n), (n, positions))

    def test_nombre_de_solutions_connu(self):
        attendu = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92}
        for n, nombre in attendu.items():
            self.assertEqual(n_reines.compter_solutions(n), nombre, n)

    def test_le_verificateur_rejette_les_mauvaises_positions(self):
        self.assertFalse(modelisation.est_solution_valide([(1, 1), (2, 2), (3, 3), (4, 4)], 4))  # diagonale
        self.assertFalse(modelisation.est_solution_valide([(1, 1), (1, 3), (3, 2), (4, 4)], 4))   # même ligne
        self.assertFalse(modelisation.est_solution_valide([(1, 1), (2, 3)], 4))                   # pas assez de reines

    def test_formule_et_cnf_equivalentes_pour_n_3(self):
        """Sur toutes les affectations d'une grille 3×3, formule et CNF sont d'accord."""
        n = 3
        formule = modelisation.formule_finale(n)
        _, clauses = modelisation.construire_cnf(n)
        for valeurs in toutes_les_valeurs(n * n):
            self.assertEqual(evaluer(formule, valeurs), evaluer_cnf(clauses, valeurs))

    def test_affichage(self):
        dessin = n_reines.afficher_echiquier([(1, 2), (2, 4), (3, 1), (4, 3)], 4)
        self.assertEqual(dessin.split("\n")[0], "· ♛ · ·")
        self.assertEqual(len(dessin.split("\n")), 4)

    def test_arguments_invalides(self):
        self.assertEqual(n_reines.main(["0"]), 1)


if __name__ == "__main__":
    unittest.main()
