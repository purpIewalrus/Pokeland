"""pokedex_core — noyau du Pokéland Data Explorer (phase 1).

Constantes, cache, extraction des fiches pokemondb.net et graphes de base.
Refactoring de functions.py : constantes définies, regex d'extraction
corrigée, images codées en dur retirées des graphes, graine numpy fixée.
"""

import re
import time
from pathlib import Path
from urllib.parse import urljoin

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import seaborn as sns
from bs4 import BeautifulSoup
from PIL import Image

# Graine fixée pour des visualisations reproductibles
np.random.seed(42)

# Constantes de configuration
RONFLEX = 1.0  # pause (en secondes) entre deux requêtes
POKEMON_TRAINER = "A DH student who's gotta scrape 'em all!"  # User-Agent
URL_POKEDEX = "https://pokemondb.net"
URL_POKEDEX_ALL = urljoin(URL_POKEDEX, "/pokedex/all")
POKEMON_CENTER = Path("cache_html")   # cache des fiches HTML
POKEMON_GALLERY = Path("cache_images")  # cache des illustrations PNG


# Petit bonus, pour habiller les visualisations aux couleurs de ses Pokémon favoris !
def pokepalette(chemin, i=3, n=60, ecart=60, fond=240):
  """Renvoie i couleurs hexadécimales dominante pour un Pokémon (sans le fond blanc)
  La fonction n'est pas demandée dans le cadre du devoir mais j'ai pensé que ça ferait joli :)
  J'avoue que j'ai eu un certain recours à l'IA pour celle-ci
  (mais je n'ai pas un prompt unique et défini, c'était plutôt un échange)
  Elle se base également en grande partie sur la fonction `couleurs_principales` qui me l'a inspirée
  Elle s'applique à une visualisation de données :
  dans un cas catégoriel, i correspond au nombre de catégories à représenter
  Il faut adapter à la mano si on est sur quelque chose de continu ou autre (cf. le regplot)"""
  im = Image.open(chemin).convert("RGB")
  im.thumbnail((100, 100))
  pokecomptes = im.quantize(colors=max(n, i * 2)).convert("RGB").getcolors()
  pokecomptes.sort(reverse=True)
  pokandidates = [np.array(c) for _, c in pokecomptes if min(c) <= fond] # Plus condensé
  pokecolours = []
  pokecart = ecart # On réduit l'écart progressivement jusqu'à obtenir exactement i couleurs
  while len(pokecolours) < i and pokecart >= 0:
    for c in pokandidates:
      if any(np.array_equal(c, g) for g in pokecolours):
        continue
      if all(np.linalg.norm(c - g) > pokecart for g in pokecolours):
        pokecolours.append(c)
        if len(pokecolours) == i:
          break
    pokecart -= 10  # Réduction par paliers de 10

  # Si l'image a vraiment moins de i pixels de couleurs différentes au total, on complète en bouclant
  while len(pokecolours) < i:
    pokecolours.append(pokecolours[len(pokecolours) % len(pokecolours)])

  # Conversion au format hexadécimal (#RRGGBB) attendu par Matplotlib (ça c'est pas de moi du tout)
  return [f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}" for c in pokecolours]


def demander(url, stream=False):
    """Envoie la requête après une pause ; renvoie la réponse, ou None."""
    time.sleep(RONFLEX)
    pokeball_throwing = requests.get(url, headers={"User-Agent": POKEMON_TRAINER}, timeout=10, stream=stream)
    if pokeball_throwing.status_code != 200:
        print(f"Erreur {pokeball_throwing.status_code} pour l'URL {url} : on dirait que la Pokéball a raté sa cible...")
        return None
    else:
        return pokeball_throwing


def recuperer_page(url, chemin):
    """Renvoie le HTML de url (texte), en le gardant dans le fichier chemin."""
    if chemin.exists():
        with open(chemin, "r", encoding="utf-8") as f:
            return f.read()
    else:
        r = demander(url)
        if r is None:
            return None
        else:
            with open(chemin, "w", encoding="utf-8") as f:
                f.write(r.text)
            return r.text


