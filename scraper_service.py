"""scraper_service — Phase 2 (Data Engineer).

Scraper étendu : construit l'échantillon de 60 Pokémon régulièrement espacés
dans le Pokédex, en s'appuyant uniquement sur les caches (cache_html/,
cache_images/ — aucun re-scraping), puis exporte les données de façon contrainte.

Contrat de données : SCHEMA.md (23 colonnes, ordre exact) fait autorité.
Tout export passe obligatoirement par `exporter_donnees_contraintes()` :
CSV ou JSON uniquement, encodage UTF-8.
"""

import io
from pathlib import Path

import pandas as pd

import pokedex_core as pc

N_POKEMON = 60
DATA_DIR = Path("data")

# Contrat de colonnes (SCHEMA.md §3), dans l'ordre exact du DataFrame
COLONNES_SCHEMA = [
    "numero", "nom", "type", "generation", "taille_m", "poids_kg", "image", "texte",
    "hp", "attaque", "defense", "sp_atk", "sp_def", "vitesse", "total",
    "ev_yield", "catch_rate", "base_friendship", "base_exp", "growth_rate",
    "egg_groups", "gender", "egg_cycles",
]

EXTENSIONS_AUTORISEES = {".csv", ".json"}


def scraper_echantillon(n=N_POKEMON):
    """Renvoie le DataFrame de n Pokémon régulièrement espacés, lu dans le cache."""
    adresses = pc.liste_pokemon()          # cache_html/pokedex_all.html
    echantillon = pc.choisir(adresses, n)  # adresses régulièrement espacées
    df = pc.construire_df(echantillon)     # fiches lues dans cache_html/, images dans cache_images/
    return valider_schema(df)


def valider_schema(df):
    """Vérifie les colonnes contre SCHEMA.md et les réordonne ; lève ValueError sinon."""
    manquantes = [c for c in COLONNES_SCHEMA if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes par rapport à SCHEMA.md : {manquantes}")
    return df[COLONNES_SCHEMA]


def exporter_donnees_contraintes(df, chemin):
    """Export contraint : CSV ou JSON uniquement, UTF-8. Renvoie le chemin écrit."""
    chemin = Path(chemin)
    ext = chemin.suffix.lower()
    if ext not in EXTENSIONS_AUTORISEES:
        raise ValueError(
            f"Extension {ext!r} interdite : seuls .csv et .json sont autorisés (SCHEMA.md §4)"
        )
    if ext == ".csv":
        df.to_csv(chemin, index=False, encoding="utf-8")
    else:
        pokebuf = io.StringIO()
        df.to_json(pokebuf, orient="records", force_ascii=False, indent=2)
        chemin.write_text(pokebuf.getvalue(), encoding="utf-8")
    return chemin


def produire_pokedex(n=N_POKEMON, dossier=DATA_DIR):
    """Scrape l'échantillon depuis le cache et exporte data/pokedex_<n>.csv et .json."""
    df = scraper_echantillon(n)
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    exporter_donnees_contraintes(df, dossier / f"pokedex_{n}.csv")
    exporter_donnees_contraintes(df, dossier / f"pokedex_{n}.json")
    return df


if __name__ == "__main__":
    pokedf = produire_pokedex()
    print(f"{len(pokedf)} Pokémon exportés dans {DATA_DIR}/ (CSV + JSON, UTF-8)")
