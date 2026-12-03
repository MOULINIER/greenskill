"""greenscan — deterministic, dependency-free eco-design static scanner (GreenSkill).

The package is organised as follows:

* :mod:`greenscan.model`   – :class:`Finding` dataclass, severity / confidence scales, fingerprints.
* :mod:`greenscan.meta`    – rule metadata loaded from ``rules.json`` (tolerant to missing keys).
* :mod:`greenscan.texts`   – French messages and language-specific fix recipes.
* :mod:`greenscan.lang`    – file discovery, language detection, ``<script>`` extraction.
* :mod:`greenscan.lexer`   – comment/string masking + block tree for brace languages.
* :mod:`greenscan.pyctx`   – ``ast`` based context for Python.
* :mod:`greenscan.registry`– detector registry (rule × language matrix).
* :mod:`greenscan.rules`   – detectors, one module per category.
* :mod:`greenscan.engine`  – orchestration, suppression comments, filtering.
* :mod:`greenscan.score`   – debt score and A–G grade.
* :mod:`greenscan.output`  – text / brief / json / sarif / md renderers.
* :mod:`greenscan.cli`     – command line interface (see ``docs/contracts.md`` §6).
"""

VERSION = "1.0.0"
TOOL = "greenscan"
