# StageRadar

Radar d’offres pour un stage de fin d’études (6 mois, début entre mai et septembre 2027), un VIE ou un graduate programme 2028, sur deux pistes :

- **Financement en CIB** : immobilier, infrastructure et projets, fund finance, titrisation et asset finance, LevFin et syndication, trade / commodity / export finance ;
- **Private Markets** : IR et levée de fonds, product specialist et distribution, investissement (dette privée, immobilier, private equity).

Sont aussi suivis : M&A, coverage, ECM / DCM et gestion de fortune. Les summer internships 2027 ont leur propre onglet.

Le site est republié toutes les 20 minutes environ, à partir des sites carrières publics des employeurs (banques, fonds, placement agents, gestionnaires d’actifs et de fortune). Les sites qui n’offrent pas de flux public lisible sont listés dans l’onglet **Sources**, rubrique « À consulter à la main ». Exception : les employeurs qui publient sur Workday (Citi, Barclays, Deutsche Bank, ING, Santander, Apollo, Blackstone…) ne sont relus que toutes les trois heures environ, trois par passage, car Workday bloque une adresse au-delà de quelques dizaines de requêtes.

## Ce que fait le site

- **Vue « Pour toi »** : offres qui démarrent dans la fenêtre avril–septembre 2027 ou dont la date n’est pas précisée, en français ou en anglais, à Paris, Londres, dans le reste de l’Europe, ou en VIE partout.
- **Tout voir** : ajoute les offres hors fenêtre (utiles pour repérer les équipes qui recrutent) et celles qui demandent une autre langue.
- **Badges** : employeur cible, francophone, visa UK, langue requise, lettre de motivation demandée, début à confirmer.
- **Suivi** : boutons « Postulé » et « Masquer ». Le suivi reste dans le navigateur ; rien n’est envoyé ni publié.

## Alertes

À chaque nouvelle offre de la vue « Pour toi », un commentaire est ajouté au ticket du mois, « Alertes StageRadar · <mois> » (onglet *Issues* du dépôt). GitHub l’envoie par mail au propriétaire du dépôt, et en notification si l’application GitHub est installée.

Le premier passage enregistre seulement les offres déjà en ligne, puis les alertes démarrent. Pour couper les alertes, crée une variable de dépôt `ISSUE_ALERTS` = `off`.

## Réglages

Tout le profil (métiers, exclusions, zones, langues, fenêtre de dates, employeurs cibles, score) est dans `internships_project/profile.py`, avec ses tests dans `tests/test_profile.py`. Les sources sont déclarées en haut de `internships_project/internships.py` (Workday, Greenhouse, Recruitee, etc.) et dans `internships_project/source_catalog.py` (sites à consulter à la main).

## Données publiques uniquement

Le dépôt et le site sont publics : ils ne contiennent aucun CV, aucune candidature et aucune donnée personnelle. Le site ne publie que des champs autorisés (`internships_project/public_safety.py`) et refuse toute publication qui ressemblerait à un identifiant ou à un secret.

## Crédits

Moteur de collecte adapté de [MarketDesk](https://github.com/caruanatheo-beep/Internships-Offres), le radar finance de marché du MSc FMI de SKEMA. Merci à son auteur.
