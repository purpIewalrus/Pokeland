"""stats_engine — Phase 3 (Data Scientist).

Moteur statistique : typage automatique des colonnes et sélection du test
rigoureux selon la matrice de décision du skill `stats-selector`
(scipy.stats, seuil alpha = 0.05) :

- 1 continue             -> Shapiro-Wilk (normalité)
- 1 catégorielle/binaire -> Chi2 d'ajustement (vs répartition uniforme)
- 2 continues            -> Pearson si les deux sont normales, sinon Spearman
- 1 continue + 1 binaire -> t-test de Student (Welch) si normalité dans chaque
                             groupe, sinon U de Mann-Whitney
- 1 continue + 1 catégorielle (>= 3 groupes) -> ANOVA à un facteur si normalité,
                             sinon Kruskal-Wallis
- 2 catégorielles/binaires -> Fisher exact si table 2x2, sinon Chi2 d'indépendance

Chaque test retourne un dictionnaire structuré :
    nom_test, statistique (arrondie à 4 décimales), p_value, significatif (bool),
    hypothese_nulle (str), explication_pedagogique (str)
"""

import numpy as np
import pandas as pd
from scipy import stats

SEUIL_ALPHA = 0.05


# ---------------------------------------------------------------------------
# Typage automatique (skill stats-selector §1)
# ---------------------------------------------------------------------------

def type_colonne(serie):
    """Type d'une colonne : 'binaire' (2 modalités), 'categorielle' (texte ou
    numérique à moins de 10 modalités) ou 'continue' (numérique, >= 10 modalités)."""
    s = serie.dropna()
    n = s.nunique()
    if pd.api.types.is_bool_dtype(s):
        return "binaire" if n == 2 else "categorielle"
    if (
        pd.api.types.is_object_dtype(s)
        or pd.api.types.is_string_dtype(s)
        or isinstance(s.dtype, pd.CategoricalDtype)
    ):
        return "binaire" if n == 2 else "categorielle"
    if n == 2:
        return "binaire"
    if n < 10:
        return "categorielle"
    return "continue"


def diagnostiquer(df):
    """Renvoie le typage automatique de chaque colonne du DataFrame."""
    return {col: type_colonne(df[col]) for col in df.columns}


# ---------------------------------------------------------------------------
# Format de sortie structuré (skill stats-selector §3)
# ---------------------------------------------------------------------------

def _resultat(nom_test, statistique, p_value, hypothese_nulle, explication_pedagogique):
    p_value = float(p_value)
    return {
        "nom_test": nom_test,
        "statistique": round(float(statistique), 4),
        "p_value": p_value,
        "significatif": bool(p_value < SEUIL_ALPHA),
        "hypothese_nulle": hypothese_nulle,
        "explication_pedagogique": explication_pedagogique,
    }


def _verdict(p_value):
    """(verbe, complément) selon que l'on rejette ou non H0 au seuil de 5 %."""
    if p_value < SEUIL_ALPHA:
        return "rejette", "significativement"
    return "ne rejette pas", "pas significativement"


# ---------------------------------------------------------------------------
# Tests univariés
# ---------------------------------------------------------------------------

def test_normalite(serie, label=None):
    """Shapiro-Wilk : la variable suit-elle une loi normale ?"""
    label = label if label is not None else str(getattr(serie, "name", "variable"))
    s = serie.dropna()
    if len(s) < 3:
        raise ValueError(f"Shapiro-Wilk exige au moins 3 observations ({label} : {len(s)})")
    w, p = stats.shapiro(s)
    verbe, comp = _verdict(p)
    if p < SEUIL_ALPHA:
        consequence = "les valeurs s'écartent d'une cloche normale ; privilégier les tests non paramétriques"
    else:
        consequence = "les tests paramétriques (t-test, ANOVA, Pearson) sont envisageables"
    expli = (
        f"Le test de Shapiro-Wilk appliqué à « {label} » donne W = {w:.4f} et p = {p:.4f}. "
        f"Au seuil de 5 %, on {verbe} l'hypothèse nulle de normalité : la distribution de « {label} » "
        f"en est {comp} différente. "
        f"Concrètement, sur les Pokémon de l'échantillon, {consequence} pour « {label} »."
    )
    return _resultat(
        "Shapiro-Wilk (normalité)",
        w,
        p,
        f"La variable « {label} » suit une loi normale.",
        expli,
    )


