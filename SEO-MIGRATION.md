# Exploitation SEO / GEO — Key4Nova

Ces instructions décrivent le fonctionnement du code préparé localement. Elles n’attestent pas d’une activation chez Google, dans GTM, dans le DNS ou chez l’hébergeur.

## Offres et Google for Jobs

Le build lit la vue publique Supabase `public_job_offers` avec la même URL et la même clé publiable que `job-feed.js`. Cette vue représente les offres ouvertes et publiées. Les textes ne sont pas traduits automatiquement. Les ID CRM forment les URL : modifier le titre ne change pas la route.

Pour chaque langue disponible : HTML initial avec titre, description intégrale, lieu et informations réelles disponibles, candidature existante et JSON-LD `JobPosting`. Les listes n’ont pas de `JobPosting`. Le pays n’est pas deviné à partir de « Limburg » : il faut un champ `country_code` ou une mention explicite « België / Belgique / Belgium » dans le texte. Sans pays ou date de publication, la fiche reste accessible mais le balisage incomplet est omis et signalé dans le journal de build.

Le client du CRM n’est jamais rendu public. Le schéma utilise `hiringOrganization.name: confidential`, prévu par Google pour un employeur anonyme, et le texte visible indique l’employeur confidentiel via Key4Nova. On n’attribue pas le poste à Key4Nova comme employeur. Aucun salaire, délai ou type de contrat absent n’est inventé. `validThrough` reste absent quand la date limite n’est pas connue ; les champs `valid_through` / `expires_at` seront pris en compte si la vue les expose. Les contrats ne sont normalisés que pour les valeurs explicitement reconnues dans `scripts/seo.py`.

À chaque build, la sortie est reconstruite : une offre retirée de la vue ou arrivée à échéance n’a plus de fiche, ni de schéma, ni d’entrée dans le sitemap complémentaire. Son ancienne URL répondra 404 sur Pages. Le contrôle navigateur `job-detail.js` masque aussi la candidature lorsqu’une offre est absente ou invérifiable ; cela ne remplace pas un rafraîchissement du HTML servi aux robots.

La tâche GitHub prévue est horaire. Une fermeture CRM doit déclencher un workflow manuel si le retrait ne peut pas attendre ; pour un délai maîtrisé, raccorder le CRM à un déclenchement authentifié du workflow depuis son serveur (jamais depuis le navigateur). Si GitHub tarde ou si le flux échoue, la version déjà déployée reste servie. Activer les notifications d’échec, surveiller les tâches planifiées et retirer manuellement une annonce urgente si nécessaire. Une API serveur ou un hébergement avec rendu serveur serait nécessaire pour un retrait immédiat garanti. Aucun de ces raccordements externes n’a été activé.