def liste_pokemon():
    """Renvoie les adresses des fiches, sans doublon, dans l'ordre du Pokédex."""
    pokeliste = []
    html = recuperer_page(URL_POKEDEX_ALL, POKEMON_CENTER / "pokedex_all.html")
    aprijuice = BeautifulSoup(html, 'html.parser')
    poketable = aprijuice.find('table', id="pokedex")
    # Note : je fais confiance à la structure du site,
    # ainsi qu'à l'utilisateur de ces fonctions pour qu'il entre les URL concernées
    # donc je ne mets pas davantage de vérifications dans le cadre de ces exercices
    # (mais autrement il faudrait probablement le faire)
    poketbody = poketable.find('tbody')
    for poketr in poketbody.find_all('tr'):
        pokecellname = poketr.find('td', class_="cell-name")
        poka = pokecellname.find('a', class_="ent-name")
        if poka['href'].startswith('/'):
            pokurl = urljoin(URL_POKEDEX, poka['href'])
            if pokurl not in pokeliste:
                pokeliste.append(pokurl)
    return pokeliste


def choisir(adresses, n):
    """Renvoie n adresses régulièrement espacées."""
    pokeliste = []
    pokespacement = np.round(np.linspace(0, len(adresses) - 1, n)).astype(int) # Donne des float sinon :O
    for i in pokespacement:
        pokeliste.append(adresses[i])
    return pokeliste


def page(url):
    """Renvoie la fiche sous forme de soupe, ou None."""
    pokechemin = f"{url.split('/')[-1]}.html"
    html = recuperer_page(url, POKEMON_CENTER / pokechemin)
    if html is None:
        return None
    else:
        aprijuice = BeautifulSoup(html, 'html.parser')
        return aprijuice


def telecharger_image(soup, chemin):
    """Télécharge l'illustration principale dans chemin (PNG) ; renvoie le chemin, ou None."""
    po = soup.find('main')
    ke = po.find('img')
    mon = ke['src']
    if not chemin.exists():
        r = demander(mon, stream=True)
        if r is None:
            return None
        im = Image.open(r.raw)
        im.save(chemin, format='PNG')
    return str(chemin)


def extraire_texte(soup):
    """Renvoie les paragraphes d'introduction, réunis en une seule chaîne."""
    poketext = []
    pokemain = soup.find('main')
    pokeps = pokemain.find_all('p', recursive=False) # Très pratique ce `recursive=False`
    for pokep in pokeps:
        poketext.append(pokep.get_text())
    return " ".join(poketext)


def extraire_generation(texte):
    """Renvoie le numéro de génération (int), ou None."""
    pokematch = re.search(r"introduced in Generation\s+(\d+)", texte)
    # Encore une fois, je truste le Pokédex pour être régulier,
    # mais on pourrait mettre plus de vérifications
    if pokematch:
        return int(pokematch.group(1))
    return None


def extraire_nombre(texte):
    """« 6.9 kg (15.2 lbs) » devient 6.9 ; « 5 m » devient 5.0 ; nan si aucun nombre."""
    pokematch = re.search(r"\d+(?:\.\d+)?", texte)
    # Je récupère juste le premier sachant qu'il s'agit simplement d'une entrée de la table, formatée
    if pokematch:
        return float(pokematch.group(0))
    return np.nan


def extraire_entier(texte):
    """Premier nombre entier de `texte` (int), ou None."""
    pokematch = re.search(r"\d+", texte)
    if pokematch:
        return int(pokematch.group(0))
    return None


def section_table(soup, titre):
    """Renvoie la table qui suit le <h2> `titre` dans <main>, ou None."""
    pokemain = soup.find('main')
    pokeh2 = pokemain.find('h2', string=lambda s: s is not None and s.strip() == titre)
    if pokeh2 is None:
        return None
    return pokeh2.find_next('table')


def _lignes_th_td(table):
    """Itère sur les lignes (th, td) d'une table de section."""
    for poketr in table.find_all('tr'):
        poketh, poketd = poketr.find('th'), poketr.find('td')
        if poketh is not None and poketd is not None:
            yield poketh.get_text(strip=True), poketd


