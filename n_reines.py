#!/usr/bin/env python3
"""Résolveur du problème des n reines par logique propositionnelle et solveur SAT.

Démarche (voir le cours, chapitre 1) :

    1. Modélisation : une variable booléenne par case et des contraintes
       exprimées avec ∧, ∨, →, ¬            (modelisation.py)
    2. Conversion en CNF : éliminer les →, De Morgan, distributivité (logique.py)
    3. Résolution : solveur SAT, puis lecture du modèle    (solveur_sat.py)

Utilisation :
    python n_reines.py 8                 une solution pour n = 8
    python n_reines.py 8 --toutes        compte toutes les solutions (92 pour n = 8)
    python n_reines.py 8 --detail        affiche aussi le détail de la modélisation
    python n_reines.py 12 --solveur pysat  utilise PySAT (pip install python-sat)
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import List, Optional

import modelisation
import solveur_sat
from logique import texte


def configurer_sortie() -> None:
    """Évite les erreurs d'accents dans la console Windows."""
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def afficher_echiquier(positions: List[modelisation.Case], n: int) -> str:
    """Dessine l'échiquier : ♛ pour une reine, · pour une case vide."""
    reines = set(positions)
    lignes = []
    for i in range(1, n + 1):
        lignes.append(" ".join("♛" if (i, j) in reines else "·" for j in range(1, n + 1)))
    return "\n".join(lignes)


def resoudre_n_reines(n: int, solveur: str = "interne") -> Optional[List[modelisation.Case]]:
    """Retourne une solution (liste de cases) ou None s'il n'y en a pas."""
    nb_variables, clauses = modelisation.construire_cnf(n)
    if solveur == "pysat":
        modele = solveur_sat.resoudre_pysat(nb_variables, clauses)
    else:
        modele = solveur_sat.resoudre(nb_variables, clauses)
    if modele is None:
        return None
    return modelisation.positions_des_reines(modele, n)


def compter_solutions(n: int) -> int:
    """Nombre de solutions distinctes (énumération avec le solveur interne)."""
    nb_variables, clauses = modelisation.construire_cnf(n)
    return sum(1 for _ in solveur_sat.toutes_les_solutions(nb_variables, clauses))


def afficher_detail(n: int) -> None:
    """Montre la formalisation puis la conversion en CNF sur un exemple."""
    familles = modelisation.toutes_les_contraintes(n)
    print(f"Variables : x1 .. x{n * n}  (x(i,j) = vrai ssi une reine est en ligne i, colonne j)")
    for nom, formules in familles.items():
        print(f"  contrainte {nom:<10} : {len(formules):>5} formules, exemple : {texte(formules[0])}")
    nb_variables, clauses = modelisation.construire_cnf(n)
    print(f"CNF obtenue : {len(clauses)} clauses sur {nb_variables} variables")
    from logique import eliminer_implications, pousser_negations, vers_cnf
    exemple = familles["ligne"][0] if familles["ligne"] else familles["existence"][0]
    print("Conversion de l'exemple :")
    print("  formule          :", texte(exemple))
    print("  sans implication :", texte(eliminer_implications(exemple)))
    print("  après De Morgan  :", texte(pousser_negations(eliminer_implications(exemple))))
    print("  en CNF           :", sorted(sorted(c, key=abs) for c in vers_cnf(exemple)))
    print()


def lire_arguments(argv=None) -> argparse.Namespace:
    analyseur = argparse.ArgumentParser(
        description="Résout le problème des n reines avec la logique propositionnelle et un solveur SAT."
    )
    analyseur.add_argument("n", type=int, help="taille de l'échiquier (n × n)")
    analyseur.add_argument("--toutes", action="store_true",
                           help="compte toutes les solutions distinctes")
    analyseur.add_argument("--detail", action="store_true",
                           help="affiche le détail de la modélisation et de la conversion en CNF")
    analyseur.add_argument("--solveur", choices=["interne", "pysat"], default="interne",
                           help="solveur SAT utilisé (défaut : interne)")
    return analyseur.parse_args(argv)


def main(argv=None) -> int:
    configurer_sortie()
    arguments = lire_arguments(argv)
    n = arguments.n
    if n < 1:
        print("Erreur : n doit être un entier supérieur ou égal à 1.", file=sys.stderr)
        return 1

    if arguments.detail:
        afficher_detail(n)

    debut = time.perf_counter()
    try:
        positions = resoudre_n_reines(n, arguments.solveur)
    except RuntimeError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    duree = time.perf_counter() - debut

    if positions is None:
        print(f"Aucune solution n'existe pour n = {n}.")
    else:
        if not modelisation.est_solution_valide(positions, n):      # garde-fou
            print("Erreur interne : la solution trouvée est invalide.", file=sys.stderr)
            return 1
        print(f"Solution pour n = {n} ({duree:.3f} s) :")
        print(afficher_echiquier(positions, n))
        print("Reines (ligne, colonne) :", ", ".join(f"({i},{j})" for i, j in positions))

    if arguments.toutes:
        debut = time.perf_counter()
        total = compter_solutions(n)
        print(f"Nombre de solutions distinctes pour n = {n} : {total} ({time.perf_counter() - debut:.2f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
