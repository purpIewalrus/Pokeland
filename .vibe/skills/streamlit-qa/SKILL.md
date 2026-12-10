---
name: streamlit-qa
description: Audite et teste l'application Streamlit (session_state, exports contraints, syntaxe et imports).
user-invocable: true
allowed-tools:
  - read_file
  - bash
  - edit_file
---

# Checklist de Validation Streamlit & QA

Exécute ces vérifications sur `app.py` et les modules importés :

1. **Gestion de l'état (`st.session_state`) :**
- Vérifie que le DataFrame chargé (`df_pokedex`) est stocké dans `st.session_state` afin qu'un changement de filtre ou de variable n'entraîne aucun re-scraping.
- Vérifie que le bouton de scraping affiche une estimation du temps via `estimer_temps_scraping()` *avant* exécution.
2. **Export contraint :**
- Vérifie que le `st.download_button` passe obligatoirement par `exporter_donnees_contraintes()` et n'autorise que les formats `CSV` et `JSON`.
3. **Tests automatisés via `bash` :**
- Lance `python -m py_compile pokedex_core.py scraper_service.py stats_engine.py viz_engine.py app.py`.
- Exécute un script Python d'import à blanc vérifiant que toutes les fonctions appelées dans `app.py` existent bien dans leurs modules respectifs et que `data/pokedex_60.csv` est lisible sans erreur.