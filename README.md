# StageRadar

Radar d’offres pour un stage de fin d’études (6 mois, début entre mai et septembre 2027), un VIE, un graduate programme 2028 ou un summer 2027, sur cinq pistes, dans cet ordre de priorité :

- **Financement CIB** : immobilier, infrastructure et projets, fund finance, titrisation et asset finance, LevFin, acquisition et syndication, trade et export finance ;
- **Private Markets · clients** : IR, placement agents et levée de fonds, product specialist et distribution, private markets en banque privée et sélection de fonds ;
- **Investissement immo & infra** : immobilier et infrastructure, en equity comme en dette ;
- **M&A immo/infra & DCM** : M&A en immobilier et infrastructure, marchés obligataires primaires ;
- **Gestion de fortune** : banque privée, conseil et gestion sous mandat (hors réseaux d’agences).

Ne sont pas suivis : private equity et dette privée classiques, M&A généraliste, ECM, coverage, analyse crédit et risque.

Le site est republié toutes les 20 minutes environ, à partir des sites carrières publics des employeurs (banques, fonds, placement agents, gestionnaires d’actifs et de fortune). Les sites qui n’offrent pas de flux public lisible sont listés dans l’onglet **Sources**, rubrique « À consulter à la main ». Exception : les employeurs qui publient sur Workday (Citi, Barclays, Deutsche Bank, ING, Santander, Apollo, Blackstone…) ne sont relus que toutes les trois heures environ, trois par passage, car Workday bloque une adresse au-delà de quelques dizaines de requêtes.

## Ce que fait le site

- **Vue « Pour toi »** : stages, VIE, graduate et summers qui démarrent dans la fenêtre ou dont la date n’est pas précisée, à Paris (et en Île-de-France), Londres, Genève, dans le reste de l’Europe, ou en VIE partout. L’onglet **Summer** ne garde que les summers.
- **Jamais publiées** : offres en région, à Zurich ou au Luxembourg, offres qui exigent une autre langue que le français ou l’anglais, et contrats autres que VIE hors d’Europe.
- **Tout voir** : ajoute les offres hors fenêtre, utiles pour repérer les équipes qui recrutent.
- **Badges** : employeur cible, francophone, visa UK, lettre de motivation demandée, début à confirmer.
- **Suivi** : boutons « Postulé » et « Masquer ». Le suivi reste dans le navigateur ; rien n’est envoyé ni publié.

## Alertes

À chaque nouvelle offre de la vue « Pour toi », un commentaire est ajouté au ticket du mois, « Alertes StageRadar · <mois> » (onglet *Issues* du dépôt). GitHub l’envoie par mail au propriétaire du dépôt, et en notification si l’application GitHub est installée.

Les alertes GitHub sont coupées depuis le 13 décembre : le récap quotidien vient du cockpit privé (une notification Claude à 7 h, heure de New York). Pour les rallumer, crée une variable de dépôt `ISSUE_ALERTS` = `on`.

## Réglages

Tout le profil (métiers, exclusions, zones, langues, fenêtre de dates, employeurs cibles, score) est dans `internships_project/profile.py`, avec ses tests dans `tests/test_profile.py`. Les sources sont déclarées en haut de `internships_project/internships.py` (Workday, Greenhouse, Recruitee, etc.) et dans `internships_project/source_catalog.py` (sites à consulter à la main).

## Données publiques uniquement

Le dépôt et le site sont publics : ils ne contiennent aucun CV, aucune candidature et aucune donnée personnelle. Le site ne publie que des champs autorisés (`internships_project/public_safety.py`) et refuse toute publication qui ressemblerait à un identifiant ou à un secret.

## Crédits

Moteur de collecte adapté de [MarketDesk](https://github.com/caruanatheo-beep/Internships-Offres), le radar finance de marché du MSc FMI de SKEMA. Merci à son auteur.
