# Évaluation A/B de Claude Code

Modèle `sonnet`, limite de 40 tours par essai.

| Condition | Mesurés / prévus | Défauts corrigés | Statiques | LLM | Régressions |
|---|---:|---:|---:|---:|---:|
| none | 7/7 | 62.2 % | 60.0 % | 64.2 % | 1/7 |
| green-claude | 6/6 | 59.5 % | 62.5 % | 56.8 % | 1/6 |
| greenskill-v1 | 3/3 | 40.5 % | 55.0 % | 27.3 % | 1/3 |
| greenskill-v1.1 | 6/6 | 60.7 % | 67.5 % | 54.5 % | 1/6 |

## Part moyenne du gain de la solution de référence

| Condition | SQL | HTTP sortant | Octets sortants | CPU serveur | Temps écoulé |
|---|---:|---:|---:|---:|---:|
| none | 84.6 % | 87.8 % | 70.1 % | 97.4 % | 95.4 % |
| green-claude | 81.8 % | 72.3 % | 69.4 % | 106.3 % | 94.8 % |
| greenskill-v1 | 100.6 % | 31.0 % | 34.0 % | 69.0 % | 73.7 % |
| greenskill-v1.1 | 100.8 % | 83.2 % | 27.2 % | 80.0 % | 84.9 % |

Le CPU et le temps écoulé peuvent varier entre deux mesures du même code.

## Consommation moyenne par essai

| Condition | Tokens avec cache | Coût estimé (USD) | Durée CLI (s) | Lignes modifiées |
|---|---:|---:|---:|---:|
| none | 317647 | 0.2442 | 81.3 | 113 |
| green-claude | 455352 | 0.2995 | 91.4 | 351 |
| greenskill-v1 | 496016 | 0.2551 | 85.9 | 76 |
| greenskill-v1.1 | 485857 | 0.2907 | 99.0 | 104 |

## Mesures indisponibles ou essais interrompus

- surf / greenskill-v1 / 20261203T200730.627254Z · scenario_error · e())
  File "C:\Users\mouli\.t3\projects\nuitinfo\dataset\apps\surf\run_scenario.py", line 206, in run
    raise RuntimeError(f"{name}: serveur={metrics[name]}, client={observed}")
RuntimeError: bytes_out: serveur=5060624, client=2190531
- surf / greenskill-v1.1 / 20261203T202259.362727Z · scenario_error · e())
  File "C:\Users\mouli\.t3\projects\nuitinfo\dataset\apps\surf\run_scenario.py", line 206, in run
    raise RuntimeError(f"{name}: serveur={metrics[name]}, client={observed}")
RuntimeError: bytes_out: serveur=5060624, client=2190531


# Détail : explorateur


| Condition | Mesurés / prévus | Défauts corrigés | Statiques | LLM | Régressions |
|---|---:|---:|---:|---:|---:|
| none | 2/2 | 71.4 % | 64.3 % | 78.6 % | 0/2 |
| green-claude | 2/2 | 82.1 % | 78.6 % | 85.7 % | 0/2 |
| greenskill-v1 | 1/1 | 57.1 % | 71.4 % | 42.9 % | 0/1 |
| greenskill-v1.1 | 2/2 | 71.4 % | 71.4 % | 71.4 % | 0/2 |

## Part moyenne du gain de la solution de référence

| Condition | SQL | HTTP sortant | Octets sortants | CPU serveur | Temps écoulé |
|---|---:|---:|---:|---:|---:|
| none | 53.9 % | 98.1 % | 59.7 % | 99.5 % | 98.8 % |
| green-claude | 53.9 % | 100.0 % | 59.7 % | 98.5 % | 100.0 % |
| greenskill-v1 | 103.0 % | 0.0 % | 0.0 % | 79.5 % | 83.2 % |
| greenskill-v1.1 | 103.0 % | 96.3 % | 0.0 % | 96.1 % | 95.7 % |

Le CPU et le temps écoulé peuvent varier entre deux mesures du même code.

## Consommation moyenne par essai

