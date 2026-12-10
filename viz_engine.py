"""viz_engine — Phase 3 (Data Scientist).

Visualisations du Pokéland Data Explorer, selon la charte graphique du skill
`pokedex-palette` :

1. uniquement matplotlib.pyplot + seaborn ;
2. chaque fonction accepte `image_pokemon_ref` (Path/str vers un PNG du cache,
   ou None) et retourne un matplotlib.figure.Figure prêt pour st.pyplot(fig) ;
3. les couleurs sont extraites dynamiquement avec `pokepalette` (pokedex_core),
   à raison d'exactement i couleurs = nombre de catégories/séries tracées ; si
   `image_pokemon_ref` est None ou introuvable, on prend la première image
   valide de POKEMON_GALLERY ;
4. `fig.tight_layout()` et `sns.despine()` systématiques.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from PIL import Image

from pokedex_core import POKEMON_GALLERY, couleurs_principales, pokepalette

STATS_RADAR = ["hp", "attaque", "defense", "sp_atk", "sp_def", "vitesse"]


def _image_ref(image_pokemon_ref=None):
    """Image de référence pour la palette : `image_pokemon_ref` si valide,
    sinon la première image PNG valide trouvée dans POKEMON_GALLERY."""
    if image_pokemon_ref is not None and Path(image_pokemon_ref).exists():
        return str(image_pokemon_ref)
    for p in sorted(POKEMON_GALLERY.glob("*.png")):
        try:
            Image.open(p).verify()
            return str(p)
        except Exception:
            continue
    raise FileNotFoundError("Aucune image PNG valide trouvée dans POKEMON_GALLERY")


def _palette(image_pokemon_ref, i):
    """Exactement i couleurs extraites de l'image de référence du Pokémon."""
    return pokepalette(_image_ref(image_pokemon_ref), i=max(int(i), 1))


def viz_types(df, image_pokemon_ref=None):
    """Diagramme en barres horizontales des types les plus courants."""
    df_evolved = df.assign(type=df["type"].str.split("/")).explode("type")
    pokecount = df_evolved["type"].value_counts().sort_values(ascending=True)
    couleurs = _palette(image_pokemon_ref, len(pokecount))
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(pokecount.index, pokecount.values, color=couleurs)
    ax.set_xlabel("Nombre de Pokémon")
    ax.set_title("Les types les plus courants")
    sns.despine()
    fig.tight_layout()
    return fig


def viz_generations(df, image_pokemon_ref=None):
    """Nombre de Pokémon de l'échantillon par génération."""
    pokecount = df["generation"].value_counts().sort_index()
    couleurs = _palette(image_pokemon_ref, len(pokecount))
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.bar(pokecount.index, pokecount.values, color=couleurs)
    ax.set_xticks(pokecount.index)
    ax.set_xlabel("Génération")
    ax.set_ylabel("Nombre")
    ax.set_title("Pokémon de l'échantillon par génération")
    sns.despine()
    fig.tight_layout()
    return fig


def viz_regression(df, image_pokemon_ref=None):
    """Régression taille -> poids, en valeurs brutes puis en log10."""
    palette = _palette(image_pokemon_ref, 5)
    pokecolours = np.random.choice(palette, size=len(df)).tolist()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 4))
    sns.regplot(data=df, x="taille_m", y="poids_kg", scatter=True, ax=ax1,
                scatter_kws={"color": pokecolours}, line_kws={"color": palette[0]})
    ax1.set_xlabel("Taille (m)")
    ax1.set_ylabel("Poids (kg)")
    ax1.set_title("Valeurs brutes")
    sns.regplot(data=df, x=np.log10(df["taille_m"]), y=np.log10(df["poids_kg"]), scatter=True, ax=ax2,
                scatter_kws={"color": pokecolours}, line_kws={"color": palette[0]})
    ax2.set_xlabel("log10 de la taille")
    ax2.set_ylabel("log10 du poids")
    ax2.set_title("En logarithme")
    sns.despine()
    fig.tight_layout()
    return fig


def viz_distribution(df, colonne, image_pokemon_ref=None):
    """Histogramme (avec densité) d'une colonne continue, coloré par le Pokémon de référence."""
    if colonne not in df.columns:
        raise KeyError(f"Colonne inconnue : {colonne!r}")
    palette = _palette(image_pokemon_ref, 3)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(data=df, x=colonne, kde=True, color=palette[0], ax=ax)
    ax.set_xlabel(colonne)
    ax.set_ylabel("Nombre de Pokémon")
    ax.set_title(f"Distribution de « {colonne} »")
    sns.despine()
    fig.tight_layout()
    return fig


def viz_radar_pokemon(df, nom_pokemon, image_pokemon_ref=None):
    """Radar des six base stats d'un Pokémon, comparé à la moyenne de l'échantillon."""
    ligne = df[df["nom"] == nom_pokemon]
    if ligne.empty:
        raise ValueError(f"Pokémon {nom_pokemon!r} absent du DataFrame")
    ligne = ligne.iloc[0]
    palette = _palette(image_pokemon_ref, 2)
    angles = np.linspace(0, 2 * np.pi, len(STATS_RADAR), endpoint=False).tolist()
    angles += angles[:1]
    fig = plt.figure(figsize=(6, 6))
    ax = fig.add_subplot(111, polar=True)
    for valeurs, couleur, label in [
        ([ligne[s] for s in STATS_RADAR], palette[0], nom_pokemon),
        ([df[s].mean() for s in STATS_RADAR], palette[1], "Moyenne échantillon"),
    ]:
        vals = list(valeurs) + valeurs[:1]
        ax.plot(angles, vals, color=couleur, linewidth=2, label=label)
        ax.fill(angles, vals, color=couleur, alpha=0.15)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(STATS_RADAR)
    ax.set_title(f"Base stats de {nom_pokemon}")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    try:
        sns.despine()
    except KeyError:
        # axe polaire : pas de spines cartésiennes, on masque la bordure polaire
        ax.spines["polar"].set_visible(False)
    fig.tight_layout()
    return fig


def viz_palettes_type(df, type_choisi, n=6, image_pokemon_ref=None):
    """Grille (image + couleurs dominantes) des n premiers Pokémon d'un type."""
    evolved_df = df.assign(type=df["type"].str.split("/")).explode("type")
    selection = evolved_df[evolved_df["type"] == type_choisi].head(n).copy()
    fig, axes = plt.subplots(2, n, figsize=(12, 3))
    for ax in axes.flat:
        ax.axis("off")
    for i, (_, pokemon) in enumerate(selection.iterrows()):
        axes[0, i].imshow(Image.open(pokemon["image"]))
        axes[0, i].set_title(pokemon["nom"])
        axes[0, i].axis("off")
        axes[1, i].imshow(np.array([couleurs_principales(pokemon["image"])], dtype=np.uint8))
        axes[1, i].axis("off")
    fig.suptitle(f"Type {type_choisi} (palette de référence : {_image_ref(image_pokemon_ref)})")
    sns.despine()
    fig.tight_layout()
    return fig
