# Site du Domaine des Artauds

Maquette d'un site simple, sans WordPress, sans agence, facile à tenir à jour.

## Voir la maquette

```
python build.py
```

puis ouvrir `public/index.html` dans un navigateur (double-clic).

## Modifier le site avec l'éditeur (le plus simple)

Double-cliquer sur **`Editer le site.bat`**. Une fenêtre noire s'ouvre (la
laisser ouverte) et le navigateur affiche l'éditeur :

- éditeur : http://localhost:8000/admin
- site :    http://localhost:8000/

On y modifie les textes, ajoute ou supprime une actualité, envoie une photo.
Chaque enregistrement met le site à jour. Fermer la fenêtre noire arrête l'éditeur.

## Modifier le site à la main

Tout se fait dans deux dossiers, avec un simple éditeur de texte (Bloc-notes) :

| Pour…                       | Modifier…                                   |
|-----------------------------|---------------------------------------------|
| adresse, horaires, téléphone | `contenu/site.txt`                          |
| texte d'accueil              | `contenu/pages/accueil.txt`                 |
| page Le Domaine              | `contenu/pages/domaine.txt`                 |
| page Visites & contact       | `contenu/pages/contact.txt`                 |
| un vin (prix, millésime…)    | `contenu/vins/1-rose.txt`, `2-rouge.txt`…   |
| ajouter une actualité        | copier un fichier de `contenu/actualites/`, le renommer (`AAAA-MM-JJ-sujet.txt`) et changer son texte |
| changer une photo            | déposer l'image dans `photos/` sous le nom indiqué par `photo:` |

Chaque fichier commence par un en-tête entre deux lignes `---` (titre, date,
photo, prix…), suivi du texte :

- une ligne vide sépare deux paragraphes ;
- `## Intertitre` crée un intertitre ;
- `- élément` crée une liste ;
- `**mot**` met en gras ; `[texte](page.html)` crée un lien.

Tant qu'une photo n'est pas dans `photos/`, un cadre rayé indique son nom.
Photos attendues : `accueil.jpg`, `domaine-bastide.jpg`, `domaine-vignes.jpg`,
`domaine-cheval.jpg`, `domaine-cave.jpg`, `rose-2025.jpg`, `rouge-2023.jpg`,
`blanc-2025.jpg`, `vendanges-2026.jpg`.

Puis relancer `python build.py`.

## Mise en ligne

Adresse de test (en cours) : **https://maquette.domaine-des-artauds.edgy.world**
Adresse prévue à la reprise : `https://maquette.domaine-des-artauds.com`

Le nom servi est celui du fichier `CNAME` à la racine : un seul à la fois.
Pour basculer, remplacer son contenu, pousser, et créer le `CNAME` DNS
correspondant (voir « Réglages » ci-dessous).

Le site est publié par **GitHub Pages** : à chaque `git push` sur `main`, GitHub
reconstruit `public/` et le met en ligne (voir `.github/workflows/pages.yml`).
Pas de serveur à administrer, pas de mise à jour de sécurité à suivre, HTTPS
automatique. `public/` n'est pas versionné : il est reconstruit à la publication.

Mettre le site à jour :

```
git add -A && git commit -m "actualité vendanges" && git push
```

Une à deux minutes plus tard, le site est en ligne (onglet *Actions* du dépôt
GitHub pour suivre la publication).

### Réglages à faire une seule fois

1. Dépôt GitHub → **Settings → Pages → Source = GitHub Actions**.
2. DNS : un enregistrement **CNAME → `dbajet.github.io.`** pour le nom servi.
   Fait pour `maquette.domaine-des-artauds.edgy.world`. Le jour de la reprise,
   chez OVH (zone `domaine-des-artauds.com`) : **supprimer** l'enregistrement
   `A` de `maquette` vers 164.132.43.225, puis créer `maquette` en CNAME vers
   `dbajet.github.io.`
3. Settings → Pages → *Custom domain* = le nom du fichier `CNAME`, puis cocher
   **Enforce HTTPS** quand le certificat est émis (quelques minutes).
4. Settings → Pages → *Verified domains* : ajouter le domaine (enregistrement
   `TXT` à poser chez le registrar) pour empêcher qu'un autre compte GitHub
   puisse revendiquer un sous-domaine.

Le domaine définitif (`www.domaine-des-artauds.com`) se branchera de la même
façon le jour du basculement : CNAME `www` → `dbajet.github.io.`, et pour le
domaine nu quatre enregistrements `A` vers 185.199.108.153, 185.199.109.153,
185.199.110.153 et 185.199.111.153.

Étape suivante possible : un petit éditeur en ligne (type Decap CMS) pour
modifier textes, photos et actualités depuis le navigateur, sans toucher aux
fichiers.
