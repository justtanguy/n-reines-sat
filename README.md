# Résolveur du problème des n reines (logique propositionnelle → CNF → SAT)

Premier livrable du cours de mathématiques appliquées à l'informatique. Le programme place n reines sur un échiquier n × n sans qu'aucune n'en menace une autre, en suivant la démarche du cours : **modélisation en logique propositionnelle, conversion en forme normale conjonctive (CNF), résolution avec un solveur SAT**. L'énoncé se trouve dans [`docs/enonce-premier-delivrable.pdf`](docs/enonce-premier-delivrable.pdf).

## Lancer le programme

Python 3.8 ou plus. Il n'y a **aucune dépendance** à installer.

```bash
python n_reines.py 8
```

```
Solution pour n = 8 (0.014 s) :
♛ · · · · · · ·
· · · · ♛ · · ·
· · · · · · · ♛
· · · · · ♛ · ·
· · ♛ · · · · ·
· · · · · · ♛ ·
· ♛ · · · · · ·
· · · ♛ · · · ·
Reines (ligne, colonne) : (1,1), (2,5), (3,8), (4,6), (5,3), (6,7), (7,2), (8,4)
```

Options :

| Commande | Effet |
|---|---|
| `python n_reines.py 8` | affiche une solution |
| `python n_reines.py 8 --toutes` | compte toutes les solutions distinctes (92 pour n = 8) |
| `python n_reines.py 5 --detail` | montre la modélisation et un exemple de conversion en CNF |
| `python n_reines.py 12 --solveur pysat` | utilise la bibliothèque PySAT (`pip install python-sat`) à la place du solveur interne |

Les sorties complètes de plusieurs exécutions (n = 2, 3, 4, 8, 20) sont dans le dossier [`exemples/`](exemples).

Quand il n'y a pas de solution, le programme le dit :

```
$ python n_reines.py 3
Aucune solution n'existe pour n = 3.
```

## La démarche

### 1. Modélisation (`modelisation.py`)

Une variable booléenne par case : `x(i,j)` est vraie si et seulement si une reine se trouve en ligne `i`, colonne `j`. Son numéro est `(i-1)·n + j`.

| Contrainte | Formule |
|---|---|
| Ligne (au plus une reine) | `x(i,j) → ¬x(i,k)` pour tout `k ≠ j` |
| Colonne (au plus une reine) | `x(i,j) → ¬x(k,j)` pour tout `k ≠ i` |
| Diagonales (au plus une reine) | `x(i,j) → ¬x(k,l)` si `i-j = k-l` (descendante) ou `i+j = k+l` (montante), `(k,l) ≠ (i,j)` |
| Existence (au moins une reine par ligne) | `x(i,1) ∨ x(i,2) ∨ … ∨ x(i,n)` |

**Pourquoi exactement n reines ?** L'existence donne au moins une reine par ligne, donc au moins n. La contrainte de colonne donne au plus une reine par colonne, donc au plus n (il y a n colonnes). Il y en a donc exactement n.

La formule finale est la conjonction de toutes ces contraintes. Elle est satisfiable si et seulement si le problème a une solution.

### 2. Conversion en CNF (`logique.py`)

Les formules sont des arbres (`Var`, `Non`, `Et`, `Ou`, `Implique`, `Equivaut`). La conversion applique les trois étapes du cours, chacune dans sa fonction :

1. `eliminer_implications` : `a → b` devient `¬a ∨ b`.
2. `pousser_negations` : lois de De Morgan, `¬(a ∧ b) = ¬a ∨ ¬b` et `¬(a ∨ b) = ¬a ∧ ¬b`, et `¬¬a = a`.
3. `distribuer` : distributivité, `a ∨ (b ∧ c) = (a ∨ b) ∧ (a ∨ c)`.

Exemple : `x1 → ¬x2` devient `¬x1 ∨ ¬x2`, c'est-à-dire la clause `[-1, -2]`. Les clauses identiques ne sont gardées qu'une fois : `x1 → ¬x7` et `x7 → ¬x1` donnent la même clause. Pour n = 8 on obtient 64 variables et 736 clauses (voir `--detail`).

### 3. Résolution (`solveur_sat.py`)

Le solveur est un **DPLL** écrit à la main (sans bibliothèque) :

- **propagation unitaire** avec « watched literals » : si une clause n'a plus qu'un littéral non faux, il doit être vrai ;
- **retour sur trace** : en cas de conflit, on revient à la dernière décision et on essaie l'autre valeur ;
- **heuristique « échec d'abord »** : on décide dans la clause d'existence la plus contrainte (la ligne qui a le moins de cases libres), ce qui détecte les impasses tôt.

Le modèle trouvé est ensuite relu : les variables vraies donnent les positions des reines. Un vérificateur indépendant (`est_solution_valide`, qui travaille directement sur l'échiquier sans logique) contrôle la solution avant de l'afficher.

## Performances

| n | temps (solveur interne) |
|---|---|
| 8 | environ 0,01 s |
| 12 | environ 0,05 s |
| 20 | environ 0,3 s |
| 30 | environ 1 s |
| 50 | environ 5 s |

La taille de la CNF croît en O(n⁴) pour les diagonales et O(n³) pour les lignes et colonnes, et le problème SAT est NP-complet en général : le temps grandit vite avec n. Pour de grandes valeurs, `--solveur pysat` est plus rapide.

## Tests

```bash
python -m unittest discover -s tests -v
```

Les tests vérifient notamment :

- la conversion en CNF (chaque étape, et l'équivalence avec la formule d'origine sur toute la table de vérité) ;
- le solveur (comparé à la force brute sur 300 CNF aléatoires) ;
- les cas limites : n = 1 (une solution), n = 2 et n = 3 (aucune solution) ;
- le nombre de solutions connu : 1, 0, 0, 2, 10, 4, 40, 92 pour n de 1 à 8.

## Organisation du code

```
n_reines.py        Programme principal (ligne de commande, affichage)
modelisation.py    Variables et contraintes en logique propositionnelle
logique.py         Formules et conversion en CNF
solveur_sat.py     Solveur DPLL (et interface optionnelle vers PySAT)
tests/             Tests automatiques
exemples/          Sorties d'exécution (n = 2, 3, 4, 8, 20 et détail pour n = 5)
docs/              Énoncé du livrable
```

## Transparence

Ce projet a été réalisé avec l'aide d'un assistant d'IA (Claude). Le code a été relu et testé, et sa logique est expliquée lors de la présentation.
