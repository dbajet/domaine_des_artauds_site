"""Construit le site du Domaine des Artauds (maquette, issue #71).

Tout le contenu est dans `contenu/` (textes) et `photos/` (images) :
  contenu/site.txt            coordonnées, horaires, réseaux
  contenu/pages/*.txt         pages Domaine, Contact, texte d'accueil
  contenu/vins/*.txt          une fiche par vin
  contenu/actualites/*.txt    une actualité par fichier (la plus récente en premier)

Chaque fichier commence par un en-tête « clé: valeur » entre deux lignes `---`,
puis le texte : paragraphes séparés par une ligne vide, `## Titre` pour un
intertitre, `- ` pour une liste, `**gras**`.

Lancer :  python build.py      → le site est écrit dans `public/`
Ouvrir :  public/index.html dans un navigateur.
Aucune dépendance : Python 3 seul suffit.
"""
import html
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
CONTENU, PHOTOS, OUT = ROOT / "contenu", ROOT / "photos", ROOT / "public"
MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
MENU = [("index.html", "Accueil"), ("domaine.html", "Le Domaine"), ("vins.html", "Nos vins"),
        ("actualites.html", "Actualités"), ("contact.html", "Visites & contact")]


def lire(path: Path) -> tuple[dict, str]:
    """En-tête (dict) et corps d'un fichier de contenu."""
    texte = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta: dict[str, str] = {}
    m = re.match(r"---\n(.*?)\n---\n?(.*)", texte, re.S)
    if m:
        for ligne in m.group(1).splitlines():
            if ":" in ligne:
                k, v = ligne.split(":", 1)
                meta[k.strip()] = v.strip()
        texte = m.group(2)
    return meta, texte.strip()


def inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)


def corps(texte: str) -> str:
    """Texte simple → HTML (paragraphes, intertitres, listes)."""
    out = []
    for bloc in re.split(r"\n\s*\n", texte):
        lignes = [l for l in bloc.splitlines() if l.strip()]
        if not lignes:
            continue
        if lignes[0].startswith("## "):
            out.append(f"<h2>{inline(lignes[0][3:])}</h2>")
            lignes = lignes[1:]
        if lignes and all(l.startswith("- ") for l in lignes):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lignes) + "</ul>")
        elif lignes:
            out.append(f"<p>{inline(' '.join(lignes))}</p>")
    return "\n".join(out)


def photo(nom: str, legende: str, cls: str = "") -> str:
    """L'image `photos/<nom>` — un cadre de remplacement tant qu'elle n'existe pas."""
    if nom and (PHOTOS / nom).exists():
        return f'<img class="{cls}" src="photos/{html.escape(nom)}" alt="{html.escape(legende)}" loading="lazy">'
    return (f'<div class="ph {cls}" role="img" aria-label="{html.escape(legende)}">'
            f'<span>📷 {html.escape(nom or "photo")}</span></div>')


def jour(d: str) -> str:
    y, m, j = (int(x) for x in d.split("-"))
    return f"{j}{'er' if j == 1 else ''} {MOIS[m]} {y}"


def page(fichier: str, titre: str, contenu: str, site: dict, hero: str = "") -> None:
    nav = "".join(f'<a href="{f}" class="{"on" if f == fichier else ""}">{l}</a>' for f, l in MENU)
    (OUT / fichier).write_text(f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titre)} · Domaine des Artauds</title>
<meta name="description" content="Domaine des Artauds — vins biologiques Côtes de Provence Sainte-Victoire, au Tholonet.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head><body>
<header class="top"><div class="wrap">
  <a class="logo" href="index.html">Domaine des Artauds<small>Sainte-Victoire · Agriculture biologique</small></a>
  <input type="checkbox" id="m" hidden><label for="m" class="burger" aria-label="Menu">☰</label>
  <nav>{nav}</nav>
</div></header>
{hero}
<main class="wrap">{contenu}</main>
<footer><div class="wrap cols">
  <div><strong>Domaine des Artauds</strong><br>{html.escape(site["vignerons"])}<br>
       {html.escape(site["adresse"])}</div>
  <div>Visites sur rendez-vous<br>SMS {html.escape(site["telephone"])}<br>
       <a href="mailto:{site["email"]}">{html.escape(site["email"])}</a></div>
  <div><a href="{site["facebook"]}">Facebook</a> · <a href="{site["instagram"]}">Instagram</a><br>
       <span class="labels">Vigneron indépendant · AB Bio</span><br>
       <small>© {date.today().year} {html.escape(site["societe"])} · L'abus d'alcool est dangereux pour la santé.</small></div>