def test_chi2_ajustement(serie, label=None):
    """Chi2 d'ajustement : les modalités sont-elles équiréparties ?"""
    label = label if label is not None else str(getattr(serie, "name", "variable"))
    counts = serie.value_counts()
    k = len(counts)
    if k < 2:
        raise ValueError(f"Chi2 d'ajustement exige au moins 2 modalités ({label} : {k})")
    chi2, p = stats.chisquare(counts.values)  # hypothèse uniforme par défaut
    verbe, _ = _verdict(p)
    if p < SEUIL_ALPHA:
        consequence = f"certaines valeurs de « {label} » dominent nettement l'échantillon"
    else:
        consequence = f"aucune valeur de « {label} » ne domine anormalement"
    expli = (
        f"Le Chi2 d'ajustement sur « {label} » ({k} modalités) donne chi2 = {chi2:.4f} et p = {p:.4f}. "
        f"Au seuil de 5 %, on {verbe} l'hypothèse d'équirépartition : les modalités de « {label} » "
        f"{'ne sont pas uniformément réparties' if p < SEUIL_ALPHA else 'ne présentent pas de déséquilibre significatif'}. "
        f"Concrètement, sur les 60 Pokémon, {consequence}."
    )
    return _resultat(
        "Chi2 d'ajustement (équité des modalités)",
        chi2,
        p,
        f"Les modalités de « {label} » sont réparties uniformément.",
        expli,
    )


# ---------------------------------------------------------------------------
# Tests bivariés
# ---------------------------------------------------------------------------

def test_correlation(x, y, label_x=None, label_y=None):
    """Pearson si x et y sont normales toutes deux, sinon Spearman."""
    label_x = label_x if label_x is not None else str(getattr(x, "name", "x"))
    label_y = label_y if label_y is not None else str(getattr(y, "name", "y"))
    data = pd.DataFrame({"x": x, "y": y}).dropna()
    xs, ys = data["x"], data["y"]
    _, p_x = stats.shapiro(xs)
    _, p_y = stats.shapiro(ys)
    if p_x > SEUIL_ALPHA and p_y > SEUIL_ALPHA:
        nom = "Corrélation de Pearson"
        r, p = stats.pearsonr(xs, ys)
        lien = "linéaire"
        h0 = f"Il n'existe pas de corrélation linéaire entre « {label_x} » et « {label_y} » (rho = 0)."
    else:
        nom = "Corrélation de Spearman"
        r, p = stats.spearmanr(xs, ys)
        lien = "monotone"
        h0 = f"Il n'existe pas de corrélation monotone entre « {label_x} » et « {label_y} » (rho = 0)."
    verbe, _ = _verdict(p)
    sens = "positive" if r > 0 else "négative"
    if p < SEUIL_ALPHA:
        consequence = (
            f"quand « {label_x} » augmente, « {label_y} » tend à "
            + ("augmenter" if r > 0 else "diminuer")
            + " chez les Pokémon de l'échantillon"
        )
    else:
        consequence = f"« {label_x} » et « {label_y} » ne présentent pas de lien {lien} utilisable ici"
    expli = (
        f"Après Shapiro-Wilk sur chaque variable (p_x = {p_x:.4f}, p_y = {p_y:.4f}), le test retenu est {nom} : "
        f"coefficient = {r:.4f}, p = {p:.4f}. Au seuil de 5 %, on {verbe} l'hypothèse nulle : "
        f"{'il existe une corrélation ' + lien + ' ' + sens + ' significative' if p < SEUIL_ALPHA else 'aucune corrélation ' + lien + ' significative'} "
        f"entre « {label_x} » et « {label_y} ». Concrètement, {consequence}."
    )
    return _resultat(nom, r, p, h0, expli)


