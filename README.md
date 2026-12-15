# Codes en vigueur — miroir textuel de Légifrance

76 codes législatifs et réglementaires français en vigueur, en Markdown structuré (données consolidées identiques aux PDF « dernière version » du site), synchronisé chaque soir automatiquement depuis l'open data DILA.

- **Structure** : un dossier par code, **un fichier `.md` par Titre** du code (+ fichiers séparés pour les préambules et annexes).
- **Volume** : 76 codes, ~159 494 articles en vigueur.
- **Dernière synchronisation** : 2026-12-11T22:57:59+00:00
- **Source** : <https://echanges.dila.gouv.fr/OPENDATA/LEGI/> (dataset LEGI, licence ouverte) — <https://www.data.gouv.fr/fr/datasets/53ae8af9a3a729709f56d50c/>
- **Site officiel** : <https://www.legifrance.gouv.fr/liste/code?etatTexte=VIGUEUR&etatTexte=VIGUEUR_DIFF>
- **Licence des contenus** : [Licence Ouverte 2.0 / Etalab](LICENCE.txt).

## Contexte
Reprise d'une initiative du Code civil français, sous git https://github.com/steeve/france.code-civil
élargie aux autres codes

L'historique des modifications des codes législatifs est consultable via l'historique des commits git ici : https://github.com/jpca/lex-fr/commits/main/

