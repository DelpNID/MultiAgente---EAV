#!/usr/bin/env python
"""
sync-mirror.py — Sincroniza eav-piloto/ -> equipe-engenharia_aplicacoes_vendas/verticals/eav/

Uso (Windows):
    python scripts/sync-mirror.py

Espelha os artefatos de codigo (scripts/, tests/) e os documentos canonicos do bundle
(prompts/modo4-entregaveis-full.md, CLAUDE.md, VERSION.md). Mantem a copia em
`verticals/eav/` byte-identica com a fonte autoritativa em `eav-piloto/`, excluindo
`__pycache__/` e `*.pyc`.

Bundle nao eh git — sem commits. Idempotente: rodar varias vezes nao quebra nada.
"""

import shutil
from pathlib import Path

SRC = Path(r"C:\dev\My_Second_Brain\70-IA-Tools\Agentes\eav-piloto")
DST = Path(r"C:\dev\My_Second_Brain\70-IA-Tools\Agentes\equipe-engenharia_aplicacoes_vendas\verticals\eav")


def replace_tree(src_dir: Path, dst_dir: Path) -> None:
    """Replace dst_dir with a fresh copy of src_dir, ignoring pycache and .pyc."""
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(
        src_dir,
        dst_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )


def main() -> int:
    if not SRC.exists():
        print(f"[ERROR] source dir nao existe: {SRC}")
        return 1
    if not DST.exists():
        print(f"[ERROR] destination root nao existe: {DST}")
        return 1

    # 1. Replace scripts/ entirely
    print(f"[INFO] Sync scripts/  ({SRC / 'scripts'} -> {DST / 'scripts'})")
    replace_tree(SRC / "scripts", DST / "scripts")

    # 2. Replace tests/ entirely
    print(f"[INFO] Sync tests/    ({SRC / 'tests'} -> {DST / 'tests'})")
    replace_tree(SRC / "tests", DST / "tests")

    # 3. Copy individual files
    individual_files = [
        "prompts/modo4-entregaveis-full.md",
        "CLAUDE.md",
        "VERSION.md",
        "docs/manual-visual-checklist-v0.6.0.md",
        "docs/manual-visual-checklist-v0.7.0.md",
        "outputs/v0.6.0-release-stamp.md",
        "outputs/v0.7.0-release-stamp.md",
    ]
    for rel in individual_files:
        src = SRC / rel
        if not src.exists():
            print(f"[WARN] skip (missing) {rel}")
            continue
        dst = DST / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"[INFO] Sync file     {rel}")

    print("[OK] Mirror sync done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
