# Célie — miroir local

Copie locale autonome de <https://celie.webflow.io/>, fidèle au pixel et à l'animation près.
Aucune requête réseau : HTML, CSS, JS, images et polices sont servis depuis ce dossier.

## Lancer

```bash
python3 serve.py          # http://localhost:4325
python3 serve.py 8080     # autre port
```

**Servez-le, n'ouvrez pas les fichiers en `file://`** : les chemins sont absolus (`/assets/…`)
et le JS de Webflow a besoin d'un vrai `location.pathname`.

`serve.py` sert `/prestations` directement depuis `prestations/index.html`, **sans rediriger**
vers `/prestations/`. Ce détail compte : `webflow.js` compare `location.pathname` au `href` de
chaque lien de menu pour poser la classe `w--current`. Avec une barre finale, la comparaison
échoue et le lien de la page courante perd sa mise en évidence (blanc). Si vous déployez
ailleurs, gardez ce comportement — Netlify, Vercel et Cloudflare Pages le font par défaut ;
`python3 -m http.server` **non** (il renvoie une redirection 301, mise en cache par le
navigateur — pensez à vider le cache si vous l'avez lancé une fois).

## Contenu

```
index.html                 accueil
quisuisje/  institutions/  cadeaux/  prestations/  infos/  pratiques/
retraites/…                2 pages CMS
assets/css   assets/js   assets/img   assets/fonts
serve.py                   serveur statique sans redirection
tools/mirror.py            re-télécharge le site depuis Webflow et régénère ce dossier
```

Les animations sont celles d'origine : `webflow.js` (interactions IX2, menu burger, nav) et
`luxy.js`. Rien n'a été réécrit à la main.

## Écarts assumés par rapport au site en ligne

Trois seulement, tous délibérés :

1. **Polices Google en local.** Le site charge Exo, Bitter et Droid Serif via `webfont.js`
   depuis Google Fonts. Remplacé par `assets/css/fonts.css` + fichiers `.woff2` locaux, pour
   que le miroir fonctionne hors ligne. Droid Serif a été retirée de Google Fonts : elle est
   aliasée sur Noto Serif, sans conséquence — aucun élément du site ne l'utilise réellement
   (vérifié : 0 occurrence dans les styles calculés).
2. **URLs des assets** réécrites du CDN Webflow vers `/assets/…`.
3. **`placeholder.60f9b1840c.svg` absent.** Le CDN Webflow renvoie un **403** sur ce fichier :
   il est déjà cassé sur le site en ligne. Il est reproduit cassé à l'identique (4 images de
   la collection CMS « retraites », masquée).

Le badge « Made in Webflow » en bas à droite est injecté par `webflow.js` et présent en ligne
aussi. Pour le retirer : supprimer le nœud `.w-webflow-badge` en CSS.

## Fidélité vérifiée

Comparaison automatisée entre le miroir et le site en ligne, position/taille/opacité/
transformation/police/couleur de chaque élément du DOM :

| Vérification | Résultat |
|---|---|
| Accueil en 1440×900, 266 éléments | 0 écart |
| Accueil en 375×812, sous-pixel, menu burger ouvert et fermé | 0 écart |
| Animations au scroll, 11 positions × 266 éléments | 0 écart sur 2 926 mesures |
| 8 autres pages en 1440×900, sous-pixel | 0 écart sur 1 515 mesures |
| Structure HTML des 9 pages vs source en ligne | identique |
| 493 références d'assets | toutes présentes (sauf le 403 ci-dessus) |

## Re-synchroniser après une modification dans Webflow

```bash
python3 tools/mirror.py
```

Le script re-télécharge les pages du sitemap, suit les liens internes, récupère CSS/JS/images/
polices, régénère `assets/css/fonts.css` et réécrit les URLs. Il écrase le dossier.
