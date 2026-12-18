"""Check that the version in pyproject.toml matches the README and CHANGELOG."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import tomllib

root = Path(__file__).resolve().parent.parent
version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]

readme = (root / "README.md").read_text()
if f"Version {version}" not in readme:
    print(f"README missing 'Version {version}'")
    sys.exit(1)

changelog = (root / "CHANGELOG.md").read_text()
if f"[{version}]" not in changelog:
    print(f"CHANGELOG missing '[{version}]'")
    sys.exit(1)

print(f"Version {version} is consistent.")
