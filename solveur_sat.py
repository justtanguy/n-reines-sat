"""Solveur SAT : algorithme DPLL avec propagation unitaire et « watched literals ».

Problème SAT : étant donné une CNF, existe-t-il une affectation des variables
(vrai/faux) qui rend toutes les clauses vraies ?

Principe de DPLL (Davis-Putnam-Logemann-Loveland) :

    1. Propagation unitaire : si une clause n'a plus qu'un littéral non faux,
       ce littéral doit être vrai. On l'affecte et on recommence.
    2. Si une clause est entièrement fausse : conflit, on revient en arrière.
    3. Sinon on choisit une variable libre, on essaie « vrai », puis « faux »
       si le premier choix mène à un conflit (retour sur trace).

« Watched literals » : pour chaque clause on ne surveille que 2 littéraux. Tant
qu'ils ne sont pas faux, la clause ne peut être ni unitaire ni fausse. Cela
évite de parcourir toutes les clauses à chaque affectation.

Le solveur est écrit « à la main » (pas de bibliothèque) pour que le projet
fonctionne partout. Une alternative rapide, PySAT, est proposée dans
`resoudre_pysat` (optionnelle).
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

# Une valeur de littéral : 1 = vrai, -1 = faux, 0 = pas encore affecté.


class SolveurSAT:
    """Résout une CNF donnée sous forme de listes d'entiers non nuls."""

    def __init__(self, nb_variables: int, clauses: Iterable[Iterable[int]]):
        self.nb_variables = nb_variables
        self.clauses: List[List[int]] = []
        self.clause_vide = False
        self.unitaires: List[int] = []
        self.grandes_clauses: List[int] = []            # clauses de 3 littéraux ou plus
        # watches[lit] = indices des clauses qui surveillent le littéral lit
        self.surveillees: Dict[int, List[int]] = {}

        for clause in clauses:
            litteraux = list(dict.fromkeys(clause))     # sans doublon, ordre conservé
            if not litteraux:
                self.clause_vide = True                 # clause vide : jamais satisfaite
            elif len(litteraux) == 1:
                self.unitaires.append(litteraux[0])
            else:
                indice = len(self.clauses)
                if len(litteraux) >= 3:
                    self.grandes_clauses.append(indice)
                self.clauses.append(litteraux)
                self.surveillees.setdefault(litteraux[0], []).append(indice)
                self.surveillees.setdefault(litteraux[1], []).append(indice)

        self.valeur = [0] * (nb_variables + 1)          # valeur de chaque variable
        self.pile: List[int] = []                       # littéraux affectés, dans l'ordre
        self.tete = 0                                   # prochain littéral à propager

    # -- petites opérations -------------------------------------------------

    def _valeur_litteral(self, lit: int) -> int:
        v = self.valeur[abs(lit)]
        return v if lit > 0 else -v

    def _affecter(self, lit: int) -> bool:
        """Rend le littéral vrai. Retourne False si il est déjà faux (conflit)."""
        v = self._valeur_litteral(lit)
        if v == 1:
            return True
        if v == -1:
            return False
        self.valeur[abs(lit)] = 1 if lit > 0 else -1
        self.pile.append(lit)
        return True

    def _annuler_jusqua(self, taille: int) -> None:
        """Défait les affectations faites après que la pile avait cette taille."""
        for lit in self.pile[taille:]:
            self.valeur[abs(lit)] = 0
        del self.pile[taille:]
        self.tete = taille

    # -- propagation unitaire ------------------------------------------------

    def _propager(self) -> bool:
        """Propage les conséquences des affectations. False en cas de conflit."""
        while self.tete < len(self.pile):
            lit = self.pile[self.tete]
            self.tete += 1
            faux = -lit                                  # ce littéral vient de devenir faux
            liste = self.surveillees.get(faux, [])
            i = 0
            while i < len(liste):
                indice = liste[i]
                clause = self.clauses[indice]
                # on place le littéral devenu faux en seconde position
                if clause[0] == faux:
                    clause[0], clause[1] = clause[1], clause[0]
                # si l'autre littéral surveillé est vrai, la clause est satisfaite
                if self._valeur_litteral(clause[0]) == 1:
                    i += 1
                    continue
                # on cherche un nouveau littéral non faux à surveiller
                nouveau = -1
                for k in range(2, len(clause)):
                    if self._valeur_litteral(clause[k]) != -1:
                        nouveau = k
                        break
                if nouveau != -1:
                    clause[1], clause[nouveau] = clause[nouveau], clause[1]
                    liste[i] = liste[-1]                 # on retire cette clause de la liste
                    liste.pop()
                    self.surveillees.setdefault(clause[1], []).append(indice)
                    continue
                # aucun remplaçant : la clause est unitaire (ou fausse)
                if not self._affecter(clause[0]):
                    return False                         # conflit
                i += 1
        return True

    # -- recherche -----------------------------------------------------------

    def _choisir_decision(self) -> int:
        """Choisit le littéral à rendre vrai au prochain essai (0 s'il n'y en a plus).

        Heuristique « échec d'abord » : parmi les grandes clauses pas encore
        satisfaites (pour les n reines : « au moins une reine dans la ligne i »),
        on prend celle qui a le moins de littéraux encore libres, et on essaie
        son premier littéral libre. La ligne la plus contrainte est ainsi
        traitée en premier, ce qui détecte les impasses beaucoup plus tôt.
        Sans grande clause à traiter, on prend la première variable libre.
        """
        meilleur_litteral = 0
        meilleur_nombre = self.nb_variables + 1
        for indice in self.grandes_clauses:
            nombre_libres = 0
            premier_libre = 0
            for lit in self.clauses[indice]:
                v = self._valeur_litteral(lit)
                if v == 1:                               # clause déjà satisfaite
                    nombre_libres = 0
                    premier_libre = 0
                    break
                if v == 0:
                    nombre_libres += 1
                    if premier_libre == 0:
                        premier_libre = lit
            if premier_libre and nombre_libres < meilleur_nombre:
                meilleur_nombre = nombre_libres
                meilleur_litteral = premier_libre
        if meilleur_litteral:
            return meilleur_litteral
        for v in range(1, self.nb_variables + 1):
            if self.valeur[v] == 0:
                return v
        return 0

    def resoudre(self) -> Optional[Dict[int, bool]]:
        """Retourne un modèle {variable: bool} ou None si la CNF est insatisfiable."""
        if self.clause_vide:
            return None
        for lit in self.unitaires:
            if not self._affecter(lit):
                return None
        if not self._propager():
            return None

        # chaque décision : [taille de la pile avant, littéral essayé, deuxième essai fait ?]
        decisions: List[List] = []
        while True:
            litteral = self._choisir_decision()
            if litteral == 0:                            # tout est affecté sans conflit
                return {v: self.valeur[v] == 1 for v in range(1, self.nb_variables + 1)}

            decisions.append([len(self.pile), litteral, False])
            self._affecter(litteral)                     # premier essai : le littéral est vrai
            while not self._propager():
                # conflit : on remonte jusqu'à une décision dont le 2e essai reste à faire
                while decisions and decisions[-1][2]:
                    self._annuler_jusqua(decisions.pop()[0])
                if not decisions:
                    return None                          # plus rien à essayer : insatisfiable
                decision = decisions[-1]
                self._annuler_jusqua(decision[0])
                decision[2] = True
                self._affecter(-decision[1])             # deuxième essai : le littéral est faux