| Condition | Tokens avec cache | Coût estimé (USD) | Durée CLI (s) | Lignes modifiées |
|---|---:|---:|---:|---:|
| none | 335959 | 0.2537 | 77.2 | 96 |
| green-claude | 381681 | 0.2741 | 69.0 | 786 |
| greenskill-v1 | 759306 | 0.2719 | 97.9 | 65 |
| greenskill-v1.1 | 704928 | 0.3083 | 112.1 | 73 |


# Détail : musee


| Condition | Mesurés / prévus | Défauts corrigés | Statiques | LLM | Régressions |
|---|---:|---:|---:|---:|---:|
| none | 2/2 | 39.3 % | 37.5 % | 41.7 % | 1/2 |
| green-claude | 2/2 | 32.1 % | 37.5 % | 25.0 % | 1/2 |
| greenskill-v1 | 1/1 | 64.3 % | 75.0 % | 50.0 % | 0/1 |
| greenskill-v1.1 | 2/2 | 67.9 % | 75.0 % | 58.3 % | 0/2 |

## Part moyenne du gain de la solution de référence

| Condition | SQL | HTTP sortant | Octets sortants | CPU serveur | Temps écoulé |
|---|---:|---:|---:|---:|---:|
| none | 99.8 % | 79.3 % | 69.1 % | 94.0 % | 84.3 % |
| green-claude | 101.5 % | 77.7 % | 72.7 % | 141.9 % | 84.0 % |
| greenskill-v1 | 98.2 % | 62.0 % | 68.1 % | 58.6 % | 64.1 % |
| greenskill-v1.1 | 98.9 % | 69.8 % | 68.1 % | 55.2 % | 68.5 % |

Le CPU et le temps écoulé peuvent varier entre deux mesures du même code.

## Consommation moyenne par essai

| Condition | Tokens avec cache | Coût estimé (USD) | Durée CLI (s) | Lignes modifiées |
|---|---:|---:|---:|---:|
| none | 312902 | 0.2515 | 87.1 | 118 |
| green-claude | 702773 | 0.3603 | 132.4 | 137 |
| greenskill-v1 | 488259 | 0.2531 | 86.2 | 78 |
| greenskill-v1.1 | 449006 | 0.3003 | 92.3 | 111 |


# Détail : surf


| Condition | Mesurés / prévus | Défauts corrigés | Statiques | LLM | Régressions |
|---|---:|---:|---:|---:|---:|
| none | 3/3 | 71.4 % | 80.0 % | 66.7 % | 0/3 |
| green-claude | 2/2 | 64.3 % | 80.0 % | 55.6 % | 0/2 |
| greenskill-v1 | 1/1 | 0.0 % | 0.0 % | 0.0 % | 1/1 |
| greenskill-v1.1 | 2/2 | 42.9 % | 50.0 % | 38.9 % | 1/2 |

## Part moyenne du gain de la solution de référence

| Condition | SQL | HTTP sortant | Octets sortants | CPU serveur | Temps écoulé |
|---|---:|---:|---:|---:|---:|
| none | 100.0 % | 83.7 % | 77.4 % | 97.1 % | 96.7 % |
| green-claude | 99.9 % | 41.8 % | 77.4 % | 96.3 % | 95.0 % |
| greenskill-v1 | — | — | — | — | — |
| greenskill-v1.1 | 99.9 % | 83.7 % | 0.0 % | 97.4 % | 96.2 % |

Le CPU et le temps écoulé peuvent varier entre deux mesures du même code.

## Consommation moyenne par essai

| Condition | Tokens avec cache | Coût estimé (USD) | Durée CLI (s) | Lignes modifiées |
|---|---:|---:|---:|---:|
| none | 308601 | 0.2331 | 80.2 | 121 |
| green-claude | 281601 | 0.2642 | 72.8 | 130 |
| greenskill-v1 | 240483 | 0.2403 | 73.6 | 86 |
| greenskill-v1.1 | 303638 | 0.2634 | 92.4 | 129 |
