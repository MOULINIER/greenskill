# Précision sur du code réel (corpus tenu à l'écart)

12 dépôts publics Nuit de l'Info 2018-2026 (37 300 LOC, jamais utilisés pour construire le scanner).
Échantillon stratifié de 60 findings (au plus 5 par règle, graine 20261203), étiqueté par un agent
indépendant (GPT-6.2 Sol) avec consigne de sévérité : verdicts dans [`eval/heldout/labels.toml`](../heldout/labels.toml).

| Verdict | Nombre |
|---|---:|
| Vrai positif (défaut réel à corriger) | 20 |
| Discutable (motif réel, impact faible ou dépendant du contexte) | 23 |
| Faux positif | 17 |

- **Précision stricte : 54,1 %** (VP / (VP + FP)), IC Wilson 95 % [38,4 %, 69,0 %].
- **Motif réellement présent : 71,7 %** (VP + discutables sur 60).

Lecture honnête : sur le dataset (in-distribution) la précision est de 100 % ; sur du code réel elle tombe à
~54 %. L'écart vient surtout du **contexte** que l'analyse statique ne voit pas : 5 FP sur 17 portent sur du
code jamais appelé ou exécuté une seule fois (amorçage, configuration), 3 sur `SELECT *` alors que le schéma
n'a que les colonnes utiles (GS502). Deux FP (GS101 sur `.=` en PHP) correspondent à un cas que notre propre
dataset classe « mythe » : le scanner le signale volontairement en confiance moyenne.

C'est précisément la raison d'être de l'architecture du skill : le scanner **trie** (rapide, déterministe,
gratuit en tokens), le LLM **confirme** en lisant la zone signalée avant de corriger (`SKILL.md` étape 2-4),
et la correction n'est gardée que si l'oracle de comportement est inchangé.

Vrais positifs marquants trouvés dans des projets réels :
- `Augustin-Erceville__Nuit2Info2025` `moduleMaterielMain.php:257` : vignette webcam qui charge un PNG de 2,6 Mo.
- `ythepaut__nuit-info-2019` `display.php:61` : N+1 SQL, une requête par annonce pour récupérer son propriétaire.
- `NerionSoft__nuit-de-l-info` `TutorialHighlight.tsx:46` : relecture de la géométrie et re-rendu toutes les 100 ms.
