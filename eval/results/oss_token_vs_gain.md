# Coût en tokens contre gain obtenu

Deux mesures, avec leurs limites. Sources des facteurs d'énergie en bas de page.

## 1. Projet open source réel : `Middl-War-s/musee-2046`

Projet public de la Nuit de l'Info 2026 (sujet national « musée 2046 », React/TypeScript), commit
`f4e7c1fd2951ef068d5d957bc61fd0e53bacc640`, jamais utilisé pour écrire le skill (corpus tenu à l'écart).
Un essai : Claude Sonnet en mode headless, skill GreenSkill v1.1 (tag `greenskill-v1.1`), invoqué par
`/greenskill-analyser Réduis la consommation de ressources de ce projet…`, sur une copie du dépôt.
Fichiers : [`oss_musee2046/`](oss_musee2046) (diff, rapport du skill, jetons).

| Coût | Valeur |
|---|---:|
| Appels au modèle | 8 |
| Tokens | 178 240, dont 158 197 lus en cache, 17 486 écrits en cache, 2 545 générés |
| Coût API estimé | 0,11 $ |
| Durée | 44 s |

| Résultat | Valeur |
|---|---|
| Détecté | 14 findings scanner : recherches linéaires dans une boucle, animations CSS coûteuses, 3 images de 356 à 651 Ko, un listener clavier |
| Corrigé | les 3 recherches linéaires (`.includes()` → `Set`), 6 lignes |
| Écarté avec justification | listener : faux positif ; animations : ponctuelles, `prefers-reduced-motion` déjà respecté ; images : déjà en WebP, les réduire change le rendu, proposé au propriétaire |
| Score greenscan | C 63,1 → C 69,7 |
| Gain mesuré | aucun : les listes font quelques dizaines d'éléments ; le skill l'a dit lui-même (« gain réel : faible, non mesuré ») |

Lecture : sur un petit front déjà correct, le skill dépense peu (8 appels, 0,11 $), ne prétend pas à un
gain et refuse les changements visibles. Cet essai ne se rentabilise pas en énergie. C'est le cas où il faut
**ne pas** lancer d'optimisation par LLM, et le rapport du skill permet de le voir.

## 2. Banc d'essai à défauts semés : Musée (Node/Express/SQLite)

Moyenne des 2 essais GreenSkill v1.1 de l'A/B ([`llm_ab.md`](llm_ab.md)). Le scénario rejoue 50 visites.

| | Sonnet seul | GreenSkill v1.1 |
|---|---:|---:|
| Appels au modèle | 15 | 30 |
| Tokens (avec cache) | 312 902 | 449 006 |
| Tokens générés | 9 409 | 11 573 |
| Coût API estimé | 0,25 $ | 0,30 $ |
| Défauts semés corrigés | 39 % | 68 % |
| Régressions | 1/2 | 0/2 |
| Part du gain SQL de la référence récupérée | 99,8 % | 98,9 % |
| Part du gain en octets récupérée (référence : 129 Mo → 6,6 Mo) | 69,1 % | 68,1 % |

Sur ce scénario, GreenSkill v1.1 économise environ 83 Mo de réponses HTTP pour 50 visites (68,1 % de 122,4 Mo),
soit ≈ 1,7 Mo par visite, et environ 30 600 requêtes SQL. Sonnet seul obtient un gain réseau comparable avec
moins de tokens, mais casse le parcours une fois sur deux.

## 3. Point d'équilibre énergétique (ordre de grandeur)

Énergie de l'inférence d'un essai, bornes publiées :
- par appel : 0,24 Wh (médiane d'un prompt texte Gemini, infrastructure comprise, Elsworth et al. 2025)
  à 4,3 Wh (médiane pour des requêtes longues, test-time scaling, arXiv 2509.20241) ;
- par token généré : 0,0001 à 0,002 Wh (Epoch AI 2025, cité par arXiv 2603.06630).

On retient l'enveloppe la plus large des deux méthodes. Aucune donnée n'est publiée pour Claude.

Énergie du transfert réseau évité : 0,017 kWh/Go (modèle marginal Scope3 / Carbon Trust) à 0,06 kWh/Go
(Aslan et al. 2018, données 2015 ; Traficom 2021 : 0,05 kWh/Go en fixe). Mytton et al. 2024 rappellent qu'un
facteur kWh/Go est une approximation fragile. Le CPU serveur et la base de données économisés ne sont pas comptés
(hypothèse prudente).

| | musee-2046 (open source) | Musée (banc d'essai), GreenSkill v1.1 |
|---|---:|---:|
| Énergie de l'inférence | 0,25 à 35 Wh | 1,2 à 130 Wh |
| Énergie réseau économisée par visite | ≈ 0 | 0,03 à 0,10 Wh |
| Visites pour rembourser l'essai | jamais | ≈ 10 à 5 000 |

Formule : visites = E_inférence / (octets économisés par visite × kWh/Go). Les bornes se combinent au pire et
au mieux ; l'écart (×400) reflète l'incertitude réelle des sources, pas une imprécision de mesure.

Conclusion : un passage du skill coûte de l'ordre de 0,1 à 0,3 $ et de 1 à 100 Wh. Il est rentable dès
quelques milliers de visites quand il corrige du réseau ou de la base de données sur un chemin chaud. Il ne
l'est jamais sur un front déjà sobre : le scanner déterministe (gratuit en tokens) permet de le savoir avant
d'appeler le LLM.

Limites : un seul essai sur projet open source réel ; un projet tenu à l'écart mais déjà vu par les auteurs lors
de l'étiquetage du scanner ; campagne multi-projets préparée mais non lancée faute de temps
([`eval/llm_ab/run_oss.py`](../llm_ab/run_oss.py)).

## Sources

- Elsworth et al., *Measuring the environmental impact of delivering AI at Google Scale*, 2025 : <https://arxiv.org/abs/2508.15734>
- *Energy Use of AI Inference: Efficiency Pathways and Test-Time Compute*, 2025 : <https://arxiv.org/abs/2509.20241>
- Epoch AI 2025, cité dans <https://arxiv.org/abs/2603.06630>
- Scope3, méthodologie transfert de données : <https://methodology.scope3.com/data_transfer>
- Aslan et al., *Electricity Intensity of Internet Data Transmission*, 2018 : <https://ideas.repec.org/a/bla/inecol/v22y2018i4p785-798.html>
- Traficom 2021 : <https://traficom.fi/en/news/first-study-energy-consumption-communications-networks>
- Mytton, Lundén, Malmodin 2024 : <https://ideas.repec.org/a/bla/inecol/v28y2024i4p996-1008.html>
