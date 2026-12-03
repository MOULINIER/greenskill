# GreenSkill · micro-cas

Campagne 20261203T205939.047122Z. Médianes du noyau en ms. Énergie estimée à ±50 %.
Mémoire peak_commit_mb en Mio. Le drapeau mythe provient du manifeste.

| Cas | N | Bad (ms) | Good (ms) | Accélération | Ratio mémoire | Gain estimé (J) | Checksum | Mythe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| java/GS101-session-csv | 1000 | 2.602 | 0.2423 | 10.74× | 1× | -0.02512 | OK | non |
| java/GS101-session-csv | 3500 | 11.07 | 0.7219 | 15.33× | 1.001× | 0.1469 | OK | non |
| java/GS101-session-csv | 8000 | 63.56 | 1.021 | 62.24× | 1.848× | 1.18 | OK | non |
| java/GS102-licensed-surf-spots | 1000 | 0.3891 | 0.1842 | 2.112× | 0.996× | -0.01014 | OK | non |
| java/GS102-licensed-surf-spots | 12000 | 54.61 | 0.6557 | 83.28× | 0.9959× | 0.6035 | OK | non |
| java/GS102-licensed-surf-spots | 22000 | 199.3 | 0.983 | 202.7× | 0.995× | 2.252 | OK | non |
| java/GS103-exhibit-code-regex | 10000 | 6.982 | 2.389 | 2.923× | 1.008× | 0.3554 | OK | non |
| java/GS103-exhibit-code-regex | 120000 | 24.85 | 8.742 | 2.842× | 1.273× | 0.6916 | OK | non |
| java/GS103-exhibit-code-regex | 300000 | 70.96 | 19.85 | 3.574× | 1.363× | 1.25 | OK | non |
| java/GS108-sensor-voltage-parse | 3000 | 1.796 | 0.4242 | 4.233× | 1.007× | 0.0398 | OK | non |
| java/GS108-sensor-voltage-parse | 35000 | 10.86 | 0.4716 | 23.02× | 1.004× | 0.1927 | OK | non |
| java/GS108-sensor-voltage-parse | 120000 | 37.46 | 1.187 | 31.55× | 1.005× | 0.5144 | OK | non |
| java/GS109-boxed-receipt-total | 150000 | 0.786 | 0.2281 | 3.446× | 1.002× | -0.0129 | OK | non |
| java/GS109-boxed-receipt-total | 1500000 | 7.964 | 0.1845 | 43.17× | 1.001× | 0.107 | OK | non |
| java/GS109-boxed-receipt-total | 4000000 | 10.4 | 0.7796 | 13.34× | 1.002× | 0.1647 | OK | non |
| java/GS110-session-date-formatter | 10000 | 3.522 | 2.357 | 1.494× | 1.008× | 0.2096 | OK | non |
| java/GS110-session-date-formatter | 160000 | 32.23 | 15.53 | 2.075× | 1.006× | 0.4951 | OK | non |
| java/GS110-session-date-formatter | 400000 | 86.62 | 38.06 | 2.276× | 0.72× | 1 | OK | non |
| java/GS115-telemetry-queue | 2500 | 0.5939 | 0.3544 | 1.676× | 0.9997× | -0.01497 | OK | non |
| java/GS115-telemetry-queue | 27000 | 25.29 | 0.4683 | 54× | 1× | 0.3 | OK | non |
| java/GS115-telemetry-queue | 64000 | 135.4 | 0.9773 | 138.5× | 1× | 1.548 | OK | non |
| java/GS302-telemetry-file-buffer | 5000 | 21.29 | 1.988 | 10.7× | 0.9999× | 0.2317 | OK | non |
| java/GS302-telemetry-file-buffer | 35000 | 107.6 | 2.515 | 42.79× | 1× | 1.294 | OK | non |
| java/GS302-telemetry-file-buffer | 120000 | 364.8 | 7.93 | 46× | 0.9981× | 4.269 | OK | non |