def test_deux_groupes(x, y, label_x=None, label_y=None):
    """x continue, y binaire : t-test de Welch si normalité dans chaque groupe,
    sinon U de Mann-Whitney."""
    label_x = label_x if label_x is not None else str(getattr(x, "name", "x"))
    label_y = label_y if label_y is not None else str(getattr(y, "name", "y"))
    data = pd.DataFrame({"x": x, "y": y}).dropna()
    mods = sorted(data["y"].unique(), key=str)
    g1, g2 = (data.loc[data["y"] == m, "x"] for m in mods)
    _, p1 = stats.shapiro(g1)
    _, p2 = stats.shapiro(g2)
    if p1 > SEUIL_ALPHA and p2 > SEUIL_ALPHA:
        nom = "Test t de Student (Welch)"
        stat, p = stats.ttest_ind(g1, g2, equal_var=False)
        detail = "moyennes"
        h0 = f"Les moyennes de « {label_x} » sont égales dans les deux groupes « {label_y} » ({mods[0]} vs {mods[1]})."
    else:
        nom = "Test U de Mann-Whitney"
        stat, p = stats.mannwhitneyu(g1, g2)
        detail = "distributions (médianes)"
        h0 = f"Les distributions de « {label_x} » sont identiques dans les deux groupes « {label_y} » ({mods[0]} vs {mods[1]})."
    verbe, _ = _verdict(p)
    if p < SEUIL_ALPHA:
        consequence = f"« {label_x} » dépend significativement du groupe « {label_y} » ({mods[0]} vs {mods[1]})"
    else:
        consequence = f"« {label_x} » ne dépend pas significativement du groupe « {label_y} »"
    expli = (
        f"Shapiro-Wilk par groupe (p = {p1:.4f} et {p2:.4f}) oriente vers le {nom} : statistique = {stat:.4f}, p = {p:.4f}. "
        f"Au seuil de 5 %, on {verbe} l'hypothèse nulle : "
        f"{'les ' + detail + ' diffèrent significativement entre les deux groupes' if p < SEUIL_ALPHA else 'aucune différence significative entre les deux groupes'}. "
        f"Concrètement, pour les Pokémon de l'échantillon, {consequence}."
    )
    return _resultat(nom, stat, p, h0, expli)


def test_plusieurs_groupes(x, y, label_x=None, label_y=None):
    """x continue, y catégorielle (>= 3 groupes) : ANOVA si x normale, sinon Kruskal-Wallis."""
    label_x = label_x if label_x is not None else str(getattr(x, "name", "x"))
    label_y = label_y if label_y is not None else str(getattr(y, "name", "y"))
    data = pd.DataFrame({"x": x, "y": y}).dropna()
    groupes = [data.loc[data["y"] == m, "x"] for m in sorted(data["y"].unique(), key=str)]
    _, p_norm = stats.shapiro(data["x"])
    if p_norm > SEUIL_ALPHA:
        nom = "ANOVA à un facteur"
        stat, p = stats.f_oneway(*groupes)
        detail = "moyennes"
    else:
        nom = "Test de Kruskal-Wallis"
        stat, p = stats.kruskal(*groupes)
        detail = "distributions (rangs)"
    h0 = f"Les {detail} de « {label_x} » sont égales dans tous les groupes de « {label_y} » ({len(groupes)} groupes)."
    verbe, _ = _verdict(p)
    if p < SEUIL_ALPHA:
        consequence = f"« {label_x} » varie significativement selon « {label_y} » (au moins un groupe diffère)"
    else:
        consequence = f"« {label_x} » ne varie pas significativement selon « {label_y} »"
    expli = (
        f"Shapiro-Wilk sur « {label_x} » (p = {p_norm:.4f}) oriente vers le {nom} : statistique = {stat:.4f}, p = {p:.4f}. "
        f"Au seuil de 5 %, on {verbe} l'hypothèse nulle : "
        f"{'au moins un groupe de « ' + label_y + ' » diffère significativement pour « ' + label_x + ' »' if p < SEUIL_ALPHA else 'aucun groupe ne se distingue significativement'}. "
        f"Concrètement, chez les Pokémon de l'échantillon, {consequence}."
    )
    return _resultat(nom, stat, p, h0, expli)


