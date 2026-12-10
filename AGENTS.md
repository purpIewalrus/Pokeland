## Configuration globale (`.vibe/config.toml`)

- `default_agent = "conkeldurr"` : l'Architecte est le point d'entrée.
- `active_model = "mistral-large-latest"`.
- `default_approval_policy = "accept-edits"`.
- 4 agents et 3 skills activés (noms ci-dessus).

## Rôles des sous-agents (pipeline en 4 phases)

| Agent | Phase | Responsabilité | Fichiers produits | Skills / contraintes |
|---|---|---|---|---|
| `conkeldurr` (Architecte) | 1 | Refactorise `functions.py` → `pokedex_core.py` (constantes, regex `extraire_nombre`, `np.random.seed(42)`), inspecte `<h2>/<h3>/<th>` de `<main>` | `pokedex_core.py`, `SCHEMA.md` | aucun skill |
| `gurdurr` (Data Engineer) | 2 | Scraper étendu + export contraint CSV/JSON | `scraper_service.py`, `data/pokedex_60.csv` | `write_file` limité à `scraper_service.py` et `data/*` |
| `timburr` (Data Scientist) | 3 | Moteur statistique (typage auto + tests) et dataviz | `stats_engine.py`, `viz_engine.py` | skills `stats-selector` + `pokedex-palette` ; `read_file` interdit sur `cache_html/` et `cache_images/` |
| `tinkaton` (Streamlit Builder & QA) | 4 | Application Streamlit + validation | `app.py` | skill `streamlit-qa` (session_state, export contraint, `py_compile`) |

## Règles de collaboration

1. **Ordre des phases** : chaque agent lit `SCHEMA.md` et `pokedex_core.py` avant de coder ; ne jamais modifier un module d'une phase antérieure sans prévenir.
2. **Contrat de données** : `SCHEMA.md` fait autorité sur les colonnes et types du DataFrame ; tout export passe obligatoirement par `exporter_donnees_contraintes()` (CSV/JSON uniquement, UTF-8).
3. **Caches** : `POKEMON_CENTER = Path("cache_html")`, `POKEMON_GALLERY = Path("cache_images")` — le scraping s'appuie sur le cache avec le paliers `RONFLEX = 1.0` ; aucun re-scraping au changement de filtre (state Streamlit).
4. **Visualisation** : uniquement `matplotlib` + `seaborn`, couleurs extraites via `pokepalette()` depuis l'image du Pokémon (skill `pokedex-palette`).
5. **Statistiques** : appliquer la matrice de décision du skill `stats-selector` (Shapiro-Wilk, Chi2, Pearson/Spearman, t-test/Mann-Whitney, ANOVA/Kruskal-Wallis, Fisher/Chi2 d'indépendance) avec sortie structurée (`nom_test`, `statistique`, `p_value`, `significatif`, `hypothese_nulle`, `explication_pedagogique`).
6. **Vérification** : avant toute livraison de `app.py`, exécuter la checklist du skill `streamlit-qa` (`python -m py_compile ...` + import à blanc + lecture de `data/pokedex_60.csv`).

## Environnement

- Gestionnaire : `uv` (venv `.venv`, Python ≥ 3.12, voir `pyproject.toml` / `.python-version`).
- Dépendances principales : `requests`, `bs4`, `pandas`, `numpy`, `matplotlib`, `seaborn` (+ `scipy` pour les tests).