#!/usr/bin/env python3
"""greenscan - GreenSkill eco-design static scanner (entry point, stdlib only).

Usage: py greenscan.py [PATHS…] --format text|brief|json|sarif|md  (see ``--help``).
"""
from __future__ import annotations

import os
import sys

if sys.version_info < (3, 10):  # pragma: no cover
    sys.stderr.write("greenscan requires Python >= 3.10\n")
    sys.exit(2)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from greenscan.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
