# SCHEMA.md — Contrat de données du Pokéland Data Explorer

Ce fichier fait autorité sur l'arborescence cible et sur le schéma des colonnes du
DataFrame. Toute phase ultérieure (scraper, stats, viz, app) lit ce schéma et
`pokedex_core.py` avant de coder. Tout export de données passe obligatoirement par
`exporter_donnees_contraintes()` (CSV ou JSON uniquement, UTF-8).

## 1. Arborescence cible

```
dm_python_s1/
├── AGENTS.md
├── SCHEMA.md                  # ce fichier — autorité sur le schéma des données
├── pyproject.toml
├── pokedex_core.py            # Phase 1 (Architecte) : constantes, caches, extraction, graphes
├── scraper_service.py         # Phase 2 (Data Engineer) : scraper étendu + export contraint
├── stats_engine.py            # Phase 3 (Data Scientist) : moteur statistique
├── viz_engine.py              # Phase 3 (Data Scientist) : visualisations
├── app.py                     # Phase 4 (Streamlit Builder) : application Streamlit
├── data/
│   ├── pokedex_60.csv         # export contraint, UTF-8 (60 Pokémon)
│   └── pokedex_60.json        # export contraint, UTF-8 (idem)
├── cache_html/                # POKEMON_CENTER — cache des fiches HTML (gitignored)
│   ├── pokedex_all.html
│   └── <pokemon>.html
└── cache_images/              # POKEMON_GALLERY — sprites PNG (gitignored)
    └── <pokemon>.png
```

Constantes de cache définies dans `pokedex_core.py` :

| Constante | Valeur | Rôle |
|---|---|---|
| `RONFLEX` | `1.0` | pause (s) entre deux requêtes HTTP |
| `POKEMON_TRAINER` | User-Agent personnalisé | en-tête `User-Agent` des requêtes |
| `URL_POKEDEX` | `https://pokemondb.net` | racine du site scrapé |
| `URL_POKEDEX_ALL` | `urljoin(URL_POKEDEX, "/pokedex/all")` | table complète du Pokédex |
| `POKEMON_CENTER` | `Path("cache_html")` | cache HTML |
| `POKEMON_GALLERY` | `Path("cache_images")` | cache images |

## 2. Inspection de la structure HTML (fiche témoin)

Fiche témoin : `cache_html/salazzle.html` (pokemondb.net). Seules les balises
`<h2>`, `<h3>` et `<th>` de `<main>` sont inspectées.