def test_independance(x, y, label_x=None, label_y=None):
    """Deux variables catégorielles : Fisher exact si table 2x2, sinon Chi2 d'indépendance."""
    label_x = label_x if label_x is not None else str(getattr(x, "name", "x"))
    label_y = label_y if label_y is not None else str(getattr(y, "name", "y"))
    table = pd.crosstab(x, y)
    if table.shape == (2, 2):
        nom = "Test exact de Fisher"
        stat, p = stats.fisher_exact(table.values)
        h0 = f"Les variables « {label_x} » et « {label_y} » sont indépendantes (odds ratio = 1)."
    else:
        nom = "Test du Chi2 d'indépendance"
        stat, p, dof, _ = stats.chi2_contingency(table.values)
        h0 = f"Les variables « {label_x} » et « {label_y} » sont indépendantes."
    verbe, _ = _verdict(p)
    if p < SEUIL_ALPHA:
        consequence = f"« {label_x} » et « {label_y} » évoluent ensemble chez les Pokémon de l'échantillon"
    else:
        consequence = f"« {label_x} » et « {label_y} » ne semblent pas liés chez les Pokémon de l'échantillon"
    expli = (
        f"La table de contingence « {label_x} » x « {label_y} » ({table.shape[0]} x {table.shape[1]}) "
        f"mène au {nom} : statistique = {stat:.4f}, p = {p:.4f}. "
        f"Au seuil de 5 %, on {verbe} l'hypothèse nulle d'indépendance : "
        f"{'les deux variables sont significativement liées' if p < SEUIL_ALPHA else 'aucun lien significatif entre les deux variables'}. "
        f"Concrètement, {consequence}."
    )
    return _resultat(nom, stat, p, h0, expli)


# ---------------------------------------------------------------------------
# Dispatcher : matrice de décision (skill stats-selector §2)
# ---------------------------------------------------------------------------

def executer_test(df, col_x, col_y=None):
    """Applique la matrice de décision du skill stats-selector.

    - col_y is None : 1 variable -> Shapiro-Wilk (continue) ou Chi2 d'ajustement.
    - 2 continues   -> Pearson / Spearman.
    - continue + binaire -> t-test (Welch) / Mann-Whitney.
    - continue + catégorielle (>= 3) -> ANOVA / Kruskal-Wallis.
    - 2 catégorielles/binaires -> Fisher (2x2) / Chi2 d'indépendance.
    """
    if col_x not in df.columns:
        raise KeyError(f"Colonne inconnue : {col_x!r}")
    x = df[col_x]
    if col_y is None:
        if type_colonne(x) == "continue":
            return test_normalite(x, label=col_x)
        return test_chi2_ajustement(x, label=col_x)
    if col_y not in df.columns:
        raise KeyError(f"Colonne inconnue : {col_y!r}")
    y = df[col_y]
    tx, ty = type_colonne(x), type_colonne(y)
    # On ramène la variable continue en première position
    if tx != "continue" and ty == "continue":
        x, y = y, x
        col_x, col_y = col_y, col_x
        tx, ty = ty, tx
    if tx == "continue" and ty == "continue":
        return test_correlation(x, y, col_x, col_y)
    if tx == "continue" and ty == "binaire":
        return test_deux_groupes(x, y, col_x, col_y)
    if tx == "continue" and ty == "categorielle":
        return test_plusieurs_groupes(x, y, col_x, col_y)
    return test_independance(x, y, col_x, col_y)
