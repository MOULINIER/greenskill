# GreenSkill · micro-cas

Campagne 20261203T190736.153448Z. Médianes du noyau en ms. Énergie estimée à ±50 %.
Mémoire peak_commit_mb en Mio. Le drapeau mythe provient du manifeste.

| Cas | N | Bad (ms) | Good (ms) | Accélération | Ratio mémoire | Gain estimé (J) | Checksum | Mythe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| csharp/GS106-coolest-sensor-reading | 50000 | 0.5952 | 0.439 | 1.356× | 1.023× | 0.0003874 | OK | non |
| csharp/GS106-coolest-sensor-reading | 500000 | 5.843 | 3.683 | 1.586× | 1.004× | -0.01417 | OK | non |
| csharp/GS106-coolest-sensor-reading | 2000000 | 20.85 | 13.2 | 1.58× | 1.004× | 0.06133 | OK | non |
| go/GS101-gallery-html | 15000 | 308.1 | 118.9 | 2.591× | 1.214× | 0.6819 | OK | non |
| go/GS101-gallery-html | 45000 | - | - | - | - | - | erreur | non |
| go/GS101-gallery-html | 55000 | 254.7 | 123.3 | 2.066× | 1.231× | 1.71 | OK | non |
| java/GS102-licensed-surf-spots | 1000 | 0.8754 | 0.4252 | 2.059× | 0.9953× | -0.05245 | OK | non |
| java/GS102-licensed-surf-spots | 12000 | 120.7 | 1.448 | 83.37× | 0.995× | 1.261 | OK | non |
| java/GS102-licensed-surf-spots | 22000 | 482.5 | 2.157 | 223.7× | 0.9951× | 4.921 | OK | non |
| javascript/GS101-catalog-concat | 40000 | 1.85 | 1.066 | 1.735× | 1.274× | 0.02957 | OK | non |
| javascript/GS101-catalog-concat | 160000 | 5.835 | 3.993 | 1.461× | 1.421× | 0.005703 | OK | non |
| javascript/GS101-catalog-concat | 320000 | 12.55 | 8.632 | 1.454× | 1.265× | 0.008025 | OK | non |
| python/GS111-route-count | 30 | 14.81 | 0.0796 | 186× | 1.013× | 0.1031 | OK | non |
| python/GS111-route-count | 240 | 126.5 | 0.1437 | 880.6× | 1.015× | 1.044 | OK | non |
| python/GS111-route-count | 450 | 237.6 | 0.2055 | 1156× | 1.02× | 2.014 | OK | non |
| typescript/GS102-reef-membership | 3000 | 18.53 | 0.553 | 33.5× | 0.9972× | 0.15 | OK | non |
| typescript/GS102-reef-membership | 6500 | 57.4 | 1.365 | 42.05× | 0.9452× | 0.5358 | OK | non |
| typescript/GS102-reef-membership | 11000 | 172.1 | 1.885 | 91.33× | 0.9288× | 1.459 | OK | non |

## Erreurs

- go/GS101-gallery-html (N=45000) - bad run 1: timed out after 10 s