**`<h2>` de `<main>`** (dans l'ordre) : `Pokédex data`, `Training`, `Breeding`,
`Base stats`, `Type defenses`, `Evolution chart`, `<Nom> changes`,
`Pokédex entries`, `Moves learned by <Nom>`, `<Nom> sprites`, `Where to find <Nom>`, ...

**`<h3>` de `<main>`** (sous le `<h2>` `Moves learned by <Nom>`) :
`Moves learnt by level up`, `Moves learnt by TM`, `Moves learnt on evolution`, `Egg moves`.

**Règle d'extraction** : pour une section, prendre le `<h2>` visé dans `<main>`,
puis la table qui le suit (`find_next("table")`), puis lire ses lignes `<tr>`
(`<th>` = libellé, `<td>` = valeur).

**`<th>` par section** :

| Section (h2) | th |
|---|---|
| `Pokédex data` | National №, Type, Species, Height, Weight, Abilities, Local № |
| `Training` | EV yield, Catch rate, BaseFriendship, Base Exp., Growth Rate |
| `Breeding` | Egg Groups, Gender, Egg cycles |
| `Base stats` | HP, Attack, Defense, Sp. Atk, Sp. Def, Speed, Total |

Détail de la table `Base stats` : chaque ligne a `td = [base, <bar>, min, max]`
(la 2e cellule est la barre graphique, vide en texte) ; la ligne `Total` n'a que sa base.

## 3. Schéma exact du DataFrame

Une ligne par Pokémon. Échantillon cible : 60 Pokémon régulièrement espacés dans
le Pokédex (`choisir(liste_pokemon(), 60)`), exporté dans `data/pokedex_60.csv` / `.json`.

| # | Colonne | Type pandas | Source HTML | Exemple (Salazzle) |
|---|---|---|---|---|
| 1 | `numero` | `int64` | h2 `Pokédex data` → th `National №` | `758` |
| 2 | `nom` | `str` | `<h1>` de la fiche | `"Salazzle"` |
| 3 | `type` | `str` (`"T1"` ou `"T1/T2"`) | h2 `Pokédex data` → th `Type`, liens `<a>` joints par `/` | `"Poison/Fire"` |
| 4 | `generation` | `Int64` (nullable) | texte d'intro : `introduced in Generation N` | `7` |
| 5 | `taille_m` | `float64` | h2 `Pokédex data` → th `Height`, via `extraire_nombre` | `1.2` |
| 6 | `poids_kg` | `float64` | h2 `Pokédex data` → th `Weight`, via `extraire_nombre` | `22.2` |
| 7 | `image` | `str` | `<main>` → `<img src>`, téléchargée dans `POKEMON_GALLERY` | `"cache_images/salazzle.png"` |
| 8 | `texte` | `str` | `<main>` → `<p>` (recursive=False), joints par un espace | `"It secretes a poison..."` |
| 9 | `hp` | `int64` | h2 `Base stats` → th `HP` → 1er `td` | `68` |
| 10 | `attaque` | `int64` | th `Attack` | `64` |
| 11 | `defense` | `int64` | th `Defense` | `60` |
| 12 | `sp_atk` | `int64` | th `Sp. Atk` | `111` |
| 13 | `sp_def` | `int64` | th `Sp. Def` | `60` |
| 14 | `vitesse` | `int64` | th `Speed` | `117` |
| 15 | `total` | `int64` | h2 `Base stats` → th `Total` | `480` |
| 16 | `ev_yield` | `str` | h2 `Training` → th `EV yield` | `"2 Speed"` |
| 17 | `catch_rate` | `int64` | th `Catch rate`, 1er entier | `45` |
| 18 | `base_friendship` | `Int64` (nullable) | th `BaseFriendship`, 1er entier ; `—` côté site → null | `50` |
| 19 | `base_exp` | `Int64` (nullable) | th `Base Exp.`, 1er entier ; `—` côté site → null | `168` |
| 20 | `growth_rate` | `str` | th `Growth Rate` | `"Medium Fast"` |
| 21 | `egg_groups` | `str` (`"G1/G2"`, ou `"Undiscovered"`) | h2 `Breeding` → th `Egg Groups`, liens `<a>` joints par `/` | `"Dragon/Monster"` |
| 22 | `gender` | `str` | th `Gender` | `"0% male,100% female"` |
| 23 | `egg_cycles` | `Int64` (nullable) | th `Egg cycles`, 1er entier ; `—` côté site → null | `20` |

Note (phase 2) : `base_friendship`, `base_exp` et `egg_cycles` valent `—` (tiret) dans
certaines fiches (ex. Pecharunt #1025) ; elles sont donc nullables (`Int64`), comme
`generation`.

Ordre des colonnes dans le DataFrame : `numero, nom, type, generation, taille_m,
poids_kg, image, texte, hp, attaque, defense, sp_atk, sp_def, vitesse, total,
ev_yield, catch_rate, base_friendship, base_exp, growth_rate, egg_groups, gender,
egg_cycles`.

Extraction : `pokedex_core.extraire_fiche(url)` produit exactement ce dictionnaire ;
`construire_df(adresses)` en fait le DataFrame.

## 4. Contrat d'export

- Formats autorisés : **CSV** et **JSON** uniquement, encodage **UTF-8**.
- Toute persistance passe par `exporter_donnees_contraintes()` (défini en phase 2
  dans `scraper_service.py`).
- Cibles : `data/pokedex_60.csv` et `data/pokedex_60.json`.
- Pas de re-scraping au changement de filtre : le scraping s'appuie sur les caches
  `cache_html/` / `cache_images/` avec le palier `RONFLEX = 1.0`.
