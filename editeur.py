"""Éditeur local du site (issue #71).

Lancer :  python editeur.py      (ou double-clic sur « Editer le site.bat »)
  - le site :     http://localhost:8000/
  - l'éditeur :   http://localhost:8000/admin

L'éditeur modifie les fichiers de `contenu/` et `photos/`, puis reconstruit le
site (build.py) à chaque enregistrement. Accessible depuis ce PC seulement.
Aucune dépendance : Python 3 seul suffit.
"""
import email.parser
import email.policy
import html
import re
import urllib.parse
import webbrowser
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import build

ROOT = Path(__file__).parent
CONTENU, PHOTOS = ROOT / "contenu", ROOT / "photos"
PORT = 8000
SECTIONS = [("Informations générales", "site.txt"), ("Pages", "pages"),
            ("Vins", "vins"), ("Actualités", "actualites")]
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}

STYLE = """<style>
body{font:15px/1.5 Inter,system-ui,sans-serif;background:#f7f3ec;color:#2b2620;margin:0}
.w{max-width:960px;margin:0 auto;padding:16px}
h1{font:600 1.8rem Georgia,serif;margin:.4em 0} h2{font:600 1.3rem Georgia,serif;margin:1.4em 0 .4em}
a{color:#a4532f} .bar{background:#2b2620;color:#fff}.bar a{color:#f1e3c8;margin-right:18px}
ul{padding-left:1.2em} li{margin:.25em 0}
textarea{width:100%;height:60vh;font:14px/1.5 Consolas,monospace;padding:10px;border:1px solid #ccc}
input,button{font:inherit;padding:.4em .6em} button{background:#a4532f;color:#fff;border:0;cursor:pointer;padding:.5em 1.1em}
.box{background:#fffdf9;border:1px solid #e3dacb;padding:12px 16px;margin:10px 0}
.ok{background:#e6efd6;border:1px solid #b5c48a;padding:8px 12px}
.err{background:#f6dcd6;border:1px solid #d9988a;padding:8px 12px}
.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.photos img{width:100%;height:110px;object-fit:cover;background:#fff} .photos small{word-break:break-all}
.aide{color:#6e655a;font-size:.9rem}
</style>"""

AIDE = """<div class="aide box"><strong>Comment écrire :</strong> l'en-tête entre les deux lignes <code>---</code>
contient les réglages (titre, date, photo, prix…) sous la forme <code>clé: valeur</code>.
Ensuite : une ligne vide entre deux paragraphes · <code>## Intertitre</code> · <code>- élément</code> pour une liste ·
<code>**gras**</code> · <code>[texte](page.html)</code> pour un lien.
Pour une photo, indiquer son nom (<code>photo: vendanges.jpg</code>) après l'avoir ajoutée dans « Photos ».</div>"""


def safe_txt(rel: str) -> Path | None:
    """Le fichier de contenu `rel` — None s'il sort de contenu/ ou n'est pas un .txt."""
    p = (CONTENU / rel).resolve()
    return p if p.suffix == ".txt" and CONTENU.resolve() in p.parents and p.exists() else None


def page(titre: str, corps: str, msg: str = "") -> bytes:
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{titre} · Éditeur</title>{STYLE}</head>
<body><div class="bar"><div class="w"><a href="/admin">✎ Éditeur</a><a href="/" target="_blank">Voir le site ↗</a></div></div>
<div class="w">{msg}{corps}</div></body></html>""".encode("utf-8")


def rebuild() -> str:
    try:
        build.main()
        return '<p class="ok">✓ Enregistré — le site est à jour.</p>'
    except Exception as e:  # une erreur de saisie ne doit pas arrêter l'éditeur
        return f'<p class="err">Enregistré, mais le site n\'a pas pu être reconstruit : {html.escape(str(e))}</p>'


def accueil(msg: str = "") -> bytes:
    out = ["<h1>Modifier le site</h1>"]
    for titre, cible in SECTIONS:
        out.append(f"<h2>{titre}</h2><ul>")
        files = [CONTENU / cible] if cible.endswith(".txt") else sorted(
            (CONTENU / cible).glob("*.txt"), reverse=(cible == "actualites"))
        for f in files:
            meta, _ = build.lire(f)
            nom = meta.get("titre") or meta.get("nom") or ("Coordonnées, horaires, réseaux" if f.name == "site.txt" else f.stem)
            rel = f.relative_to(CONTENU).as_posix()
            extra = ""
            if cible == "actualites":
                extra = (f' <form method="post" action="/admin/supprimer" style="display:inline" '
                         f'onsubmit="return confirm(\'Supprimer cette actualité ?\')">'
                         f'<input type="hidden" name="f" value="{rel}"><button style="background:#888;padding:.1em .6em">supprimer</button></form>')
            date_txt = f"{meta['date']} — " if meta.get("date") else ""
            out.append(f'<li>{date_txt}<a href="/admin/modifier?f={urllib.parse.quote(rel)}">{html.escape(nom)}</a>{extra}</li>')
        out.append("</ul>")
        if cible == "actualites":
            out.append(f"""<form class="box" method="post" action="/admin/nouvelle">
