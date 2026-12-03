# GreenSkill · micro-cas

Campagne 20261203T224633.904014Z. Médianes du noyau en ms. Énergie estimée à ±50 %.
Mémoire peak_rss_mb en Mio. Le drapeau mythe provient du manifeste.

| Cas | N | Bad (ms) | Good (ms) | Accélération | Ratio mémoire | Gain estimé (J) | Checksum | Mythe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| rust/GS120-catalog-template | 100000 | 6.662 | 0.2523 | 26.41× | 0.9995× | 0.1802 | OK | non |
| rust/GS120-catalog-template | 500000 | 33.44 | 0.6934 | 48.23× | 1.012× | 0.911 | OK | non |
| rust/GS120-catalog-template | 1000000 | 69.23 | 1.432 | 48.34× | 0.9938× | 2.02 | OK | non |
| rust/GS121-session-csv | 40000 | 4.038 | 2.195 | 1.84× | 0.9966× | 0.04865 | OK | non |
| rust/GS121-session-csv | 200000 | 20.32 | 10.75 | 1.89× | 1.002× | 0.2575 | OK | non |
| rust/GS121-session-csv | 800000 | 78.28 | 45.49 | 1.721× | 1× | 0.8643 | OK | non |
| rust/GS122-calibration-lookup | 200000 | 1.685 | 0.05022 | 33.56× | 1.006× | 0.04508 | OK | non |
| rust/GS122-calibration-lookup | 1000000 | 8.633 | 0.2983 | 28.93× | 1.007× | 0.233 | OK | non |
| rust/GS122-calibration-lookup | 4000000 | 33.99 | 1.515 | 22.44× | 0.9917× | 0.9011 | OK | non |
| rust/GS123-exclusive-tally | 200000 | 2.03 | 0.08584 | 23.65× | 0.9957× | 0.0592 | OK | non |
| rust/GS123-exclusive-tally | 1000000 | 10.2 | 0.347 | 29.39× | 0.9991× | 0.2786 | OK | non |
| rust/GS123-exclusive-tally | 4000000 | 40.78 | 1.575 | 25.9× | 0.9987× | 1.091 | OK | non |
