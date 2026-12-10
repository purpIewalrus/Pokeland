---
name: stats-selector
description: Sélectionne et exécute le test statistique rigoureux selon le typage des variables et génère son interprétation.
user-invocable: true
allowed-tools:
  - read_file
  - write_file
  - edit_file
---

# Moteur de Décision Statistique (`scipy.stats`)

Lors de la conception ou de la vérification de `stats_engine.py`, applique strictement cette matrice de décision au seuil $\alpha = 0.05$ :

## 1. Typage automatique d'une colonne `pandas.Series`
- **Binaire :** exactement 2 valeurs uniques non nulles.
- **Catégorielle :** type `object`/`category`/`bool`, ou variable numérique comptant moins de 10 modalités distinctes (ex: `generation`).
- **Continue :** type numérique (`int64`, `float64`) avec 10 modalités distinctes ou plus.

## 2. Arbre de choix des tests
- **1 Continue :** Test de normalité de **Shapiro-Wilk** (`scipy.stats.shapiro`).
- **1 Catégorielle ou Binaire :** Test du **Chi2 d'ajustement** (`scipy.stats.chisquare`) contre une répartition uniforme.
- **2 Continues :** Teste la normalité des deux variables avec Shapiro-Wilk. Si $p > 0.05$ pour les deux $\rightarrow$ **Corrélation de Pearson** (`pearsonr`), sinon $\rightarrow$ **Corrélation de Spearman** (`spearmanr`).
- **1 Continue + 1 Binaire :** Teste la normalité dans chaque groupe. Si normale $\rightarrow$ **Test t de Student** (`ttest_ind`, `equal_var=False`), sinon $\rightarrow$ **Test U de Mann-Whitney** (`mannwhitneyu`).
- **1 Continue + 1 Catégorielle ($\ge 3$ groupes) :** Teste la normalité. Si normale $\rightarrow$ **ANOVA à un facteur** (`f_oneway`), sinon $\rightarrow$ **Test de Kruskal-Wallis** (`kruskal`).
- **2 Catégorielles ou Binaires :** Table de contingence (`pd.crosstab`). Si table $2 \times 2$ $\rightarrow$ **Test exact de Fisher** (`fisher_exact`), sinon $\rightarrow$ **Test du Chi2 d'indépendance** (`chi2_contingency`).

## 3. Format de sortie obligatoire
Chaque exécution retourne un dictionnaire contenant : `nom_test`, `statistique` (arrondie à 4 décimales), `p_value`, `significatif` (`bool`), `hypothese_nulle` (`str`), et `explication_pedagogique` (2 à 3 phrases claires expliquant si l'on rejette $H_0$ au seuil de 5 % et ce que cela signifie concrètement sur les Pokémon).