## Traitements
Les codes sont mis à jour automatiquement chaque soir, à partir des données de la DILA, les diffs git servent à pour produire des rapports d'analyses avec l'intelligence artificielle :
- par branches analyses/* : https://github.com/jpca/lex-fr/branches/all?query=analyses%2F
- ou sur le github pages de lex-fr : https://jpca.github.io/lex-fr

### VIGUEUR / VIGUEUR_DIFF

La liste du site fusionne les codes *en vigueur* (VIGUEUR) et leurs *versions à venir* (VIGUEUR_DIFF, dispositions entrant plus tard en application). Ce miroir rend la version actuellement en vigueur ; les dates des versions à venir de chaque code figurent dans la colonne ci-dessous et dans chaque `_meta.json`. Quand DILA consolide une version à venir, la bascule apparaît ici la nuit suivante.


## Index

| Code | Version du | À venir | Articles | Dossier |
|---|---|---|---|---|
| [Code civil](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070721/) | 2026-06-27 | 2026-12-31, 2027-01-06, 2029-01-01 | 2897 | [`code-civil`](codes/code-civil/) |
| [Code de commerce](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000005634379/) | 2026-10-01 | 2027-01-01, 2027-01-06, 2029-01-01 | 7238 | [`code-de-commerce`](codes/code-de-commerce/) |
| [Code de déontologie des architectes](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074232/) | 1992-09-23 | — | 48 | [`code-de-deontologie-des-architectes`](codes/code-de-deontologie-des-architectes/) |
| [Code de justice administrative](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070933/) | 2026-09-01 | 2027-01-01 | 1278 | [`code-de-justice-administrative`](codes/code-de-justice-administrative/) |
| [Code de justice militaire (nouveau)](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071360/) | 2025-12-01 | 2029-01-01 | 477 | [`code-de-justice-militaire-nouveau`](codes/code-de-justice-militaire-nouveau/) |
| [Code de l'action sociale et des familles](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074069/) | 2026-12-06 | 2027-01-01, 2027-07-01, 2027-09-01, 2028-01-01, 2028-12-01, 2029-01-01, 2029-05-01, 2030-01-01, 2030-12-01, 2031-12-01, 2034-12-31, 2035-01-01 | 3657 | [`code-de-l-action-sociale-et-des-familles`](codes/code-de-l-action-sociale-et-des-familles/) |
| [Code de l'artisanat](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006075116/) | 2025-12-11 | 2027-01-01 | 392 | [`code-de-l-artisanat`](codes/code-de-l-artisanat/) |
| [Code de l'aviation civile](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074234/) | 2025-02-07 | — | 12 | [`code-de-l-aviation-civile`](codes/code-de-l-aviation-civile/) |
| [Code de l'entrée et du séjour des étrangers et du droit d'asile](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070158/) | 2026-08-01 | 2026-12-31, 2027-01-01, 2028-01-01, 2028-07-01, 2029-01-01, 2030-01-01 | 2466 | [`code-de-l-entree-et-du-sejour-des-etrangers-et-du-droit-d-asile`](codes/code-de-l-entree-et-du-sejour-des-etrangers-et-du-droit-d-asile/) |
| [Code de l'environnement](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074220/) | 2026-09-01 | 2027-01-01, 2027-12-31, 2028-01-01, 2029-01-01, 2030-01-01, 2222-02-22 | 7228 | [`code-de-l-environnement`](codes/code-de-l-environnement/) |
| [Code de l'expropriation pour cause d'utilité publique](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074224/) | 2026-10-01 | — | 372 | [`code-de-l-expropriation-pour-cause-d-utilite-publique`](codes/code-de-l-expropriation-pour-cause-d-utilite-publique/) |
| [Code de l'organisation judiciaire](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071164/) | 2026-09-01 | 2026-12-31, 2027-01-01, 2029-01-01 | 982 | [`code-de-l-organisation-judiciaire`](codes/code-de-l-organisation-judiciaire/) |
| [Code de l'urbanisme](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074075/) | 2026-09-01 | 2027-01-01, 2029-01-01, 2222-02-22 | 2441 | [`code-de-l-urbanisme`](codes/code-de-l-urbanisme/) |
| [Code de l'éducation](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071191/) | 2026-10-01 | 2027-01-01, 2027-09-01, 2028-01-01, 2028-09-01, 2029-01-01, 2030-01-01, 2036-01-01, 2222-02-22 | 5015 | [`code-de-l-education`](codes/code-de-l-education/) |
| [Code de l'énergie](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000023983208/) | 2026-10-23 | 2027-01-01, 2027-07-01, 2028-06-16, 2029-01-01, 2030-01-01, 2222-02-22 | 3221 | [`code-de-l-energie`](codes/code-de-l-energie/) |
| [Code de la commande publique](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000037701019/) | 2026-09-01 | 2027-01-01, 2030-12-31 | 1790 | [`code-de-la-commande-publique`](codes/code-de-la-commande-publique/) |
| [Code de la consommation](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069565/) | 2026-11-20 | 2027-01-01, 2028-01-01, 2029-01-01, 2222-02-22 | 2042 | [`code-de-la-consommation`](codes/code-de-la-consommation/) |
| [Code de la construction et de l'habitation](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074096/) | 2026-10-01 | 2027-01-01, 2027-02-21, 2028-01-01, 2029-01-01 | 4059 | [`code-de-la-construction-et-de-l-habitation`](codes/code-de-la-construction-et-de-l-habitation/) |
| [Code de la défense](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071307/) | 2026-09-01 | 2027-01-01, 2027-08-01, 2027-08-16, 2027-09-01, 2029-01-01 | 3409 | [`code-de-la-defense`](codes/code-de-la-defense/) |
| [Code de la famille et de l'aide sociale](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006072637/) | 2019-12-30 | — | 12 | [`code-de-la-famille-et-de-l-aide-sociale`](codes/code-de-la-famille-et-de-l-aide-sociale/) |
| [Code de la justice pénale des mineurs](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000039086952/) | 2026-07-25 | 2027-01-01, 2027-03-01, 2029-01-01 | 471 | [`code-de-la-justice-penale-des-mineurs`](codes/code-de-la-justice-penale-des-mineurs/) |
| [Code de la Légion d'honneur, de la Médaille militaire et de l'ordre national du Mérite](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071007/) | 2025-01-24 | — | 230 | [`code-de-la-legion-d-honneur-de-la-medaille-militaire-et-de-l-ordre-nat`](codes/code-de-la-legion-d-honneur-de-la-medaille-militaire-et-de-l-ordre-nat/) |
| [Code de la mutualité](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074067/) | 2026-06-19 | 2029-01-01 | 532 | [`code-de-la-mutualite`](codes/code-de-la-mutualite/) |
| [Code de la propriété intellectuelle](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069414/) | 2025-03-13 | 2026-09-01, 2029-01-01 | 1897 | [`code-de-la-propriete-intellectuelle`](codes/code-de-la-propriete-intellectuelle/) |
| [Code de la recherche](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071190/) | 2026-09-01 | — | 1027 | [`code-de-la-recherche`](codes/code-de-la-recherche/) |
| [Code de la route](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074228/) | 2026-05-01 | 2027-01-01, 2029-01-01 | 1141 | [`code-de-la-route`](codes/code-de-la-route/) |
| [Code de la santé publique](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006072665/) | 2026-11-30 | 2027-01-01, 2027-02-01, 2027-09-01, 2027-12-31, 2028-01-01, 2029-01-01, 2029-05-01, 2029-08-19, 2030-01-01, 2222-02-22 | 13548 | [`code-de-la-sante-publique`](codes/code-de-la-sante-publique/) |
| [Code de la sécurité intérieure](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000025503132/) | 2026-10-01 | 2026-12-31, 2027-01-01, 2029-01-01, 2222-02-22 | 2890 | [`code-de-la-securite-interieure`](codes/code-de-la-securite-interieure/) |
| [Code de la sécurité sociale](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006073189/) | 2026-11-01 | 2026-12-25, 2027-01-01, 2027-09-01, 2027-12-12, 2028-01-01, 2029-01-01, 2030-01-01, 2036-03-31, 2222-02-22 | 7282 | [`code-de-la-securite-sociale`](codes/code-de-la-securite-sociale/) |
| [Code de la voirie routière](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070667/) | 2026-01-01 | 2029-01-01 | 444 | [`code-de-la-voirie-routiere`](codes/code-de-la-voirie-routiere/) |
| [Code de procédure civile](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070716/) | 2026-10-01 | 2026-12-31, 2027-01-01, 2029-06-30 | 2026 | [`code-de-procedure-civile`](codes/code-de-procedure-civile/) |
| [Code de procédure pénale](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071154/) | 2026-10-23 | 2021-09-30, 2027-01-01, 2028-01-01, 2029-01-01, 2222-02-22 | 1966 | [`code-de-procedure-penale`](codes/code-de-procedure-penale/) |
| [Code des assurances](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006073984/) | 2026-08-11 | 2027-01-01, 2029-01-01, 2222-02-22 | 2370 | [`code-des-assurances`](codes/code-des-assurances/) |
| [Code des communes](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070162/) | 2025-10-01 | 2027-01-01 | 177 | [`code-des-communes`](codes/code-des-communes/) |
| [Code des communes de la Nouvelle-Calédonie](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070300/) | 2026-06-21 | 2027-01-01, 2029-01-01, 2222-02-22 | 807 | [`code-des-communes-de-la-nouvelle-caledonie`](codes/code-des-communes-de-la-nouvelle-caledonie/) |
| [Code des douanes](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071570/) | 2026-08-01 | 2027-01-01, 2029-01-01 | 1281 | [`code-des-douanes`](codes/code-des-douanes/) |
| [Code des impositions sur les biens et services](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000044595989/) | 2026-09-01 | 2027-01-01, 2027-02-01, 2027-03-26, 2027-07-01, 2028-01-01, 2028-07-01, 2029-01-01, 2030-01-01, 2030-07-01, 2031-01-01, 2032-01-01, 2035-01-01, 2222-02-22 | 1292 | [`code-des-impositions-sur-les-biens-et-services`](codes/code-des-impositions-sur-les-biens-et-services/) |
| [Code des instruments monétaires et des médailles](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070666/) | 2009-05-14 | — | 6 | [`code-des-instruments-monetaires-et-des-medailles`](codes/code-des-instruments-monetaires-et-des-medailles/) |
| [Code des juridictions financières](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070249/) | 2026-01-01 | 2029-01-01 | 1303 | [`code-des-juridictions-financieres`](codes/code-des-juridictions-financieres/) |
| [Code des pensions civiles et militaires de retraite](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070302/) | 2026-09-01 | 2027-01-01, 2029-01-01 | 261 | [`code-des-pensions-civiles-et-militaires-de-retraite`](codes/code-des-pensions-civiles-et-militaires-de-retraite/) |
| [Code des pensions de retraite des marins français du commerce, de pêche ou de plaisance](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074066/) | 2022-01-31 | — | 31 | [`code-des-pensions-de-retraite-des-marins-francais-du-commerce-de-peche`](codes/code-des-pensions-de-retraite-des-marins-francais-du-commerce-de-peche/) |
| [Code des pensions militaires d'invalidité et des victimes de la guerre](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074068/) | 2025-12-15 | — | 1180 | [`code-des-pensions-militaires-d-invalidite-et-des-victimes-de-la-guerre`](codes/code-des-pensions-militaires-d-invalidite-et-des-victimes-de-la-guerre/) |
| [Code des ports maritimes](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074233/) | 2021-09-10 | — | 30 | [`code-des-ports-maritimes`](codes/code-des-ports-maritimes/) |
| [Code des postes et des communications électroniques](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070987/) | 2026-08-19 | 2027-01-01, 2029-01-01 | 733 | [`code-des-postes-et-des-communications-electroniques`](codes/code-des-postes-et-des-communications-electroniques/) |
| [Code des procédures civiles d'exécution](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000025024948/) | 2026-08-19 | 2026-12-31 | 754 | [`code-des-procedures-civiles-d-execution`](codes/code-des-procedures-civiles-d-execution/) |
| [Code des relations entre le public et l'administration](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000031366350/) | 2026-01-01 | 2029-01-01 | 475 | [`code-des-relations-entre-le-public-et-l-administration`](codes/code-des-relations-entre-le-public-et-l-administration/) |
| [Code des transports](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000023086525/) | 2026-09-22 | 2027-01-01, 2027-03-26, 2027-12-01, 2028-01-01, 2029-01-01, 2030-01-01, 2035-01-01, 2222-02-22 | 9176 | [`code-des-transports`](codes/code-des-transports/) |
| [Code disciplinaire et pénal de la marine marchande](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071188/) | 2018-01-01 | — | 1 | [`code-disciplinaire-et-penal-de-la-marine-marchande`](codes/code-disciplinaire-et-penal-de-la-marine-marchande/) |
| [Code du cinéma et de l'image animée](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000020908868/) | 2026-09-01 | 2027-01-01, 2029-01-01, 2030-01-01 | 2056 | [`code-du-cinema-et-de-l-image-animee`](codes/code-du-cinema-et-de-l-image-animee/) |
| [Code du domaine de l'Etat](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070208/) | 2023-05-26 | — | 472 | [`code-du-domaine-de-l-etat`](codes/code-du-domaine-de-l-etat/) |
| [Code du domaine de l'Etat et des collectivités publiques applicable à la collectivité territoriale de Mayotte](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074235/) | 2011-11-25 | — | 3 | [`code-du-domaine-de-l-etat-et-des-collectivites-publiques-applicable-a`](codes/code-du-domaine-de-l-etat-et-des-collectivites-publiques-applicable-a/) |
| [Code du domaine public fluvial et de la navigation intérieure](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074237/) | 2014-05-28 | — | 0 | [`code-du-domaine-public-fluvial-et-de-la-navigation-interieure`](codes/code-du-domaine-public-fluvial-et-de-la-navigation-interieure/) |
| [Code du patrimoine](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074236/) | 2025-09-01 | 2029-01-01 | 1644 | [`code-du-patrimoine`](codes/code-du-patrimoine/) |
| [Code du service national](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071335/) | 2026-08-19 | 2029-01-01 | 620 | [`code-du-service-national`](codes/code-du-service-national/) |
| [Code du sport](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071318/) | 2026-10-08 | 2027-01-01, 2028-01-01, 2029-01-01 | 1905 | [`code-du-sport`](codes/code-du-sport/) |
| [Code du tourisme](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006074073/) | 2026-09-03 | 2027-01-01, 2029-01-01, 2034-01-01 | 647 | [`code-du-tourisme`](codes/code-du-tourisme/) |
| [Code du travail](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006072050/) | 2026-11-01 | 2026-12-26, 2027-01-01, 2027-01-15, 2027-06-25, 2027-07-01, 2027-12-31, 2028-01-01, 2028-07-01, 2029-01-01, 2029-03-01, 2032-01-01, 2035-01-01, 2036-01-01, 2222-02-22 | 11479 | [`code-du-travail`](codes/code-du-travail/) |
| [Code du travail maritime](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006072051/) | 2020-09-25 | — | 3 | [`code-du-travail-maritime`](codes/code-du-travail-maritime/) |
| [Code forestier (nouveau)](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000025244092/) | 2026-07-01 | 2029-01-01 | 1368 | [`code-forestier-nouveau`](codes/code-forestier-nouveau/) |
| [Code général de la fonction publique](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000044416551/) | 2026-08-19 | 2027-01-01, 2028-01-01, 2029-01-01 | 4242 | [`code-general-de-la-fonction-publique`](codes/code-general-de-la-fonction-publique/) |
| [Code général de la propriété des personnes publiques](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070299/) | 2026-09-01 | 2028-01-01, 2029-01-01, 2222-02-22 | 1128 | [`code-general-de-la-propriete-des-personnes-publiques`](codes/code-general-de-la-propriete-des-personnes-publiques/) |
| [Code général des collectivités territoriales](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070633/) | 2026-10-01 | 2027-01-01, 2027-12-31, 2028-01-01, 2029-01-01, 2222-02-22 | 6559 | [`code-general-des-collectivites-territoriales`](codes/code-general-des-collectivites-territoriales/) |
| [Code général des impôts](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069577/) | 2026-09-01 | 2027-01-01, 2028-01-01, 2029-01-01, 2030-01-01, 2030-07-01, 2031-01-01, 2222-02-22 | 1978 | [`code-general-des-impots`](codes/code-general-des-impots/) |
| [Code général des impôts, annexe I](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069568/) | 2025-07-01 | — | 71 | [`code-general-des-impots-annexe-I`](codes/code-general-des-impots-annexe-I/) |
| [Code général des impôts, annexe II](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069569/) | 2026-07-11 | 2027-08-01, 2030-01-01 | 669 | [`code-general-des-impots-annexe-II`](codes/code-general-des-impots-annexe-II/) |
| [Code général des impôts, annexe III](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069574/) | 2026-03-31 | 2029-01-01 | 1108 | [`code-general-des-impots-annexe-III`](codes/code-general-des-impots-annexe-III/) |
| [Code général des impôts, annexe IV](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069576/) | 2026-12-01 | — | 479 | [`code-general-des-impots-annexe-IV`](codes/code-general-des-impots-annexe-IV/) |
| [Code minier](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071785/) | 2017-03-02 | — | 129 | [`code-minier`](codes/code-minier/) |
| [Code minier (nouveau)](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000023501962/) | 2026-05-28 | 2027-12-31, 2029-01-01 | 569 | [`code-minier-nouveau`](codes/code-minier-nouveau/) |
| [Code monétaire et financier](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006072026/) | 2026-11-20 | 2027-01-01, 2027-01-11, 2027-05-26, 2027-07-01, 2027-07-10, 2028-01-09, 2028-01-10, 2029-01-01, 2029-07-10, 2222-02-22 | 5210 | [`code-monetaire-et-financier`](codes/code-monetaire-et-financier/) |
| [Code pénal](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070719/) | 2026-07-01 | 2029-01-01 | 1202 | [`code-penal`](codes/code-penal/) |
| [Code pénitentiaire](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000045476241/) | 2026-12-01 | 2027-12-31, 2028-01-01, 2029-01-01 | 1798 | [`code-penitentiaire`](codes/code-penitentiaire/) |
| [Code rural (ancien)](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071366/) | 2013-01-01 | — | 69 | [`code-rural-ancien`](codes/code-rural-ancien/) |
| [Code rural et de la pêche maritime](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006071367/) | 2026-11-19 | 2027-01-01, 2027-09-01, 2027-10-01, 2027-12-31, 2028-01-01, 2029-01-01, 2029-08-18, 2030-01-01, 2222-02-22 | 9719 | [`code-rural-et-de-la-peche-maritime`](codes/code-rural-et-de-la-peche-maritime/) |
| [Code électoral](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006070239/) | 2026-07-01 | 2222-02-22 | 1189 | [`code-electoral`](codes/code-electoral/) |
| [Livre des procédures fiscales](https://www.legifrance.gouv.fr/codes/id/LEGITEXT000006069583/) | 2026-10-01 | 2026-04-12, 2027-01-01, 2029-01-01, 2030-01-01, 2030-07-01 | 811 | [`livre-des-procedures-fiscales`](codes/livre-des-procedures-fiscales/) |
