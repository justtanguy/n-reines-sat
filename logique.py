"""Logique propositionnelle : formules et conversion en forme normale conjonctive (CNF).

Ce module suit la méthode vue au cours (chapitre 1) :

    1. éliminer les implications (→) et les équivalences (↔) ;
    2. pousser les négations vers les variables (lois de De Morgan) ;
    3. distribuer le « ou » sur le « et » (distributivité).

Représentation d'une formule
----------------------------
Une formule est un petit arbre immuable construit avec :

    Var(k)           variable booléenne numéro k (k >= 1)
    Non(f)           ¬f
    Et(f1, f2, ...)  f1 ∧ f2 ∧ ...
    Ou(f1, f2, ...)  f1 ∨ f2 ∨ ...
    Implique(a, b)   a → b
    Equivaut(a, b)   a ↔ b

Représentation d'une CNF
------------------------
Une CNF est un ensemble de clauses. Une clause est un ensemble de littéraux
(un « ou »). Un littéral est un entier : +k pour la variable k, -k pour ¬k.
Exemple : (x1 ∨ ¬x2) ∧ (x3)  devient  {frozenset({1, -2}), frozenset({3})}.
C'est aussi le format DIMACS que lisent les solveurs SAT.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Iterable, Set, Tuple, Union

Clause = FrozenSet[int]
CNF = Set[Clause]


# --------------------------------------------------------------------------
# Les formules
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Var:
    numero: int


@dataclass(frozen=True)
class Non:
    f: "Formule"


@dataclass(frozen=True)
class Et:
    fs: Tuple["Formule", ...]


@dataclass(frozen=True)
class Ou:
    fs: Tuple["Formule", ...]


@dataclass(frozen=True)
class Implique:
    a: "Formule"
    b: "Formule"


@dataclass(frozen=True)
class Equivaut:
    a: "Formule"
    b: "Formule"


Formule = Union[Var, Non, Et, Ou, Implique, Equivaut]


def et(*fs: Formule) -> Et:
    """Construit f1 ∧ f2 ∧ ... (accepte aussi un seul itérable)."""
    return Et(_aplatir_arguments(fs))


def ou(*fs: Formule) -> Ou:
    """Construit f1 ∨ f2 ∨ ... (accepte aussi un seul itérable)."""
    return Ou(_aplatir_arguments(fs))


def _aplatir_arguments(fs) -> Tuple[Formule, ...]:
    if len(fs) == 1 and not isinstance(fs[0], (Var, Non, Et, Ou, Implique, Equivaut)):
        return tuple(fs[0])
    return tuple(fs)


def texte(f: Formule) -> str:
    """Écrit une formule en notation mathématique (pour l'affichage)."""
    if isinstance(f, Var):
        return f"x{f.numero}"
    if isinstance(f, Non):
        return "¬" + texte(f.f)
    if isinstance(f, Et):
        return "(" + " ∧ ".join(texte(g) for g in f.fs) + ")" if f.fs else "⊤"
    if isinstance(f, Ou):
        return "(" + " ∨ ".join(texte(g) for g in f.fs) + ")" if f.fs else "⊥"
    if isinstance(f, Implique):
        return f"({texte(f.a)} → {texte(f.b)})"
    if isinstance(f, Equivaut):
        return f"({texte(f.a)} ↔ {texte(f.b)})"
    raise TypeError(f"Formule inconnue : {f!r}")


# --------------------------------------------------------------------------
# Étape 1 : éliminer → et ↔
# --------------------------------------------------------------------------

def eliminer_implications(f: Formule) -> Formule:
    """Remplace  a → b  par  ¬a ∨ b  et  a ↔ b  par  (¬a ∨ b) ∧ (¬b ∨ a)."""
    if isinstance(f, Var):
        return f
    if isinstance(f, Non):
        return Non(eliminer_implications(f.f))
    if isinstance(f, Et):
        return Et(tuple(eliminer_implications(g) for g in f.fs))
    if isinstance(f, Ou):
        return Ou(tuple(eliminer_implications(g) for g in f.fs))
    if isinstance(f, Implique):
        a = eliminer_implications(f.a)
        b = eliminer_implications(f.b)
        return Ou((Non(a), b))
    if isinstance(f, Equivaut):
        a = eliminer_implications(f.a)
        b = eliminer_implications(f.b)
        return Et((Ou((Non(a), b)), Ou((Non(b), a))))
    raise TypeError(f"Formule inconnue : {f!r}")


# --------------------------------------------------------------------------
# Étape 2 : lois de De Morgan (forme normale négative)
# --------------------------------------------------------------------------

def pousser_negations(f: Formule, nie: bool = False) -> Formule:
    """Descend les négations jusqu'aux variables.

    Règles appliquées (la formule ne contient plus ni → ni ↔) :
        ¬¬a        = a
        ¬(a ∧ b)   = ¬a ∨ ¬b      (De Morgan)
        ¬(a ∨ b)   = ¬a ∧ ¬b      (De Morgan)

    Le paramètre `nie` indique qu'on est sous un nombre impair de négations.
    """
    if isinstance(f, Var):
        return Non(f) if nie else f
    if isinstance(f, Non):
        return pousser_negations(f.f, not nie)
    if isinstance(f, Et):
        enfants = tuple(pousser_negations(g, nie) for g in f.fs)
        return Ou(enfants) if nie else Et(enfants)
    if isinstance(f, Ou):
        enfants = tuple(pousser_negations(g, nie) for g in f.fs)
        return Et(enfants) if nie else Ou(enfants)
    raise TypeError("Appeler d'abord eliminer_implications : " + repr(f))


# --------------------------------------------------------------------------
# Étape 3 : distributivité
# --------------------------------------------------------------------------

def _est_tautologie(clause: Clause) -> bool:
    return any(-lit in clause for lit in clause)


def distribuer(f: Formule) -> CNF:
    """Transforme une formule en forme normale négative en CNF.

    Règle : a ∨ (b ∧ c) = (a ∨ b) ∧ (a ∨ c).
    Un « ou » de CNF se calcule donc en prenant toutes les combinaisons d'une
    clause de chaque enfant. Les clauses tautologiques (x ∨ ¬x ∨ ...) sont
    supprimées : elles sont toujours vraies.
    """
    if isinstance(f, Var):
        return {frozenset({f.numero})}
    if isinstance(f, Non):
        if not isinstance(f.f, Var):
            raise ValueError("Les négations doivent être sur des variables")
        return {frozenset({-f.f.numero})}
    if isinstance(f, Et):
        resultat: CNF = set()          # « et » vide = vrai = aucune clause
        for g in f.fs:
            resultat |= distribuer(g)
        return resultat
    if isinstance(f, Ou):
        resultat = {frozenset()}       # « ou » vide = faux = clause vide
        for g in f.fs:
            cnf_g = distribuer(g)
            resultat = {
                c1 | c2
                for c1 in resultat
                for c2 in cnf_g
                if not _est_tautologie(c1 | c2)
            }
        return resultat
    raise TypeError("Appeler d'abord pousser_negations : " + repr(f))


# --------------------------------------------------------------------------
# Les trois étapes ensemble
# --------------------------------------------------------------------------

def vers_cnf(f: Formule) -> CNF:
    """Convertit n'importe quelle formule en CNF (ensemble de clauses)."""
    sans_implications = eliminer_implications(f)
    sans_negations_externes = pousser_negations(sans_implications)
    return distribuer(sans_negations_externes)


def vers_cnf_de_plusieurs(formules: Iterable[Formule]) -> CNF:
    """CNF de la conjonction de plusieurs formules (chacune convertie à part)."""
    resultat: CNF = set()
    for f in formules:
        resultat |= vers_cnf(f)
    return resultat


def evaluer(f: Formule, valeurs) -> bool:
    """Valeur de vérité d'une formule. `valeurs` : dict {numéro: bool}."""
    if isinstance(f, Var):
        return bool(valeurs[f.numero])
    if isinstance(f, Non):
        return not evaluer(f.f, valeurs)
    if isinstance(f, Et):
        return all(evaluer(g, valeurs) for g in f.fs)
    if isinstance(f, Ou):
        return any(evaluer(g, valeurs) for g in f.fs)
    if isinstance(f, Implique):
        return (not evaluer(f.a, valeurs)) or evaluer(f.b, valeurs)
    if isinstance(f, Equivaut):
        return evaluer(f.a, valeurs) == evaluer(f.b, valeurs)
    raise TypeError(f"Formule inconnue : {f!r}")


def evaluer_cnf(cnf: Iterable[Clause], valeurs) -> bool:
    """Valeur de vérité d'une CNF : toutes les clauses doivent être vraies."""
    return all(
        any((valeurs[abs(lit)] if lit > 0 else not valeurs[abs(lit)]) for lit in clause)
        for clause in cnf
    )