def extraire_base_stats(soup):
    """Base Stats (h2 « Base stats ») : hp, attaque, defense, sp_atk, sp_def, vitesse, total."""
    poketable = section_table(soup, "Base stats")
    pokestats = {}
    for poketr in poketable.find_all('tr'):
        poketh = poketr.find('th')
        poketds = poketr.find_all('td')
        if poketh is not None and poketds:
            # td = [base, barre graphique (vide), min, max] ; la ligne Total n'a que la base
            pokestats[poketh.get_text(strip=True)] = extraire_entier(poketds[0].get_text())
    return {
        'hp': pokestats.get('HP'),
        'attaque': pokestats.get('Attack'),
        'defense': pokestats.get('Defense'),
        'sp_atk': pokestats.get('Sp. Atk'),
        'sp_def': pokestats.get('Sp. Def'),
        'vitesse': pokestats.get('Speed'),
        'total': pokestats.get('Total'),
    }


def extraire_training(soup):
    """Données Training (h2 « Training ») : ev_yield, catch_rate, base_friendship, base_exp, growth_rate."""
    poketable = section_table(soup, "Training")
    pokebrut = {cle: td.get_text(strip=True) for cle, td in _lignes_th_td(poketable)}
    return {
        'ev_yield': pokebrut.get('EV yield'),
        'catch_rate': extraire_entier(pokebrut.get('Catch rate', '')),
        'base_friendship': extraire_entier(pokebrut.get('BaseFriendship', '')),
        'base_exp': extraire_entier(pokebrut.get('Base Exp.', '')),
        'growth_rate': pokebrut.get('Growth Rate'),
    }


def extraire_breeding(soup):
    """Données Breeding (h2 « Breeding ») : egg_groups, gender, egg_cycles."""
    poketable = section_table(soup, "Breeding")
    pokebrut = {}
    for cle, td in _lignes_th_td(poketable):
        pokeliens = [a.get_text(strip=True) for a in td.find_all('a')]
        pokebrut[cle] = "/".join(pokeliens) if pokeliens else td.get_text(strip=True)
    return {
        'egg_groups': pokebrut.get('Egg Groups'),
        'gender': pokebrut.get('Gender'),
        'egg_cycles': extraire_entier(pokebrut.get('Egg cycles', '')),
    }


def extraire_fiche(url):
    """Renvoie un dictionnaire pour un Pokémon, ou None si la page manque."""
    aprijuice = page(url)
    if aprijuice is None:
        return None
    pokename = aprijuice.find("h1").get_text()
    pokename_min = pokename.lower()
    poketext = extraire_texte(aprijuice)
    poketable = aprijuice.find('table', class_="vitals-table")
    if poketable:
        poketd = poketable.find_all('td')
        pokedico = {
            'numero' : extraire_entier(poketd[0].get_text()),
            'nom' : pokename,
            'type' : "/".join([a.get_text(strip=True) for a in poketd[1].find_all("a")]),
            'generation' : extraire_generation(poketext),
            'taille_m' : extraire_nombre(poketd[3].get_text()),
            'poids_kg' : extraire_nombre(poketd[4].get_text()),
            'image' : telecharger_image(aprijuice, POKEMON_GALLERY / f"{pokename_min}.png"),
            'texte' : poketext
        }
        # Bien pratiques toutes ces fonctions préalablement définies
        pokedico.update(extraire_base_stats(aprijuice))
        pokedico.update(extraire_training(aprijuice))
        pokedico.update(extraire_breeding(aprijuice))
        return pokedico
    return None


def construire_df(adresses):
    """Une ligne par Pokémon."""
    pokefiches = []
    for adresse in adresses:
        pokefiche = extraire_fiche(adresse)
        if pokefiche is not None:
            pokefiches.append(pokefiche)
    return pd.DataFrame(pokefiches)