def resoudre(nb_variables: int, clauses: Iterable[Iterable[int]]) -> Optional[Dict[int, bool]]:
    """Raccourci : résout une CNF avec le solveur DPLL interne."""
    return SolveurSAT(nb_variables, clauses).resoudre()


def toutes_les_solutions(nb_variables: int, clauses, variables_utiles=None):
    """Énumère tous les modèles (génère une solution à la fois).

    Après chaque modèle on ajoute une clause qui l'interdit, puis on relance le
    solveur. `variables_utiles` limite l'interdiction aux variables qui
    comptent (ici : les cases de l'échiquier).
    """
    clauses = [list(c) for c in clauses]
    variables = variables_utiles or range(1, nb_variables + 1)
    while True:
        modele = resoudre(nb_variables, clauses)
        if modele is None:
            return
        yield modele
        clauses.append([-v if modele[v] else v for v in variables])


def resoudre_pysat(nb_variables: int, clauses) -> Optional[Dict[int, bool]]:
    """Même interface avec la bibliothèque PySAT (pip install python-sat)."""
    try:
        from pysat.solvers import Glucose3
    except ImportError as erreur:                        # pragma: no cover
        raise RuntimeError(
            "PySAT n'est pas installé : pip install python-sat"
        ) from erreur
    with Glucose3(bootstrap_with=[list(c) for c in clauses]) as solveur:
        if not solveur.solve():
            return None
        modele = solveur.get_model()
    valeurs = {v: False for v in range(1, nb_variables + 1)}
    for lit in modele:
        if abs(lit) <= nb_variables:
            valeurs[abs(lit)] = lit > 0
    return valeurs
