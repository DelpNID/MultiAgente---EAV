#!/usr/bin/env python
"""
Modo 4 full — Gerador de entregaveis profissionais (Sub-projeto 1.5)

v0.6.0 (2026-05-25): Refactor arquitetural — script monolitico (~4000 LOC) decomposto
em entrypoint slim + 4 modulos `scripts/builders/`:
  - builders/_shared.py        — ProjectData + paleta DELP + helpers docx + loaders state.json
  - builders/rtc_builder.py    — RTCBuilder (RTC-resumo-tecnico-comercial.docx)
  - builders/vd002_builder.py  — VD002Builder (VD-002-analise-critica-orcamento.xlsx)
  - builders/slides_builder.py — SlidesBuilder (reuniao-fechamento.pptx)

v0.4.0 (2026-05-24): Reescrita arquitetural — state.json como single-source-of-truth.
  - load_project() agora le exclusivamente analises/modo*/state.json
  - 9 funcoes extract_*(body) ficaram dead code (removidas em v0.6.0)
  - Anti-silent-failure gate no topo: aborta se proposal_type_confidence==0.0 OU items_total==0 com bloqueantes presentes
  - Tolerancia v0.1/v0.2 schema: campos v0.2 ausentes -> fallback documentado + WARN

Le os outputs Modo 1+2+3 de um projeto e gera 3 entregaveis production-grade:

    - RTC-resumo-tecnico-comercial.docx    (~15 paginas, paleta DELP #C00000)
    - VD-002-analise-critica-orcamento.xlsx (13 abas com conditional formatting)
    - reuniao-fechamento.pptx               (11 slides 16:9 executivos)

Uso:
    python generate-entregaveis.py \\
        --project-dir <path-para-projetos/slug> \\
        --output-dir  <path-para-entregaveis>

Dependencias: python-docx, openpyxl, python-pptx, pyyaml
    pip install python-docx openpyxl python-pptx pyyaml
"""

import argparse
import sys
from pathlib import Path

# Make scripts/builders/ importable when running this script directly.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from builders._shared import load_project, fmt_brl, fmt_pct
from builders.rtc_builder import RTCBuilder
from builders.vd002_builder import VD002Builder
from builders.slides_builder import SlidesBuilder
from builders.html_builder import HTMLBuilder

VENDOR_DIR = Path(__file__).resolve().parent / "assets" / "vendor"


# =========================================================================
# MAIN
# =========================================================================

def main():
    parser = argparse.ArgumentParser(description="Gerador de entregaveis Modo 4 full (DELP EAV)")
    parser.add_argument("--project-dir", required=True, help="Caminho para projetos/<slug>/ contendo analises/modo1/2/3/")
    parser.add_argument("--output-dir", required=True, help="Diretorio onde gravar os 3 entregaveis")
    parser.add_argument("--analista", default="", help="Nome do analista PTC para o documento")
    args = parser.parse_args()

    project_dir = Path(args.project_dir).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not project_dir.exists():
        print(f"[ERROR] project-dir nao existe: {project_dir}")
        return 1

    print(f"[INFO] Carregando outputs Modo 1+2+3 de {project_dir}")
    pd = load_project(project_dir)
    if args.analista:
        pd.analista_ptc = args.analista

    print(f"[INFO] Projeto: {pd.slug}")
    print(f"[INFO] Tipo: {pd.proposal_type}/{pd.product_type} (conf {pd.proposal_type_confidence:.2f}/{pd.product_type_confidence:.2f})")
    print(f"[INFO] Docs: {pd.docs_total} total, {pd.docs_recebidos} recebidos")
    print(f"[INFO] Items MASTERPLAN: {pd.masterplan_items_total}")
    print(f"[INFO] Flags: {pd.flags_bloqueantes}B / {pd.flags_relevantes}R / {pd.flags_observacoes}O")
    print(f"[INFO] Contingencia: {fmt_brl(pd.contingencia_valor_brl)} ({fmt_pct(pd.contingencia_percentual)})")
    print(f"[INFO] Recomendacao: {pd.recomendacao_geral}")

    # === RTC.docx ===
    print(f"[INFO] Gerando RTC.docx ...")
    rtc_doc = RTCBuilder(pd).build()
    rtc_path = output_dir / "RTC-resumo-tecnico-comercial.docx"
    rtc_doc.save(rtc_path)
    print(f"[OK] RTC: {rtc_path}")

    # === VD-002.xlsx ===
    print(f"[INFO] Gerando VD-002.xlsx ...")
    vd_wb = VD002Builder(pd).build()
    vd_path = output_dir / "VD-002-analise-critica-orcamento.xlsx"
    vd_wb.save(vd_path)
    print(f"[OK] VD-002: {vd_path}")

    # === Slides.pptx ===
    print(f"[INFO] Gerando reuniao-fechamento.pptx ...")
    slides = SlidesBuilder(pd).build()
    slides_path = output_dir / "reuniao-fechamento.pptx"
    slides.save(slides_path)
    print(f"[OK] Slides: {slides_path}")

    # === Relatorio interativo HTML (4o entregavel v0.6.0) ===
    print(f"[INFO] Gerando relatorio-interativo.html ...")
    html_path = output_dir / "relatorio-interativo.html"
    HTMLBuilder(pd, vendor_dir=VENDOR_DIR).build(html_path)
    size_kb = html_path.stat().st_size / 1024
    if size_kb < 500:
        print(f"[ERROR] HTML output muito pequeno ({size_kb:.0f} KB < 500 KB) - vendor inline falhou")
        return 1
    print(f"[OK] HTML: {html_path} ({size_kb:.0f} KB)")

    print()
    print("=" * 60)
    print("ENTREGAVEIS GERADOS")
    print("=" * 60)
    print(f"  RTC:     {rtc_path}")
    print(f"  VD-002:  {vd_path}")
    print(f"  Slides:  {slides_path}")
    print(f"  HTML:    {html_path}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
