# Journal des décisions (append-only)

- 2026-12-03 - Plan v1 revu par un advisor Opus. Adopté : éval non circulaire (corpus réel NDI), validateur
  dataset, applis instrumentées (requêtes SQL/HTTP/octets), Job Objects Windows, un seul skill
  (`greenskill-analyser`, mesure intégrée), scanner stdlib-only, ajout GS205/407/408/509/510/511/611/612,
  C# + EF Core comme vitrine sponsor (NuGet vérifié OK), Rust retiré des cas exécutables.
- 2026-12-03 - Ajout du champ `myth` : un anti-pattern « classique » non mesurable sur un runtime moderne est
  conservé et documenté (chiffres honnêtes > dogme).
- 2026-12-03 - WS-A: CLI frozen. `py .claude/skills/greenskill-analyser/scripts/greenscan.py [PATHS…] --format text|brief|json|sarif|md [-o FILE] [--top N] [--rules GS101,GS5*] [--exclude GLOB]… [--min-confidence low|medium|high] [--changed [REF]] [--baseline old.json] [--fail-on SEV] [--explain GSxxx] [--explain-score] [--list-rules [--format json]] [--hook] [--no-color]`. Exit 0 OK / 1 fail-on reached / 2 usage error. `brief` line format: `path:line RULE sev conf | message | fix` grouped under `## path` headers. `--changed src/` (existing path) is treated as a path with REF=HEAD. `--list-rules --format json` → `{"GS101": ["csharp","go",…]}`. JSON = contracts §2; with `--baseline` an extra top-level `"baseline": {"new": n, "fixed": m, "unchanged": k, "score_delta": x}`. Findings `context` = `{function, loop_line, loop_depth, in_handler}`. Assets (GS611) use language `asset`; `.env`/appsettings*.json/application*.properties/package.json use language `config`.
- 2026-12-03 - État de l'art livré (docs/research/state-of-the-art.md). Concurrent direct green-claude (INR) :
  regex grep/awk, ni correction, ni mesure, ni dataset, ni SARIF. Référence méthodo : DR. GREENS (arXiv 2026,
  Python seul, 258 réparations mesurées). Décision : la KB mappe chaque règle sur les linters existants
  (`refs.linters`) pour montrer l'interopérabilité plutôt que la réinvention.
- 2026-12-03 21:15 - Limite d'usage atteinte : scanner figé à l'état de l'agent (P=100 %, R=91,2 %, 0/45 pièges),
  A/B réduit à 1 répétition (3 applis × 3 conditions) pour tenir 22h30. Validation externe ajoutée sur les
  fichiers pièges de skill-nr (INR) : 8/11 écarts « ressources », 0 FP.
- 2026-12-03 : Identifiants `GS112` et `GS608` absents du catalogue. Vérification dans l'historique Git
  (`git log -S GS112`, `git log -S GS608`) : ces deux numéros n'ont jamais été attribués depuis la table
  initiale des contrats (`d5d6d98`, `docs/contracts.md`), qui passe directement de `GS111` à `GS113` et de
  `GS607` à `GS609`. Conformément à la règle de stabilité des identifiants (jamais renuméroter), `GS112` et
  `GS608` sont traités comme des identifiants retirés/réservés et ne doivent pas être réutilisés.
