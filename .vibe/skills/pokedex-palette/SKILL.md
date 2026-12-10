---
name: pokedex-palette
description: Applique la charte graphique Pokémon (pokepalette, matplotlib, seaborn) à toute visualisation de données.
user-invocable: true
allowed-tools:
  - read_file
  - write_file
  - edit_file
---

# Charte Graphique Pokédex

Toute fonction de visualisation produite dans ce projet doit respecter les règles suivantes :

1. **Bibliothèques imposées :** Utilise exclusivement `matplotlib.pyplot` et `seaborn`. N'importe jamais `plotly`, `altair` ou `bokeh`.
2. **Signature standard :** Chaque fonction doit accepter `image_pokemon_ref` (chemin `Path` ou `str` vers un PNG du cache) et retourner un objet `matplotlib.figure.Figure` prêt pour `st.pyplot(fig)`.
3. **Extraction dynamique des couleurs :**
- Importe `pokepalette` depuis `pokedex_core.py`.
- Extrais exactement le nombre de couleurs `i` correspondant au nombre de catégories ou séries à tracer.
- Si `image_pokemon_ref` est `None` ou introuvable sur le disque, utilise la première image valide disponible dans `POKEMON_GALLERY`.
4. **Rendu :** Applique systématiquement `fig.tight_layout()` et désactive les grilles superflues (`sns.despine()`).