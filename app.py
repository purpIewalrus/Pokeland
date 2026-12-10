"""app.py — Phase 4 (Streamlit Builder & QA).

Application Streamlit du Pokéland Data Explorer.

- Les données sont chargées une fois dans `st.session_state["df_pokedex"]`
  (depuis data/pokedex_60.csv, ou re-scrapées depuis le cache) : aucun
  re-scraping au changement de filtre.
- Le bouton de scraping affiche une estimation du temps via
  `estimer_temps_scraping()` avant exécution.
- Tout export (st.download_button) passe obligatoirement par
  `exporter_donnees_contraintes()` : CSV ou JSON uniquement, UTF-8.
"""

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from scraper_service import N_POKEMON, DATA_DIR, exporter_donnees_contraintes, produire_pokedex
from stats_engine import diagnostiquer, executer_test
import viz_engine as ve

CSV_PATH = DATA_DIR / f"pokedex_{N_POKEMON}.csv"


def estimer_temps_scraping(n=N_POKEMON):
    """Estimation du temps de scraping depuis le cache (~0.05 s par fiche constatés)."""
    return n * 0.05


@st.cache_data
def charger_pokedex():
    """Lit data/pokedex_60.csv (UTF-8) — aucun scraping ici."""
    return pd.read_csv(CSV_PATH, encoding="utf-8")