<strong>Nouvelle actualité :</strong> date <input type="date" name="date" value="{date.today()}" required>
titre <input name="titre" size="40" required> <button>Créer</button></form>""")
    out.append('<h2>Photos</h2><form class="box" method="post" action="/admin/photo" enctype="multipart/form-data">'
               'Ajouter ou remplacer une photo : <input type="file" name="photo" accept="image/*" required> '
               '<button>Envoyer</button><br><span class="aide">Une photo du même nom remplace l\'ancienne partout sur le site.</span></form>'
               '<div class="photos">')
    for p in sorted(PHOTOS.glob("*")):
        if p.suffix.lower() in PHOTO_EXT:
            out.append(f'<div><img src="/photos/{urllib.parse.quote(p.name)}" alt=""><small>{html.escape(p.name)}</small></div>')
    out.append("</div>")
    return page("Éditeur", "".join(out), msg)


def editer(rel: str, msg: str = "") -> bytes:
    p = safe_txt(rel)
    if not p:
        return accueil('<p class="err">Fichier introuvable.</p>')
    texte = p.read_text(encoding="utf-8")
    return page(rel, f"""<h1>{html.escape(rel)}</h1>
<form method="post" action="/admin/enregistrer"><input type="hidden" name="f" value="{html.escape(rel)}">
<textarea name="texte" spellcheck="true" lang="fr">{html.escape(texte)}</textarea>
<p><button>Enregistrer</button> &nbsp; <a href="/admin">Annuler</a></p></form>{AIDE}""", msg)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(build.OUT), **kw)

    def log_message(self, *a):   # console silencieuse
        pass

    def send_page(self, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, url: str) -> None:
        self.send_response(303)
        self.send_header("Location", url)
        self.end_headers()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path in ("/admin", "/admin/"):
            return self.send_page(accueil())
        if u.path == "/admin/modifier":
            return self.send_page(editer(q.get("f", [""])[0]))
        return super().do_GET()

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        if u.path == "/admin/photo":
            return self.photo(raw)
        form = {k: v[0] for k, v in urllib.parse.parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}
        if u.path == "/admin/enregistrer":
            p = safe_txt(form.get("f", ""))
            if not p:
                return self.send_page(accueil('<p class="err">Fichier introuvable.</p>'))
            p.write_text(form.get("texte", "").replace("\r\n", "\n"), encoding="utf-8")
            return self.send_page(editer(form["f"], rebuild()))
        if u.path == "/admin/nouvelle":
            d, titre = form.get("date", ""), form.get("titre", "").strip()
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) or not titre:
                return self.send_page(accueil('<p class="err">Date ou titre manquant.</p>'))
            slug = re.sub(r"[^a-z0-9]+", "-", titre.lower().translate(str.maketrans(
                "àâäéèêëîïôöùûüç", "aaaeeeeiioouuuc"))).strip("-")[:40] or "actualite"
            f = CONTENU / "actualites" / f"{d}-{slug}.txt"
            if f.exists():
                return self.send_page(accueil('<p class="err">Une actualité de même date et titre existe déjà.</p>'))
            f.write_text(f"---\ntitre: {titre}\ndate: {d}\nresume: Une phrase de résumé pour la liste des actualités.\n"
                         f"photo: \n---\nÉcrivez ici le texte de l'actualité.\n", encoding="utf-8")
            return self.send_page(editer(f"actualites/{f.name}", rebuild()))
        if u.path == "/admin/supprimer":
            p = safe_txt(form.get("f", ""))
            if p and p.parent == (CONTENU / "actualites").resolve():
                p.unlink()
                return self.send_page(accueil(rebuild()))
            return self.send_page(accueil('<p class="err">Suppression impossible.</p>'))
        self.send_error(404)

    def photo(self, raw: bytes) -> None:
        msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
            b"Content-Type: " + self.headers["Content-Type"].encode() + b"\r\n\r\n" + raw)
        for part in msg.iter_parts():
            nom = Path(part.get_filename() or "").name
            ext = Path(nom).suffix.lower()
            if part.get_param("name", header="content-disposition") == "photo" and ext in PHOTO_EXT:
                nom = re.sub(r"[^A-Za-z0-9._-]+", "-", nom)
                PHOTOS.mkdir(exist_ok=True)
                (PHOTOS / nom).write_bytes(part.get_payload(decode=True))
                return self.send_page(accueil(rebuild().replace("Enregistré", f"Photo « {html.escape(nom)} » ajoutée")))
        self.send_page(accueil('<p class="err">Choisissez une image (.jpg, .png ou .webp).</p>'))


if __name__ == "__main__":
    build.main()
    print(f"Site :     http://localhost:{PORT}/\nÉditeur :  http://localhost:{PORT}/admin\n"
          "Laisser cette fenêtre ouverte ; la fermer arrête l'éditeur.")
    webbrowser.open(f"http://localhost:{PORT}/admin")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
