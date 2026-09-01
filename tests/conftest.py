# tests/conftest.py
"""Shared fixtures for the eav-piloto test suite.

Note on determinism:
    The plan originally specified a `frozen_datetime` fixture that patched
    `datetime.datetime` via pytest-mock. That approach does not work here
    because the script under test runs in a `subprocess.run(...)` — patches
    applied in the test process do not reach the child interpreter. Even if
    they did, the dominant source of non-determinism is python-docx /
    openpyxl / python-pptx writing `<dcterms:created>` and `<dcterms:modified>`
    into `docProps/core.xml` from inside the library code, not the script's
    own `datetime.now()` call (which is used once, formatted as `%Y-%m-%d`,
    and stable for a given day).

    The actual fix is in `test_smoke_baseline._sha256_normalized`: it hashes
    a canonical zip-content representation with timestamp tags stripped at
    every nesting level (PPTX embeds an XLSX as a chart and that nested
    XLSX has its own timestamps too).
"""
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SAIPEM_PROJECT = REPO_ROOT / "projetos" / "P-saipem-lapa-sw-flets-ilt"

# Make scripts/ importable from tests (for future in-process tests).
sys.path.insert(0, str(REPO_ROOT / "scripts"))


@pytest.fixture
def saipem_project_dir() -> Path:
    assert SAIPEM_PROJECT.exists(), f"SAIPEM project missing at {SAIPEM_PROJECT}"
    return SAIPEM_PROJECT
