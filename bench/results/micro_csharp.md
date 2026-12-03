# GreenSkill · micro-cas

Campagne 20261203T210450.637187Z. Médianes du noyau en ms. Énergie estimée à ±50 %.
Mémoire peak_commit_mb en Mio. Le drapeau mythe provient du manifeste.

| Cas | N | Bad (ms) | Good (ms) | Accélération | Ratio mémoire | Gain estimé (J) | Checksum | Mythe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| csharp/GS101-rent-receipt-csv | 1000 | 1.181 | 0.076 | 15.53× | 2.014× | 0.01509 | OK | non |
| csharp/GS101-rent-receipt-csv | 4500 | 31.33 | 0.2652 | 118.1× | 2.415× | 0.3118 | OK | non |
| csharp/GS101-rent-receipt-csv | 6500 | 81.94 | 0.3641 | 225.1× | 1.879× | 0.8437 | OK | non |
| csharp/GS102-licensed-surf-spots | 3000 | 0.9625 | 0.0264 | 36.46× | 0.9741× | 0.001155 | OK | non |
| csharp/GS102-licensed-surf-spots | 35000 | 46.91 | 0.1221 | 384.2× | 0.8755× | 0.5289 | OK | non |
| csharp/GS102-licensed-surf-spots | 85000 | 252.8 | 0.2037 | 1241× | 0.651× | 2.44 | OK | non |
| csharp/GS103-exhibit-code-regex | 3000 | 7.253 | 0.3411 | 21.26× | 2.194× | 0.08906 | OK | non |
| csharp/GS103-exhibit-code-regex | 30000 | 103.5 | 2.881 | 35.93× | 2.402× | 1.02 | OK | non |
| csharp/GS103-exhibit-code-regex | 120000 | 132.6 | 13.57 | 9.765× | 2.206× | 1.856 | OK | non |
| csharp/GS106-coolest-sensor-reading | 50000 | 0.2351 | 0.1954 | 1.203× | 0.9974× | 0.01467 | OK | non |
| csharp/GS106-coolest-sensor-reading | 500000 | 1.801 | 1.417 | 1.271× | 1.012× | 5.528e-05 | OK | non |
| csharp/GS106-coolest-sensor-reading | 2000000 | 7.29 | 5.957 | 1.224× | 1.002× | 0.0001839 | OK | non |
| csharp/GS107-calibrated-feed | 10000 | 2.732 | 1.401 | 1.95× | 1.004× | -0.0002082 | OK | non |
| csharp/GS107-calibrated-feed | 500000 | 65.16 | 31.96 | 2.039× | 0.3697× | 0.3194 | OK | non |
| csharp/GS107-calibrated-feed | 2000000 | 269.1 | 134.8 | 1.996× | 0.2402× | 1.273 | OK | non |
| csharp/GS107-telemetry-exists | 10000 | 0.0307 | 0.0001 | 307× | 1.005× | -0.0001414 | OK | non |
| csharp/GS107-telemetry-exists | 500000 | 0.3546 | 0.0001 | 3546× | 1.013× | 0.01459 | OK | non |
| csharp/GS107-telemetry-exists | 2000000 | 1.459 | 0.0001 | 1.459e+04× | 1.002× | 0.01481 | OK | non |
| csharp/GS108-sensor-voltage-parse | 3000 | 4.671 | 0.0553 | 84.46× | 2.045× | 0.05906 | OK | non |
| csharp/GS108-sensor-voltage-parse | 35000 | 52.79 | 0.4564 | 115.7× | 2.302× | 0.5904 | OK | non |
| csharp/GS108-sensor-voltage-parse | 120000 | 140.9 | 1.359 | 103.7× | 2.165× | 1.464 | OK | non |
| csharp/GS109-boxed-session-durations | 100000 | — | — | — | — | — | erreur | non |
| csharp/GS109-boxed-session-durations | 1000000 | 66.78 | 2.312 | 28.89× | 3.348× | 0.4847 | OK | non |
| csharp/GS109-boxed-session-durations | 3000000 | 219.3 | 7.703 | 28.47× | 1.662× | 2.118 | OK | non |
| csharp/GS110-receipt-json-options | 4000 | 5.525 | 2.388 | 2.314× | 1.368× | 0.01553 | OK | non |
| csharp/GS110-receipt-json-options | 40000 | 64.04 | 17.73 | 3.612× | 1.763× | 0.4045 | OK | non |
| csharp/GS110-receipt-json-options | 120000 | 197.9 | 70.89 | 2.792× | 2.3× | 1.498 | OK | non |
| csharp/GS202-receivable-list-capacity | 50000 | 0.2988 | 0.1801 | 1.659× | 1.215× | 0.01472 | OK | non |
| csharp/GS202-receivable-list-capacity | 1000000 | 5.018 | 3.288 | 1.526× | 1.044× | 0.02995 | OK | non |
| csharp/GS202-receivable-list-capacity | 4000000 | 21.34 | 13.77 | 1.55× | 0.9268× | 0.1255 | OK | non |
| csharp/GS203-materialized-surf-rollup | 50000 | 0.2311 | 0.1701 | 1.359× | 1.482× | 0.0002138 | OK | non |
| csharp/GS203-materialized-surf-rollup | 1000000 | 2.83 | 2.05 | 1.381× | 4.4× | 0.03258 | OK | non |
| csharp/GS203-materialized-surf-rollup | 4000000 | 12.34 | 8.271 | 1.492× | 6.907× | 0.1011 | OK | non |
| csharp/GS302-telemetry-file-buffer | 5000 | 20.88 | 1.536 | 13.6× | 0.9048× | 0.191 | OK | non |
| csharp/GS302-telemetry-file-buffer | 35000 | 125.9 | 11.83 | 10.64× | 0.9447× | 1.088 | OK | non |
| csharp/GS302-telemetry-file-buffer | 80000 | 242.6 | 11.97 | 20.27× | 0.938× | 2.234 | OK | non |
| csharp/GS401-batch-surf-spots | 8 | 124.9 | 15.52 | 8.046× | 1.884× | 0.3455 | OK | non |
| csharp/GS401-batch-surf-spots | 40 | 623.3 | 31.49 | 19.8× | 2.005× | 0.8534 | OK | non |
| csharp/GS401-batch-surf-spots | 56 | 872.2 | 46.83 | 18.62× | 1.776× | 1.077 | OK | non |
| csharp/GS404-reuse-http-client | 8 | — | — | — | — | — | erreur | oui |
| csharp/GS404-reuse-http-client | 40 | 621.5 | 622.9 | 0.9978× | 1.481× | 1.181 | OK | oui |
| csharp/GS404-reuse-http-client | 44 | 681.5 | 683.8 | 0.9967× | 1.464× | 1.08 | OK | oui |
| csharp/GS501-lease-receipt-join | 300 | 1.075 | 0.2605 | 4.126× | 1.468× | 0.01503 | OK | non |
| csharp/GS501-lease-receipt-join | 3500 | 10.25 | 2.584 | 3.968× | 2.094× | 0.08944 | OK | non |
| csharp/GS501-lease-receipt-join | 10000 | 31.04 | 7.91 | 3.924× | 1.957× | 0.2368 | OK | non |
| csharp/GS504-batch-receipt-inserts | 15 | — | — | — | — | — | erreur | non |
| csharp/GS504-batch-receipt-inserts | 45 | 246.9 | 14.81 | 16.67× | 1.151× | 0.843 | OK | non |
| csharp/GS504-batch-receipt-inserts | 90 | 515.9 | 14.76 | 34.96× | 1.121× | 1.733 | OK | non |
| csharp/GS511-filter-outstanding-receipts | 4000 | — | — | — | — | — | erreur | non |
| csharp/GS511-filter-outstanding-receipts | 45000 | 48.5 | 7.771 | 6.241× | 1.398× | 0.54 | OK | non |
| csharp/GS511-filter-outstanding-receipts | 90000 | 84.71 | 14.53 | 5.831× | 1.454× | 0.813 | OK | non |
| csharp/GS511-lease-receipt-navigation | 100 | 12.1 | 1.754 | 6.899× | 1.147× | 0.07602 | OK | non |
| csharp/GS511-lease-receipt-navigation | 1300 | 159.1 | 16.67 | 9.543× | 1.099× | 1.514 | OK | non |
| csharp/GS511-lease-receipt-navigation | 3000 | 198.8 | 42 | 4.733× | 1.08× | 2.946 | OK | non |
| csharp/GS511-readonly-receipt-tracking | 4000 | 21.81 | 6.707 | 3.252× | 1.336× | 0.1831 | OK | non |
| csharp/GS511-readonly-receipt-tracking | 45000 | 115 | 48.9 | 2.351× | 1.779× | 1.147 | OK | non |
| csharp/GS511-readonly-receipt-tracking | 70000 | 169.7 | 65.1 | 2.607× | 2.205× | 1.48 | OK | non |

## Erreurs

- csharp/GS109-boxed-session-durations (N=100000) — bad run 1: timed out after 10 s
- csharp/GS404-reuse-http-client (N=8) — bad run 1: timed out after 10 s
- csharp/GS504-batch-receipt-inserts (N=15) — bad run 1: timed out after 10 s
- csharp/GS511-filter-outstanding-receipts (N=4000) — bad run 1: timed out after 10 s
