# StageRadar

Radar d’offres pour un stage de fin d’études (6 mois, début entre mai et septembre 2027), un VIE, un graduate programme 2028 ou un summer 2027, sur cinq pistes, dans cet ordre de priorité :

- **Financement CIB** : immobilier, infrastructure et projets, fund finance, titrisation et asset finance, LevFin, acquisition et syndication, debt advisory, trade et export finance ; crédit chez les seules banques « bulge bracket » ;
- **Private Markets · clients** : IR, placement agents et levée de fonds, product specialist et distribution, private markets en banque privée et sélection de fonds ;
- **Investissement immo & infra** : immobilier et infrastructure, en equity comme en dette ;
- **M&A immo/infra & DCM** : M&A en immobilier et infrastructure, conseil immobilier (capital markets et dette chez JLL, CBRE, Cushman…), marchés obligataires primaires ;
- **Gestion de fortune** : banque privée, conseil et gestion sous mandat (hors réseaux d’agences).

Ne sont pas suivis : private equity et dette privée classiques, M&A généraliste, ECM, coverage, analyse crédit et risque ailleurs que dans une banque « bulge bracket ».

Le site est republié toutes les 20 minutes environ, à partir des sites carrières publics des employeurs (banques, fonds, placement agents, gestionnaires d’actifs et de fortune). Les sites qui n’offrent pas de flux public lisible sont listés dans l’onglet **Sources**, rubrique « À consulter à la main ». Exception : les employeurs qui publient sur Workday (Citi, Barclays, Deutsche Bank, ING, Santander, Apollo, Blackstone…) ne sont relus que toutes les trois heures environ, douze par passage et dans un vrai navigateur, car Workday refuse les lectures trop fréquentes ; les portails « campus » de Tal.net (Rothschild & Co, Evercore, Jefferies, Morgan Stanley) ne le sont que deux fois par jour. Si un site demande de prouver qu’on est humain, le radar s’arrête là et le signale. JobTeaser n’est pas lu : ses conditions interdisent l’extraction automatique.

## Ce que fait le site

- **Vue « Pour toi »** : stages, VIE, graduate et summers où l’on peut postuler aujourd’hui, qui démarrent dans la fenêtre ou dont la date n’est pas précisée, à Paris (et en Île-de-France), Londres, Genève, dans le reste de l’Europe, ou en VIE partout. L’onglet **Summer** ne garde que les summers.
- **Ouverte, vérifiée** : une offre n’y figure que si l’employeur l’a confirmée depuis moins de 36 heures (ou s’il a annoncé une date de clôture encore à venir). Pour BNP Paribas, dont les pages publiques gardent des offres déjà closes, le radar interroge le portail de candidature lui-même (`internships_project/open_check.py`). Les offres d’un site fermé par l’employeur, ou que le radar n’a pas pu relire, restent dans « Tout voir » avec leur raison.
- **Retirée** : quand une offre quitte le site, le radar repose la question à l’employeur pendant deux mois. Celles qu’il a fermées (deux lectures concordantes) sont publiées dans `closed.json` : adresse, raison, jour (`internships_project/closures.py`). Une liste de candidatures tenue ailleurs peut ainsi savoir qu’une offre est perdue.
- **Nouveau** : veut dire nouveau sur le marché. Une offre qui change d’adresse ou qui revient après une panne garde sa première date (`internships_project/offer_state.py`).
- **Jamais publiées** : offres en région, à Zurich ou au Luxembourg, offres qui exigent une autre langue que le français ou l’anglais, et contrats autres que VIE hors d’Europe.
- **Signaux** : stages qui démarrent en janvier-mars 2027 à Paris, Londres ou Genève. Trop tôt pour postuler, mais l’équipe reprendra sans doute un stagiaire vers juillet : c’est le moment de lui écrire. Ils ont leur propre vue, hors de « Pour toi ».
- **Tout voir** : ajoute les offres écartées, chacune avec sa raison : début hors fenêtre, visa britannique refusé par l’employeur, « placement year » réservé aux licences, siège d’investissement ultra-sélectif, maison immobilière peu connue, simple gestion d’actifs immobiliers.
- **Badges** : employeur cible, francophone, visa UK, lettre de motivation demandée, début à confirmer.
- **Suivi** : boutons « Postulé » et « Masquer ». Le suivi reste dans le navigateur ; rien n’est envoyé ni publié.

## Alertes

À chaque nouvelle offre de la vue « Pour toi », un commentaire est ajouté au ticket du mois, « Alertes StageRadar · <mois> » (onglet *Issues* du dépôt). GitHub l’envoie par mail au propriétaire du dépôt, et en notification si l’application GitHub est installée.

Les alertes GitHub sont coupées depuis le 13 décembre : le récap quotidien vient du cockpit privé (une notification Claude à 7 h, heure de New York). Pour les rallumer, crée une variable de dépôt `ISSUE_ALERTS` = `on`.

## Vérifier une offre à la main

`python3 -m internships_project.open_check --browser URL [URL ...]` répond `open`, `closed`, `paused` (site fermé jusqu’à une date) ou `unknown` pour chaque adresse, sans rien remplir ni envoyer.

## Réglages

Tout le profil (métiers, exclusions, zones, langues, fenêtre de dates, employeurs cibles, score) est dans `internships_project/profile.py`, avec ses tests dans `tests/test_profile.py`. Les sources sont déclarées en haut de `internships_project/internships.py` (Workday, Greenhouse, Recruitee, etc.) et dans `internships_project/source_catalog.py` (sites à consulter à la main).

## Données publiques uniquement

Le dépôt et le site sont publics : ils ne contiennent aucun CV, aucune candidature et aucune donnée personnelle. Le site ne publie que des champs autorisés (`internships_project/public_safety.py`) et refuse toute publication qui ressemblerait à un identifiant ou à un secret.

## Crédits

Moteur de collecte adapté de [MarketDesk](https://github.com/caruanatheo-beep/Internships-Offres), le radar finance de marché du MSc FMI de SKEMA. Merci à son auteur.
