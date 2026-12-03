# Mesure et estimation énergétique

GreenSkill rapporte les durées, les pics mémoire et les compteurs d’activité observés. Le ratio de la médiane de `kernel_ns` décrit le gain dans le noyau. Le ratio de `cpu_ms` décrit le gain pour un lancement complet. Ces deux ratios sont les indicateurs les plus robustes pour le calcul, à condition que l’écart dépasse la variabilité des répétitions. Les joules et les grammes de CO₂e reposent sur un modèle dont on illustre la sensibilité à **±50 %** autour de l’estimation centrale. Cette fourchette indicative peut être dépassée et ne constitue pas un intervalle de confiance.

## Protocole

- `py bench/run.py --lang python --rule 'GS10*' --runs 5` filtre les micro-cas. `--case` accepte aussi le chemin `langage/GSxxx-slug` ou un glob. Les trois filtres sont répétables. Chaque taille utilise cinq paires A/B ou davantage après compilation dans `bench/.build/`. Le harnais conserve les échantillons, la médiane et l’écart interquartile (IQR = Q3 − Q1). Le noyau est chronométré par les programmes du dataset après leur propre échauffement. L’égalité doit tenir pour les checksums de toutes les exécutions d’une taille.
- Un programme vide par runtime donne une référence de démarrage. `cpu_ms` inclut ce démarrage. Pour le modèle des micro-cas, `cpu_ms_adjusted = max(0, cpu_ms − médiane_cpu_vide)`. Les temps de processus agrègent toutes les itérations, y compris celles d’échauffement. Une exécution de micro-cas et un appel de son noyau représentent des unités de travail différentes.
- Sous Windows, le processus est attaché à un Job Object avant sa reprise. Le CPU cumule les temps utilisateur et noyau des processus du Job, descendants compris. `peak_commit_mb` représente le plus grand pic de commit d’un processus du Job, en Mio. Le chronomètre mural inclut la création du processus et son exécution après reprise. Une comptabilité CPU par pas d’environ 15,6 ms a été observée sur la machine de développement pour les lancements courts. Une politique de Job parent qui interdit l’imbrication peut empêcher la collecte. [Documentation Microsoft sur le pic du Job](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information)
- Sous Linux et macOS, un collecteur neuf par exécution isole `getrusage(RUSAGE_CHILDREN)`. Le CPU somme les deltas utilisateur et système des enfants réclamés, y compris le CPU des descendants réclamés par leurs parents. Le collectif des descendants détachés ou non réclamés peut être incomplet. `peak_rss_mb` exprime le pic résident rapporté par l’OS en Mio, avec `peak_commit_mb` à `null`. Comparer les pics sur un système et une méthode de collecte identiques. [Documentation Python de resource](https://docs.python.org/3/library/resource.html) · [Documentation Linux de getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html)
- `py bench/apps.py musee --runs 3` répète un scénario instrumenté. `--src PATH` passe un arbre source alternatif au même scénario pour une validation avant/après. Chaque sortie inclut le checksum, la durée, le CPU du serveur et du client, le pic et les compteurs d’octets, de requêtes SQL et d’HTTP. Comparer les checksums des deux campagnes avant de publier le gain.
- Pour un projet externe, `greenbench.py cmd` alterne les commandes, avec le CPU complet et une comparaison de stdout octet pour octet. Le mode `py` mesure les appels synchrones et leur pic d’allocations suivi par `tracemalloc`, dont l’instrumentation ajoute du temps aux appels. `snapshot` enregistre le SHA-256 de stdout et la commande pour `verify`. Les fichiers de résultats et les traces diffèrent selon le périmètre mesuré.

## Calcul

```text
E_cpu (J)     = CPU (s) × P_core (W)
E_mémoire (J) = durée murale (s) × pic mémoire (Go) × 0,392 W/Go
E_réseau (J)  = (octets entrants + sortants) / 10⁹ × 0,059 kWh/Go × 3 600 000 J/kWh
E_totale (J)  = E_cpu + E_mémoire + E_réseau
GES (gCO₂e)   = E_totale (J) / 3 600 000 × intensité du mix (gCO₂e/kWh)
```

Le pic converti en Go décimaux sert de proxy pour l’occupation moyenne, ce qui tend à majorer ce poste quand l’allocation est brève. Pour les applications, le CPU est la somme `server_cpu_ms + client_cpu_ms`. Un pic à `null` signifie que le scénario ne dispose pas de mesure mémoire et que son estimation couvre le CPU et le réseau. Le modèle applique son coefficient réseau aux volumes déclarés par le scénario pour simuler un transfert déployé. Les scénarios locaux mesurent les octets. L’énergie du transport est une estimation. Les micro-cas et le skill utilisent un terme réseau nul faute de compteur de transfert.

La puissance utilise le TDP nominal du CPU reconnu, réparti entre les cœurs logiques détectés. Pour l’AMD Ryzen 7 5825U du banc, le calcul donne **15 W / 16 = 0,9375 W** par cœur logique. Le nom est lu via WMI/CIM sous Windows, `/proc/cpuinfo` sous Linux ou `sysctl` sous macOS. Pour un modèle inconnu, le repli **2,76 W** représente la différence entre les moyennes à pleine charge et au repos par vCPU d’AWS selon Cloud Carbon Footprint (3,50 − 0,74 W). `--watts-per-core` permet d’indiquer une valeur calibrée pour la machine. [AMD Ryzen 7 5825U](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-7-5825u.html) · [Cloud Carbon Footprint, méthodologie et annexe I](https://www.cloudcarbonfootprint.org/docs/methodology/)

Le coefficient mémoire de **0,392 W/Go** vient de Cloud Carbon Footprint. Le coefficient de **0,059 kWh/Go** vient du poste opérationnel réseau seul de Sustainable Web Design v4. L’utilisation du seul poste réseau évite de réintégrer les coefficients de centre de données et de terminal au CPU déjà comptabilisé. [Cloud Carbon Footprint](https://www.cloudcarbonfootprint.org/docs/methodology/) · [Sustainable Web Design v4](https://sustainablewebdesign.org/estimating-digital-emissions/)

| Mix annuel de production, 2024 | Facteur utilisé (gCO₂e/kWh) | Source |
| --- | ---: | --- |
| France | 21,7 | [RTE, Bilan électrique 2024](https://analysesetdonnees.rte-france.com/bilan-electrique-2024/emissions) |
| UE-27 | 213 | [Ember, Global Electricity Review 2025, p. 94](https://ember-energy.org/app/uploads/2025/04/Report-Global-Electricity-Review-2025.pdf#page=94) |
| Monde | 473 | [Ember, Global Electricity Review 2025](https://ember-energy.org/latest-insights/global-electricity-review-2025/global-electricity-trends/) |

Cette campagne reprend les facteurs 2024 de la [revue de littérature](research/state-of-the-art.md). RTE publie ici l’intensité des émissions directes de la production. Ember présente ses chiffres 2024 sous la notation gCO₂/kWh. Les méthodes de comptabilisation des sources diffèrent. Les facteurs annuels illustrent trois localisations et ne représentent pas un signal électrique horaire. Le modèle couvre la phase d’usage sur les postes retenus. Le TDP n’est pas une lecture instantanée, et la fréquence, le turbo et la charge concurrente font varier la puissance. La fabrication du matériel, le GPU, le disque et les frais généraux du datacenter restent hors du périmètre.

## Extrapolation sous hypothèse

```powershell
py bench/energy.py --gain-j-per-call 0.1 --calls-per-day 100000
```

Pour un gain supposé de 0,1 J par appel et 100 000 appels par jour pendant 365 jours, le modèle projette environ **1,01 kWh/an**, soit **0,022 kgCO₂e/an** en France, **0,22** dans l’UE-27 ou **0,48** dans le monde. Le calcul conserve le signe du gain. Dans le JSON des micro-cas, `energy_saved_j` et `gco2e` représentent les différences `bad − good`. Le champ `gco2e_per_variant` contient les estimations de chaque variante.