def main():
    st.set_page_config(page_title="Pokéland Data Explorer", page_icon="🔴", layout="wide")
    st.title("Pokéland Data Explorer")
    st.caption("60 Pokémon régulièrement espacés dans le Pokédex — données en cache, stats scipy, viz matplotlib/seaborn.")

    # --- Données en session_state : aucun re-scraping au changement de filtre ---
    if "df_pokedex" not in st.session_state:
        st.session_state.df_pokedex = charger_pokedex()
    df = st.session_state.df_pokedex

    # --- Barre latérale : données + filtres ---
    st.sidebar.header("Données")
    st.sidebar.info(f"Temps estimé du scraping cache : ~{estimer_temps_scraping():.1f} s pour {N_POKEMON} fiches.")
    if st.sidebar.button("Re-scraper depuis le cache"):
        with st.spinner(f"Scraping de {N_POKEMON} fiches depuis le cache (estimé ~{estimer_temps_scraping():.1f} s)..."):
            st.session_state.df_pokedex = produire_pokedex()
        df = st.session_state.df_pokedex
        st.sidebar.success(f"{len(df)} Pokémon rechargés depuis le cache.")

    types = sorted({t for s in df["type"] for t in s.split("/")})
    type_sel = st.sidebar.selectbox("Type", ["Tous"] + types)
    gens = sorted(int(g) for g in df["generation"].dropna().unique())
    gen_sel = st.sidebar.multiselect("Générations", gens, default=gens)
    nom_q = st.sidebar.text_input("Nom contient", "")

    mask = df["generation"].isin(gen_sel) & df["nom"].str.contains(nom_q, case=False, na=False)
    if type_sel != "Tous":
        mask &= df["type"].str.split("/").apply(lambda lst: type_sel in lst)
    df_f = df[mask].reset_index(drop=True)
    st.sidebar.write(f"**{len(df_f)}** / {len(df)} Pokémon affichés")

    onglets = st.tabs(["Fiches", "Statistiques", "Visualisations", "Export"])

    # --- Onglet Fiches ---
    with onglets[0]:
        if df_f.empty:
            st.warning("Aucun Pokémon ne correspond aux filtres.")
        else:
            nom_sel = st.selectbox("Pokémon", df_f["nom"].tolist())
            ligne = df_f[df_f["nom"] == nom_sel].iloc[0]
            col_img, col_desc = st.columns([1, 2])
            with col_img:
                st.image(ligne["image"], caption=ligne["image"])
            with col_desc:
                st.subheader(f"#{int(ligne['numero'])} — {ligne['nom']}")
                st.write(f"**Type** : {ligne['type']} — **Génération** : {int(ligne['generation'])}")
                st.write(f"**Taille** : {ligne['taille_m']} m — **Poids** : {ligne['poids_kg']} kg")
                st.write(f"**Talent** : {ligne['ev_yield']} — **Taux de capture** : {int(ligne['catch_rate'])}")
                st.write(f"**Groupes œuf** : {ligne['egg_groups']} — **Cycles** : {ligne['egg_cycles']}")
                st.write(f"**Sexe** : {ligne['gender']} — **Croissance** : {ligne['growth_rate']}")
                st.caption(ligne["texte"][:400] + ("…" if len(ligne["texte"]) > 400 else ""))
            st.write("**Base stats**")
            cols = st.columns(7)
            for col, stat in zip(cols, ["hp", "attaque", "defense", "sp_atk", "sp_def", "vitesse", "total"]):
                col.metric(stat, int(ligne[stat]))

    # --- Onglet Statistiques ---
    with onglets[1]:
        st.write("Typage automatique des colonnes (skill stats-selector) :")
        st.json(diagnostiquer(df_f))
        col_x = st.selectbox("Variable X", df_f.columns.tolist())
        col_y = st.selectbox("Variable Y (test bivarié, facultatif)", ["— aucune —"] + df_f.columns.tolist())
        if st.button("Lancer le test statistique"):
            y = None if col_y == "— aucune —" else col_y
            res = executer_test(df_f, col_x, y)
            st.json(res)
            if res["significatif"]:
                st.success(f"{res['nom_test']} : significatif au seuil de 5 % (p = {res['p_value']:.4g}).")
            else:
                st.info(f"{res['nom_test']} : non significatif au seuil de 5 % (p = {res['p_value']:.4g}).")
            st.write(res["explication_pedagogique"])

    # --- Onglet Visualisations ---
    with onglets[2]:
        if df_f.empty:
            st.warning("Aucun Pokémon ne correspond aux filtres.")
        else:
            ref_nom = st.selectbox("Pokémon de référence pour la palette", df_f["nom"].tolist())
            image_ref = df_f.loc[df_f["nom"] == ref_nom, "image"].iloc[0]
            choix = st.selectbox(
                "Visualisation",
                ["Types", "Générations", "Régression taille/poids", "Distribution", "Radar d'un Pokémon", "Palettes d'un type"],
            )
            if choix == "Types":
                st.pyplot(ve.viz_types(df_f, image_pokemon_ref=image_ref))
            elif choix == "Générations":
                st.pyplot(ve.viz_generations(df_f, image_pokemon_ref=image_ref))
            elif choix == "Régression taille/poids":
                st.pyplot(ve.viz_regression(df_f, image_pokemon_ref=image_ref))
            elif choix == "Distribution":
                continues = [c for c, t in diagnostiquer(df_f).items() if t == "continue"]
                colonne = st.selectbox("Colonne continue", continues)
                st.pyplot(ve.viz_distribution(df_f, colonne, image_pokemon_ref=image_ref))
            elif choix == "Radar d'un Pokémon":
                nom_radar = st.selectbox("Pokémon du radar", df_f["nom"].tolist())
                st.pyplot(ve.viz_radar_pokemon(df_f, nom_radar, image_pokemon_ref=image_ref))
            else:
                types_f = sorted({t for s in df_f["type"] for t in s.split("/")})
                type_choisi = st.selectbox("Type", types_f)
                n = st.slider("Nombre de Pokémon affichés", 2, 8, 6)
                st.pyplot(ve.viz_palettes_type(df_f, type_choisi, n=n, image_pokemon_ref=image_ref))

    # --- Onglet Export : passent obligatoirement par exporter_donnees_contraintes ---
    with onglets[3]:
        st.write(f"Export du DataFrame filtré ({len(df_f)} Pokémon) — CSV/JSON uniquement, UTF-8.")
        with tempfile.TemporaryDirectory() as td:
            chemin_csv = Path(td) / "export.csv"
            exporter_donnees_contraintes(df_f, chemin_csv)
            chemin_json = Path(td) / "export.json"
            exporter_donnees_contraintes(df_f, chemin_json)
            c1, c2 = st.columns(2)
            c1.download_button(
                "Télécharger CSV", data=chemin_csv.read_bytes(),
                file_name="pokedex_filtre.csv", mime="text/csv",
            )
            c2.download_button(
                "Télécharger JSON", data=chemin_json.read_bytes(),
                file_name="pokedex_filtre.json", mime="application/json",
            )


if __name__ == "__main__":
    main()
