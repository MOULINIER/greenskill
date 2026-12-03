# Validation externe : fichiers pièges de `skill-nr` (INR)

Corpus : `verification/exemple-a-corriger.{html,sql}` du dépôt
<https://github.com/Institut-du-Numerique-Responsable/skill-nr> (commit `fcec0c7`), 18 écarts plantés
par l'INR. Aucun de ces fichiers n'a servi à construire greenscan (corpus jamais vu).

Commande : `py .claude/skills/greenskill-analyser/scripts/greenscan.py --format brief exemple-a-corriger.html exemple-a-corriger.sql`
→ 9 findings en 111 ms, **9 vrais positifs, 0 faux positif**.

| # | Écart attendu (INR) | Périmètre | greenscan |
|---|---|---|---|
| 1 | Image sans `alt` | accessibilité | hors périmètre |
| 2 | Image sans lazy/dimensions/format moderne | ressources | ✅ GS601 (l.17) |
| 3 | Image 4000×3000 redimensionnée côté client | ressources | ◐ même image signalée par GS601, motif du surdimensionnement non nommé |
| 4 | Vidéo autoplay + boucle | ressources | ✅ GS603 (l.19) |
| 5 | Iframe YouTube sans façade | ressources | ✅ GS603 (l.21) |
| 6 | Tableau simulé en `div` | accessibilité | hors périmètre |
| 7 | Framework CSS complet + police multi-graisses | ressources | ✅ GS612 (l.9) |
| 8 | `div` cliquable | accessibilité | hors périmètre |
| 9 | Champ sans `label` | accessibilité | hors périmètre |
| 10 | Contraste insuffisant | accessibilité | hors périmètre |
| 11 | jQuery + lodash là où le natif suffit | ressources | ❌ non détecté |
| 12 | Polling toutes les 3 s | ressources | ✅ GS702 (l.39) |
| 13 | Pas de balises sémantiques | accessibilité | hors périmètre |
| 14 | `SELECT *` sur jointure à 3 tables | ressources | ✅ GS502 (l.6) |
| 15 | Pas de pagination | ressources | ✅ GS505 (l.6) |
| 16 | Prédicats non sargables | ressources | ✅ GS506 ×2 (l.10, l.11) |
| 17 | Table de logs sans rétention | ressources | ❌ non détecté |
| 18 | Collecte IP/user-agent | RGPD | hors périmètre |

**Bilan sur les 11 écarts liés à la consommation de ressources : 8/11 détectés (9/11 en comptant l'écart 3),
précision 100 %.** Référence publiée par l'INR pour son pré-filtre grep : 12/18 sur l'ensemble, accessibilité
et RGPD compris (barème différent : greenskill ne vise que la surconsommation de ressources).

Les deux manques (#11 bibliothèques remplaçables par le natif, #17 rétention) relèvent de la check-list LLM
du skill (`references/llm-checklist.md`), pas du scanner déterministe.