</div></footer>
</body></html>""", encoding="utf-8")


def carte_vin(v: dict) -> str:
    return f"""<article class="vin {v['couleur']}">
  {photo(v.get('photo', ''), v['nom'], 'bouteille')}
  <div><p class="kicker">{html.escape(v['appellation'])}</p>
  <h3>{html.escape(v['nom'])}</h3>
  <p class="meta">{html.escape(v['cepages'])} · {html.escape(v['degre'])}</p>
  <p class="prix">{html.escape(v['prix_bouteille'])} la bouteille · {html.escape(v['prix_carton'])} le carton de 6</p>
  {f'<p class="distinction">★ {html.escape(v["distinction"])}</p>' if v.get('distinction') else ''}
  </div></article>"""


def carte_actu(a: dict, court: bool = True) -> str:
    return f"""<article class="actu">
  <a href="{a['slug']}.html">{photo(a.get('photo', ''), a['titre'], 'vignette')}</a>
  <p class="date">{jour(a['date'])}</p>
  <h3><a href="{a['slug']}.html">{html.escape(a['titre'])}</a></h3>
  <p>{html.escape(a['resume'])}</p></article>"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(ROOT / "style.css", OUT / "style.css")
    if PHOTOS.exists():
        shutil.copytree(PHOTOS, OUT / "photos")
    site, _ = lire(CONTENU / "site.txt")

    vins = []
    for f in sorted((CONTENU / "vins").glob("*.txt")):
        meta, texte = lire(f)
        vins.append({**meta, "texte": texte, "slug": f.stem})
    actus = []
    for f in (CONTENU / "actualites").glob("*.txt"):
        meta, texte = lire(f)
        actus.append({**meta, "texte": texte, "slug": "actu-" + f.stem})
    actus.sort(key=lambda a: a["date"], reverse=True)

    # Accueil
    acc, acc_texte = lire(CONTENU / "pages" / "accueil.txt")
    hero = f"""<section class="hero">{photo(acc.get('photo', ''), 'Le domaine au pied de la Sainte-Victoire', 'hero-img')}
  <div class="hero-txt wrap"><p class="kicker">{html.escape(acc['surtitre'])}</p>
  <h1>{html.escape(acc['titre'])}</h1><p>{html.escape(acc['accroche'])}</p>
  <p><a class="btn" href="vins.html">Découvrir nos vins</a> <a class="btn ghost" href="contact.html">Venir au domaine</a></p></div></section>"""
    page("index.html", "Accueil", f"""
<section class="intro">{corps(acc_texte)}</section>
<section><div class="head"><h2>Nos vins</h2><a href="vins.html">Toutes les fiches →</a></div>
<div class="grille3">{''.join(carte_vin(v) for v in vins)}</div></section>
<section><div class="head"><h2>Actualités</h2><a href="actualites.html">Toutes les actualités →</a></div>
<div class="grille3">{''.join(carte_actu(a) for a in actus[:3])}</div></section>""", site, hero)

    # Domaine
    dom, dom_texte = lire(CONTENU / "pages" / "domaine.txt")
    page("domaine.html", dom["titre"], f"""<h1>{html.escape(dom['titre'])}</h1>
<div class="deux">{photo(dom.get('photo', ''), dom['titre'], 'large')}<div class="texte">{corps(dom_texte)}</div></div>
<div class="grille3">{''.join(photo(p.strip(), 'Le domaine', 'carre') for p in dom.get('galerie', '').split(',') if p.strip())}</div>""", site)

    # Vins (fiches complètes)
    fiches = "".join(f"""<article class="fiche {v['couleur']}" id="{v['slug']}">
  {photo(v.get('photo', ''), v['nom'], 'bouteille')}
  <div><p class="kicker">{html.escape(v['appellation'])}</p><h2>{html.escape(v['nom'])}</h2>
  <p class="meta">{html.escape(v['cepages'])} · {html.escape(v['degre'])} · 75 cl · AB</p>
  {f'<p class="distinction">★ {html.escape(v["distinction"])}</p>' if v.get('distinction') else ''}
  {corps(v['texte'])}
  <p class="prix">{html.escape(v['prix_bouteille'])} la bouteille · {html.escape(v['prix_carton'])} le carton de 6</p></div></article>"""
                     for v in vins)
    page("vins.html", "Nos vins", f"""<h1>Nos vins</h1>
<p class="lead">{html.escape(site['livraison'])}</p>{fiches}""", site)

    # Actualités (liste + une page par actualité)
    page("actualites.html", "Actualités", f"""<h1>Actualités</h1>
<div class="grille3">{''.join(carte_actu(a) for a in actus)}</div>""", site)
    for a in actus:
        page(a["slug"] + ".html", a["titre"], f"""<p class="date">{jour(a['date'])}</p>
<h1>{html.escape(a['titre'])}</h1>{photo(a.get('photo', ''), a['titre'], 'large')}
<div class="texte">{corps(a['texte'])}</div><p><a href="actualites.html">← Toutes les actualités</a></p>""", site)

    # Contact
    con, con_texte = lire(CONTENU / "pages" / "contact.txt")
    tel = re.sub(r"\D", "", site["telephone"])
    page("contact.html", con["titre"], f"""<h1>{html.escape(con['titre'])}</h1>
<div class="deux"><div class="texte">{corps(con_texte)}
  <p><a class="btn" href="sms:+33{tel[1:]}">Prendre rendez-vous par SMS</a>
     <a class="btn ghost" href="mailto:{site['email']}">Nous écrire</a></p></div>
  <div class="carte-contact"><h3>Domaine des Artauds</h3><p>{html.escape(site['vignerons'])}<br>{html.escape(site['adresse'])}</p>
  <p><strong>Horaires</strong><br>{html.escape(site['horaires'])}</p>
  <p><strong>Téléphone (SMS)</strong><br>{html.escape(site['telephone'])}</p>
  <p><strong>E-mail</strong><br><a href="mailto:{site['email']}">{html.escape(site['email'])}</a></p>
  <p><a href="https://www.openstreetmap.org/search?query={html.escape(site['adresse'])}">Voir sur la carte →</a></p></div></div>""", site)
    print(f"Site construit dans {OUT} — {len(vins)} vins, {len(actus)} actualités.")


if __name__ == "__main__":
    main()
