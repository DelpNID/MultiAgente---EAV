# tests/test_smoke_baseline.py
"""Smoke baseline: generates 3 deliverables from SAIPEM project and locks normalized SHAs.

These SHAs are computed over the *content* of each Office document (zip members),
with timestamp tags stripped from `docProps/core.xml` so the baseline is stable
across runs. This baseline locks builder behavior so the upcoming refactor of
generate-entregaveis.py cannot silently change deliverable content.

Note: a raw `sha256(file_bytes)` is non-deterministic because python-docx,
openpyxl, and python-pptx each write `<dcterms:created>`/`<dcterms:modified>`
into `docProps/core.xml` at save time using `datetime.now()` from inside the
library code. Patching the script's `datetime` module wouldn't help even if
it ran in-process: the timestamps are emitted from the libraries themselves.
The fix is to hash a normalized representation of the zip contents.
"""
import hashlib
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "generate-entregaveis.py"

EXPECTED_FILES = {
    "RTC-resumo-tecnico-comercial.docx",
    "VD-002-analise-critica-orcamento.xlsx",
    "reuniao-fechamento.pptx",
}

# v0.6.0+: 4 entregaveis (3 baseline + relatorio-interativo.html).
EXPECTED_FILES_V060 = {
    "RTC-resumo-tecnico-comercial.docx",
    "VD-002-analise-critica-orcamento.xlsx",
    "reuniao-fechamento.pptx",
    "relatorio-interativo.html",
}

EXPECTED_SIZES_V060 = {
    "RTC-resumo-tecnico-comercial.docx": (50_000, 250_000),
    "VD-002-analise-critica-orcamento.xlsx": (50_000, 300_000),
    "reuniao-fechamento.pptx": (40_000, 250_000),
    # ~4.6 MB realista com Mermaid full inlineado (3.3 MB do Mermaid 10.9.0)
    "relatorio-interativo.html": (500_000, 5_500_000),
}

# Strip ephemeral tags from docProps/core.xml so the hash is content-stable.
_TIMESTAMP_TAGS = re.compile(
    rb"<(dcterms:created|dcterms:modified|cp:lastModifiedBy)\b[^>]*>.*?</\1>",
    re.DOTALL,
)


def _sha256_raw(path: Path) -> str:
    """Raw byte hash — non-deterministic; kept only for debugging."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _normalize_zip_bytes(zip_bytes: bytes) -> bytes:
    """Return a canonical byte representation of a zip's contents, stripping
    ephemeral timestamps from `core.xml` and recursing into nested Office zips
    (e.g. `ppt/embeddings/Microsoft_Excel_Sheet1.xlsx` inside a .pptx).
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for name in sorted(z.namelist()):
            data = z.read(name)
            if name.endswith("core.xml"):
                data = _TIMESTAMP_TAGS.sub(b"", data)
            elif name.lower().endswith((".xlsx", ".docx", ".pptx")):
                # Nested Office document — normalize recursively.
                data = _normalize_zip_bytes(data)
            buf.write(name.encode("utf-8"))
            buf.write(b"\0")
            buf.write(data)
            buf.write(b"\0")
    return buf.getvalue()


def _sha256_normalized(path: Path) -> str:
    """Deterministic content hash of an Office (.docx/.xlsx/.pptx) zip file.

    Strips ephemeral timestamp tags from `docProps/core.xml` at every nesting
    level (PPTX may embed an XLSX as a chart, and that nested XLSX also has
    its own timestamps).
    """
    return hashlib.sha256(_normalize_zip_bytes(path.read_bytes())).hexdigest()


def _run_generator(saipem_project_dir: Path, out_dir: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--project-dir",
            str(saipem_project_dir),
            "--output-dir",
            str(out_dir),
            "--analista",
            "Test Baseline",
        ],
        capture_output=True,
        text=True,
    )


def test_smoke_saipem_generates_three_files(tmp_path, saipem_project_dir):
    """Locks normalized-content SHA baseline so the upcoming refactor cannot silently
    change builder behavior. Hashes are computed over zip-content-with-timestamps-stripped,
    not raw bytes.
    """
    out = tmp_path / "entregaveis"
    out.mkdir()
    result = _run_generator(saipem_project_dir, out)
    assert result.returncode == 0, f"stderr: {result.stderr}\nstdout: {result.stdout}"
    produced = {p.name for p in out.iterdir() if p.is_file()}
    assert EXPECTED_FILES.issubset(produced), f"missing: {EXPECTED_FILES - produced}"

    # Locked normalized-content SHAs captured on 2026-05-25 against
    # generate-entregaveis.py v0.5.2. If a refactor changes any of these,
    # either the change is unintended (revert) or the refactor is intentional
    # (update the value and document the diff in the commit/PR).
    BASELINE_SHAS = {
        "RTC-resumo-tecnico-comercial.docx":     "65f4d5b197e4a8c0b3e14c016390aa2078f57285d9b922b8f8ab008c1afe6b78",
        "VD-002-analise-critica-orcamento.xlsx": "0d908ab18f34605ac7e9ba6008cd4da49fd17439e9680a26dd3a31160cb4517e",
        "reuniao-fechamento.pptx":               "3a9fd3e0f61f794180b27fc9df53434fd13400f378a7f917220573c9a976252f",
    }
    for fname, expected_sha in BASELINE_SHAS.items():
        actual = _sha256_normalized(out / fname)
        print(f"BASELINE_SHA_NORMALIZED  {fname}  {actual}")
        assert actual == expected_sha, (
            f"{fname} normalized-SHA mismatch — refactor would have broken behavior.\n"
            f"  expected: {expected_sha}\n  actual:   {actual}"
        )


def test_smoke_saipem_generates_four_files(tmp_path, saipem_project_dir):
    """v0.6.0+: 4 entregaveis (3 baseline + relatorio-interativo.html).

    Valida que o entrypoint Modo 4 full gera os 4 arquivos no diretorio de output
    e que cada um esta dentro do range de tamanho esperado. NAO faz hash-locking
    do HTML porque ele eh determinist mas contem o vendor manifest_timestamp e
    o generated_at — refactor desses campos quebraria SHA sem mudar comportamento.
    Size range eh anti-silent-failure suficiente para o 4o entregavel.
    """
    out = tmp_path / "entregaveis"
    out.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--project-dir",
            str(saipem_project_dir),
            "--output-dir",
            str(out),
            "--analista",
            "Test E2",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, (
        f"exit code {result.returncode}\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )

    produced = {p.name for p in out.iterdir() if p.is_file()}
    missing = EXPECTED_FILES_V060 - produced
    assert not missing, f"missing files: {missing}\nproduced: {produced}"

    for fname, (min_size, max_size) in EXPECTED_SIZES_V060.items():
        size = (out / fname).stat().st_size
        assert min_size <= size <= max_size, (
            f"{fname} size {size:,} bytes out of range [{min_size:,}, {max_size:,}]"
        )