def couleurs_principales(chemin, k=3, n=32, ecart=60, fond=240):
    """Renvoie au plus k couleurs RGB, éloignées les unes des autres, sans le fond blanc."""
    im = Image.open(chemin).convert("RGB")
    im.thumbnail((100, 100))
    comptes = im.quantize(colors=n).convert("RGB").getcolors()
    comptes.sort(reverse=True)
    couleurs = []
    for nombre, c in comptes:
        c = np.array(c)
        if c.min() > fond:
            continue
        if all(np.linalg.norm(c - g) > ecart for g in couleurs):
            couleurs.append(c)
        if len(couleurs) == k:
            break
    return [c.tolist() for c in couleurs]


def types_separes(df):
    """Une ligne par couple (Pokémon, type)."""
    evolved_df = df.assign(type=df["type"].str.split("/")).explode("type")
    return evolved_df


def graphe_types(df):
    df_evolved = types_separes(df)
    pokecount = df_evolved["type"].value_counts().sort_values(ascending=True)
    # Note : on pourrait modifier globalement la palette des visualisations à l'échelle du notebook
    # mais j'avais envie que chaque visualisation ait une palette différente
    pokepalette_ref = pokepalette(df["image"].iloc[0], i=len(pokecount)) # Palette tirée du premier Pokémon de l'échantillon
    pokefig, pokax = plt.subplots(figsize=(7, 5))
    pokax.barh(pokecount.index, pokecount.values, color=pokepalette_ref)
    pokax.set_xlabel("Nombre de Pokémon")
    pokax.set_title("Les types les plus courants")
    pokefig.tight_layout()
    return pokefig


def graphe_generations(df):
    pokefig, pokax = plt.subplots(figsize=(7, 3))
    pokecount = df["generation"].value_counts()
    pokepalette_ref = pokepalette(df["image"].iloc[0], i=len(pokecount))
    pokax.bar(pokecount.index, pokecount.values, color=pokepalette_ref)
    pokax.set_xticks(pokecount.index)
    pokax.set_xlabel("Génération")
    pokax.set_ylabel("Nombre")
    pokax.set_title("Pokémon de l'échantillon par génération")
    pokefig.tight_layout()
    return pokefig


def graphe_regression(df):
    pokefig, (pokax1,pokax2) = plt.subplots(1, 2, figsize=(9, 4))
    pokepalette_ref = pokepalette(df["image"].iloc[0], i=5)
    pokecolours = np.random.choice(pokepalette_ref, size=len(df)).tolist()
    sns.regplot(data=df, x="taille_m", y="poids_kg", scatter=True, ax=pokax1, scatter_kws={"color": pokecolours}, line_kws={"color": pokepalette_ref[0]})
    pokax1.set_xlabel("Taille (m)")
    pokax1.set_ylabel("Poids (kg)")
    pokax1.set_title("Valeurs brutes")
    sns.regplot(data=df, x=np.log10(df["taille_m"]), y=np.log10(df["poids_kg"]), scatter=True, ax=pokax2, scatter_kws={"color": pokecolours}, line_kws={"color": pokepalette_ref[0]})
    pokax2.set_xlabel("log10 de la taille")
    pokax2.set_ylabel("log10 du poids")
    pokax2.set_title("En logarithme")
    pokefig.tight_layout()
    return pokefig


def graphe_palettes(df, type_choisi, n=6):
    evolved_df = df.assign(type=df["type"].str.split("/")).explode("type")
    megaevolved_df = evolved_df[evolved_df["type"] == type_choisi].head(n).copy()
    pokefig, pokaxes = plt.subplots(2, n, figsize=(12, 3))
    for ax in pokaxes.flat:
            ax.axis("off") # S'il y a moins de n Pokémon du type, pour ne pas avoir de vieilles grilles
    for i, (pokindex, pokemon) in enumerate(megaevolved_df.iterrows()):
        pokaxes[0, i].imshow(Image.open(pokemon["image"]))
        pokaxes[0, i].set_title(pokemon["nom"])
        pokaxes[0, i].axis("off")
        pokaxes[1, i].imshow(np.array([couleurs_principales(pokemon["image"])], dtype=np.uint8))
        pokaxes[1, i].axis("off")
    pokefig.suptitle(f"Type {type_choisi}")
    pokefig.tight_layout()
    return pokefig
