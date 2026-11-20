# Key4Nova — site corporate multilingue

Site statique FR/EN/NL, avec offres et candidatures reliées au CRM Supabase existant. Le design et les ressources d’origine sont conservés. Les offres sont également rendues en HTML à la compilation pour leur indexation.

## Vérification locale

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/prepare_seo.py
python3 scripts/validate.py
python3 scripts/test_seo.py
python3 scripts/build_pages.py _site
python3 scripts/validate.py _site
python3 -m http.server 8000 --directory _site
```

Le build exige un accès au **flux public** Supabase. Une erreur ou une réponse incomplète bloque la génération et la publication ; aucune clé privée n’est nécessaire. `--jobs-file /chemin/flux.json` sert uniquement aux tests locaux déterministes, jamais au workflow de production.

Pour simuler le sous-dossier GitHub Pages : `python3 scripts/build_pages.py _site /Key4Nova-siteweb`. Les pages de cet aperçu sont `noindex`, les canoniques restent sur `https://www.key4nova.com/`.

Pour l’aperçu autonome de relecture : `python3 scripts/export_preview.py _site` après un build à la racine, puis ouvrir `preview.html`. GTM est retiré de cet aperçu. Sans argument, l’export utilise les pages sources et n’inclut pas les offres générées. Les formulaires et le flux d’offres nécessitent toujours une connexion réseau.

## Génération et publication

- `scripts/prepare_seo.py` applique les deux extraits GTM exacts, la canonical, les hreflang absolus, Open Graph et les schémas communs. Il régénère les articles depuis `content/insights.json`.
- `scripts/build_pages.py` copie une liste explicite de fichiers publics, génère les fiches d’offres et préremplit les listes dans le HTML initial. `scripts/`, `content/`, `docs/`, `qa/`, Supabase, README, ZIP et `preview.html` sont exclus de la sortie.
- `sitemap.xml` est celui fourni par Jeremy, sans modification. Le build génère `sitemap-content.xml` pour la page Life Sciences, les articles et offres et ajoute sa déclaration dans le `robots.txt` de sortie.
- `.github/workflows/pages.yml` prépare, teste, compile et valide avant de publier sur GitHub Pages. Il conserve le déclenchement sur `main` et prévoit un rafraîchissement horaire des offres après une publication autorisée. Les tâches planifiées GitHub peuvent être retardées ou désactivées par GitHub : ce n’est pas une garantie de retrait instantané.
- La configuration de domaine personnalisé et « Enforce HTTPS » doit être vérifiée dans GitHub Pages par le propriétaire. Aucun `CNAME` n’est inventé.

**Ne pas pousser ni déclencher de publication sans autorisation du propriétaire.** Un push sur `main` déclenche le workflow existant.

## Contenu et connexions

Les 21 pages statiques restent en FR/EN/NL. Les 14 articles historiques sont restaurés dans leur langue d’origine : 13 EN, 1 FR, sans traduction inventée. Les archives des trois langues les référencent.

Les fiches d’offres utilisent l’ID CRM stable : `/offres/ID/`, `/en/careers/ID/`, `/nl/vacatures/ID/`, uniquement dans les langues où un texte est réellement disponible. Les listes conservent le rafraîchissement navigateur via `job-feed.js`. Elles proposent la fiche générée, avec indication de sa langue. Une offre nouvellement publiée reste consultable dans la liste avant le prochain build ; sa fiche apparaît après la compilation suivante.

`apply-form.js` et son endpoint `website-application` sont conservés : validation serveur, candidature, CV facultatif PDF/DOCX, consentement et recours e-mail. Aucun endpoint, clé ni règle Supabase n’a été remplacé. La clé `sb_publishable_…` est publique par conception ; ne jamais ajouter de clé secrète au dépôt.

Les conditions de suivi, l’activation CMP, les limites d’expiration et le plan de redirections HTTP 301 sont détaillés dans [SEO-MIGRATION.md](SEO-MIGRATION.md).

## Tests navigateur

Playwright/Chromium est une dépendance de développement facultative, installée hors du projet :

```sh
PLAYWRIGHT_MODULE=/chemin/vers/playwright node scripts/browser-seo-check.cjs
```

Le serveur doit servir `_site` sur le port 8000 ; adapter `SEO_BUILD_DIR` au chemin du build (défaut : `/tmp/key4nova-site`). Le test avancé fourni utilise l’offre réelle 97 comme cas de contrôle et une copie de HEAD dans `/tmp/key4nova-before` pour la comparaison visuelle. Les POST de candidatures sont interceptés : aucun candidat de test n’est envoyé au CRM. Voir le rapport local pour les résultats effectivement exécutés.
