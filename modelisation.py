"""Modélisation du problème des n reines en logique propositionnelle.

Variables
---------
Pour un échiquier n × n, on a une variable booléenne par case :

    x(i, j) = vrai  si et seulement si une reine se trouve sur la case (i, j)

avec 1 <= i <= n (ligne) et 1 <= j <= n (colonne). Le numéro de variable d'une
case est  (i - 1) * n + j  (de 1 à n²), ce qui donne l'ordre de lecture :

    n = 4 :   1   2   3   4
              5   6   7   8
              9  10  11  12
             13  14  15  16

Contraintes (une formule par case et par case « en conflit »)
--------------------------------------------------------------
    Ligne      : x(i, j) → ¬x(i, k)     pour tout k ≠ j
    Colonne    : x(i, j) → ¬x(k, j)     pour tout k ≠ i
    Diagonales : x(i, j) → ¬x(k, l)     pour toute autre case (k, l) telle que
                    i - j = k - l   (diagonale descendante, de gauche à droite)
                 ou i + j = k + l   (diagonale montante, de droite à gauche)
    Existence  : x(i, 1) ∨ x(i, 2) ∨ ... ∨ x(i, n)    pour chaque ligne i

Pourquoi « exactement n reines » ? L'existence impose au moins une reine par
ligne, donc au moins n reines. La contrainte de colonne impose au plus une
reine par colonne, donc au plus n reines (il y a n colonnes). Il y en a donc
exactement n, une par ligne et une par colonne.

La formule finale est la conjonction de toutes ces contraintes. Elle est
satisfiable si et seulement si le problème a une solution.
"""

from __future__ import annotations

from typing import Dict, Iterator, List, Tuple

from logique import Formule, Implique, Non, Var, ou, et, vers_cnf_de_plusieurs

Case = Tuple[int, int]


def numero(i: int, j: int, n: int) -> int:
    """Numéro de la variable x(i, j) pour un échiquier n × n."""
    return (i - 1) * n + j


def case(numero_variable: int, n: int) -> Case:
    """Opération inverse : (ligne, colonne) de la variable donnée."""
    return (numero_variable - 1) // n + 1, (numero_variable - 1) % n + 1


def x(i: int, j: int, n: int) -> Var:
    """La variable x(i, j)."""
    return Var(numero(i, j, n))


# --------------------------------------------------------------------------
# Les contraintes
# --------------------------------------------------------------------------

def contrainte_ligne(n: int) -> Iterator[Formule]:
    """Au plus une reine par ligne."""
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            for k in range(1, n + 1):
                if k != j:
                    yield Implique(x(i, j, n), Non(x(i, k, n)))


def contrainte_colonne(n: int) -> Iterator[Formule]:
    """Au plus une reine par colonne."""
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            for k in range(1, n + 1):
                if k != i:
                    yield Implique(x(i, j, n), Non(x(k, j, n)))


def contrainte_diagonales(n: int) -> Iterator[Formule]:
    """Au plus une reine par diagonale (descendante et montante)."""
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            for k in range(1, n + 1):
                for l in range(1, n + 1):
                    if (k, l) == (i, j):
                        continue
                    meme_diagonale_descendante = (i - j == k - l)
                    meme_diagonale_montante = (i + j == k + l)
                    if meme_diagonale_descendante or meme_diagonale_montante:
                        yield Implique(x(i, j, n), Non(x(k, l, n)))


def contrainte_existence(n: int) -> Iterator[Formule]:
    """Au moins une reine par ligne."""
    for i in range(1, n + 1):
        yield ou(*(x(i, j, n) for j in range(1, n + 1)))


def toutes_les_contraintes(n: int) -> Dict[str, List[Formule]]:
    """Les quatre familles de contraintes, par nom."""
    return {
        "ligne": list(contrainte_ligne(n)),
        "colonne": list(contrainte_colonne(n)),
        "diagonales": list(contrainte_diagonales(n)),
        "existence": list(contrainte_existence(n)),
    }


def formule_finale(n: int) -> Formule:
    """Conjonction de toutes les contraintes (pratique pour de petits n)."""
    familles = toutes_les_contraintes(n)
    return et(*(f for formules in familles.values() for f in formules))


def construire_cnf(n: int):
    """Convertit chaque contrainte en CNF et retourne (nb_variables, clauses).

    On convertit les contraintes une par une (chacune est petite) puis on
    réunit les clauses : la CNF d'une conjonction est l'union des CNF.
    Les clauses identiques (par exemple x(1,1) → ¬x(2,2) et x(2,2) → ¬x(1,1),
    qui donnent toutes deux ¬x(1,1) ∨ ¬x(2,2)) ne sont gardées qu'une fois.
    """
    familles = toutes_les_contraintes(n)
    toutes = [f for formules in familles.values() for f in formules]
    clauses = vers_cnf_de_plusieurs(toutes)
    return n * n, sorted(sorted(c, key=abs) for c in clauses)


# --------------------------------------------------------------------------
# Lecture d'une solution et vérification indépendante
# --------------------------------------------------------------------------

def positions_des_reines(modele: Dict[int, bool], n: int) -> List[Case]:
    """Cases (ligne, colonne) dont la variable est vraie, triées."""
    return sorted(case(v, n) for v, valeur in modele.items() if valeur and v <= n * n)


def est_solution_valide(positions: List[Case], n: int) -> bool:
    """Vérifie directement sur l'échiquier (sans passer par la logique)."""
    if len(positions) != n:
        return False
    lignes = {i for i, _ in positions}
    colonnes = {j for _, j in positions}
    descendantes = {i - j for i, j in positions}
    montantes = {i + j for i, j in positions}
    return all(len(s) == n for s in (lignes, colonnes, descendantes, montantes))