Valider le code des fiches dans le [Rich Results Test](https://search.google.com/test/rich-results), puis inspecter leur URL dans Search Console après publication autorisée. La [documentation Google JobPosting](https://developers.google.com/search/docs/appearance/structured-data/job-posting) définit les exigences ; leur respect ne garantit pas l’affichage dans Google for Jobs. Jeremy pourra préparer l’Indexing API en complément des sitemaps ; aucune clé de service Google n’est créée ici.

## Sitemap et découverte

Les 21 routes et leurs hreflang fournis dans `sitemap.xml` existent. Le fichier est conservé octet pour octet. Le `robots.txt` source est aussi celui fourni. Le build ajoute seulement une deuxième déclaration `Sitemap` dans sa copie de sortie : `https://www.key4nova.com/sitemap-content.xml`.

Ce sitemap complémentaire contient les 14 articles et les fiches disponibles à cette compilation. Prévenir Jeremy de ce mécanisme avant publication et lui faire soumettre les deux sitemaps. Les nouvelles fiches sont liées depuis les listes en HTML initial. Aucun `lastmod` artificiel n’est ajouté au sitemap complémentaire. Pour une compilation en sous-dossier de prévisualisation, les pages portent `noindex` et le robots de cette copie interdit l’exploration.

## GTM, CMP et confidentialité

Les extraits originaux `GTM-5V5FZBXC` sont centralisés dans `scripts/seo/gtm-head.html` et `gtm-body.html`, reproduits une seule fois par page, y compris les fiches et articles générés. Le script est au début du head, le noscript immédiatement après le body. L’aperçu autonome retire les deux pour éviter des mesures de relecture.

**Le conteneur chargé n’est pas un bandeau ni une preuve de consentement.** Aucun ID CMP, compte GA4 ou consentement accordé n’est simulé. Le code local précédent ne contenait pas de CMP ni de balise d’analyse ; les balises éventuellement publiées dans le conteneur distant ne peuvent pas être déduites du dépôt.

Avant mise en ligne :

1. Key4Nova crée son compte CMP et vérifie les domaines autorisés, le français, l’anglais et le néerlandais.
2. Configurer des boutons accepter, refuser et personnaliser de même accessibilité. Des propositions de libellés sont disponibles dans `scripts/seo/cmp-copy.json`, fichier de configuration préparatoire non servi par le build.
3. Transmettre l’ID à Jeremy. Il installe le modèle officiel du CMP dans **Consent Initialization** de GTM, une seule fois. La langue peut suivre `document.documentElement.lang`.
4. Jeremy configure Consent Mode v2 avec `analytics_storage`, `ad_storage`, `ad_user_data`, `ad_personalization` refusés par défaut ; aucun tag de collecte sans accord. Utiliser le blocage explicite des balises et vérifier aussi les requêtes sans cookies : la seule valeur `denied` ne garantit pas l’absence de pings en mode avancé.
5. Le CMP doit permettre de rouvrir les préférences depuis chaque page : raccorder son bouton/lien natif dans le footer partagé ou son widget persistant, avec les libellés préparés. Ne pas ajouter un faux bouton inactif dans le site en attendant.
6. Tester dans GTM Preview : première visite, refus, accord, choix partiels, retrait et navigation entre langues. Vérifier le réseau, l’absence de cookies d’analyse avant accord, l’absence de doublons et le cas JavaScript désactivé. Le noscript GTM nécessite également une revue des tags distants.
7. Jeremy configure ensuite GA4 et les événements de contact/candidature. Ne jamais envoyer nom, e-mail, téléphone, CV ou remarque dans dataLayer/GA4. Les tests locaux n’ajoutent aucun événement d’analyse.

La [documentation Google sur le consentement](https://developers.google.com/tag-platform/security/guides/consent) détaille le raccordement. La mise en ligne des extraits GTM doit être coordonnée avec cette configuration : les contrôles locaux ne prouvent pas le comportement du conteneur distant.

Les politiques existantes FR/EN/NL nécessitent une révision humaine : ancien nom « Page », bannière/boutons absents, catégories de cookies non inventoriées, conservation générique de 12 mois, fonctionnalités de compte/panier/recherche qui ne correspondent pas au site. Ajouter une description validée des candidatures : identité, coordonnées, CV facultatif, remarque, consentement, CRM Supabase, traitement serveur et notification du recruteur par Outlook. Faire confirmer responsable de traitement, base légale, durées, destinataires, transferts, sous-traitants, droits et contact. Ne pas inventer une liste de cookies ni des durées. Ces textes juridiques n’ont pas été réécrits automatiquement.

## Redirections HTTP 301

GitHub Pages sert des fichiers statiques ; ce dépôt n’a pas de moteur de règles serveur tel que Nginx ou de fichier `_redirects` interprété par Pages. La redirection JavaScript de `404.html` reste un secours navigateur, avec un statut HTTP 404 initial. Elle n’est jamais présentée comme une 301.

Le CSV source a été revu route par route. Les cibles obsolètes `/en/entreprises/`, `/en/a-propos/`, `/en/offres/`, `/nl/...` ont été corrigées vers les vraies pages. Les anciens articles sont associés à leur texte restauré, même si leur ancienne adresse avait un préfixe de langue différent. `/insights/` et les pages actuelles sont conservées. `/blue-collars` a une destination industrie existante. Les contacts aboutissent à l’ancre `#contact` des pages À propos.

Les 60 adresses d’anciennes offres exigent une correspondance entre références historiques KEJ/KEM/KEV et ID du CRM actuel. La vue publique n’expose pas cette référence : aucun lien actif n’a été inventé ni redirigé aveuglément vers une liste. Après contrôle CRM, ajouter une 301 vers la fiche si l’offre est encore active ; pour une annonce définitivement expirée, choisir avec Jeremy le retrait 404/410 ou une destination réellement pertinente.

Les adresses `/terms`, `/fr/terms`, `/nl/terms` restent sans équivalent : récupérer les conditions générales historiques ou faire approuver de nouveaux textes. Ne pas les envoyer vers la politique de confidentialité. L’article « navigating-economic-waters-of-2024-belgiums-approach-to-wage-indexation » manque dans les 14 textes et nécessite une récupération ou un choix éditorial explicite.

Le fichier `scripts/seo/redirects.nginx.conf` contient une map de correspondances exactes prêtes, y compris les variantes avec barre finale et sans boucle vers elles-mêmes. Il **ne doit pas être copié sur GitHub Pages en pensant l’activer**. Exemple pour la personne ayant accès à un reverse proxy Nginx :

```nginx
# http {} :
include /etc/nginx/key4nova/redirects.nginx.conf;

# server HTTPS existant pour www.key4nova.com :
if ($key4nova_legacy_target != "") {
    return 301 $key4nova_legacy_target$is_args$args$key4nova_legacy_fragment;
}
# Les autres requêtes suivent le proxy/origin configuré et ses réglages TLS/Host.
```

L’opérateur doit raccorder cette map à un proxy/CDN qui reçoit effectivement le trafic du domaine, ou migrer vers un hébergement capable de redirections HTTP. Il faut vérifier TLS, DNS et le routage vers l’origine avant bascule. La seconde map sépare l’ancre `#contact` pour préserver les paramètres de requête avant le fragment. Une autre solution consiste à utiliser les paires de la map dans des règles de redirection CDN exactes qui savent gérer séparément chemin, requête et fragment.

Après activation : `curl -I https://www.key4nova.com/fr` doit renvoyer 301 avec la bonne Location, puis 200 à destination ; tester chaque règle, les variantes, les paramètres, l’absence de boucles et les routes actuelles. Vérifier aussi HTTP → HTTPS et non-www → www dans l’infrastructure. Aucune modification DNS, CDN, serveur ou hébergement n’a été faite.

## Métadonnées et contenu

Toutes les pages indexables ont une canonical auto-référente sous `https://www.key4nova.com/`, des hreflang absolus et réciproques uniquement pour des contenus réellement équivalents, et des balises Open Graph fondées sur les titres, descriptions et logo existants. Une future image de partage dédiée peut être conçue et validée, sans changement obligatoire du design actuel.

`EmploymentAgency` reprend les informations du pied de page, recoupées avec le [site public de Key4Nova](https://www.key4nova.com/) : nom, URL, logo, e-mail, téléphone, adresse à Rhode-Saint-Genèse, numéro de TVA/BCE et profil LinkedIn de l’entreprise. Aucun chiffre commercial historique n’est ajouté. Les liens de profils des consultants ne sont pas réutilisés comme `sameAs` de l’entreprise. Les `FAQPage` reflètent les questions/réponses visibles des trois accueils ; aucun résultat enrichi n’est promis.

Les 14 articles gardent leurs titres, dates et textes source. Aucune image ni traduction n’est inventée. `Article` décrit le titre, la langue, la date et l’éditeur ; aucun auteur individuel n’est ajouté sans attribution vérifiée. Les imperfections éditoriales historiques sont conservées. Les pages À propos ont un bloc Contact avec adresse e-mail lisible et ancre stable, et téléphone déjà présents dans le pied de page, sans nouveau serveur de formulaire.

`llms.txt` reprend les secteurs et liens déjà présents en FR/EN/NL. C’est une aide de navigation complémentaire, sans garantie d’utilisation par les moteurs IA. Les pages sectorielles et nouvelles FAQ nécessitent des contenus approuvés ; ne pas republier des statistiques historiques non confirmées.

## Mise en ligne après autorisation

1. Finaliser CMP/GTM et les textes de confidentialité, résoudre ou accepter explicitement les éléments de migration encore en attente, valider le domaine et HTTPS.
2. Installer les dépendances ; exécuter préparation, validation, tests unitaires, build connecté au vrai flux, validation de sortie et contrôle navigateur. Faire une relecture humaine des articles et des traductions.
3. Vérifier `git status --short`, `git diff --cached --name-only`, `git check-ignore` et le contenu de `_site`. Ne jamais inclure le ZIP ou `docs/seo-migration/` dans le commit. Le rapport local et les sources de travail y restent ignorés.
4. Obtenir l’autorisation du propriétaire avant tout push GitHub ou déploiement. Le workflow sur `main` publiera automatiquement et activera le cycle horaire prévu.
5. Après publication, contrôler les URL, les sitemaps, robots, les formulaires avec un scénario approuvé, le consentement, GTM Preview, Rich Results Test et Search Console. Faire activer les vraies 301 par l’opérateur de l’infrastructure.
6. Jeremy soumet les deux sitemaps et suit indexation, erreurs, offres et trafic sur plusieurs semaines. Activer la surveillance des builds et suivre le retrait réel d’une offre de test approuvée.

L’impact attendu est une meilleure découverte des contenus et des offres et une migration plus cohérente. Ni les changements techniques ni les données structurées ne garantissent un classement, une indexation immédiate ou des citations par les IA.
