# scripts/builders/html_builder.py
"""HTMLBuilder — generates relatorio-interativo.html (4th Modo 4 full deliverable, v0.6.0).

Renders a self-contained navigable dashboard from ProjectData. Vendor assets
(Chart.js + Mermaid + D3 + Inter fonts) are inlined via VendorInliner; sections
come from scripts/html_sections/*.py modules — each exposes a pure
`render_context(data) -> dict` consumed by `templates/partials/<name>.html.j2`.

Group 4 / Task C1 ships the shell + §1 Hero only; the remaining 13 anchors
appear as stubs and are filled in by subsequent groups.
"""
from __future__ import annotations

from pathlib import Path

import jinja2

from builders._shared import ProjectData, VendorInliner

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SCRIPTS_DIR / "templates"


class HTMLBuilder:
    """Builds a self-contained interactive HTML dashboard from ProjectData."""

    def __init__(self, data: ProjectData, vendor_dir: Path):
        self.data = data
        self.vendor = VendorInliner(vendor_dir)
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=jinja2.select_autoescape(["html", "j2"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def _gather_sections(self) -> list[tuple[str, str | None, dict]]:
        """Returns ordered list of (section_id, partial_path_or_None, context_dict).

        Each entry is consumed by `base.html.j2`: if partial is truthy the
        template `{% include %}`s it with `ctx` in scope; otherwise the base
        renders a placeholder `<section>` for that anchor.
        """
        from html_sections import (
            hero, tipo, checklist, masterplan_overview, items_explorer, vd002_radar,
            agents_diagram, lacunas_m1_m2, riscos_secao11, redteam_panel,
            contingencia, alertas, recomendacao, audit_trail,
            resumo_executivo,  # NOVO v0.7.0
            ficha_tecnica,     # NOVO v0.7.0
        )

        sections: list[tuple[str, str | None, dict]] = [
            # §0 NOVO v0.7.0 — antes do Hero
            ("resumo-executivo", "partials/resumo_executivo.html.j2",
             resumo_executivo.render_context(self.data)),
            ("hero", "partials/hero.html.j2", hero.render_context(self.data)),
            ("tipo", "partials/tipo.html.j2", tipo.render_context(self.data)),
            ("checklist", "partials/checklist.html.j2", checklist.render_context(self.data)),
            # §3.5 NOVO v0.7.0 — antes do MASTERPLAN
            ("ficha-tecnica", "partials/ficha_tecnica.html.j2",
             ficha_tecnica.render_context(self.data)),
            ("masterplan-overview", "partials/masterplan_overview.html.j2",
             masterplan_overview.render_context(self.data)),
            ("items", "partials/items_explorer.html.j2",
             items_explorer.render_context(self.data)),
            ("agents-diagram", "partials/agents_diagram.html.j2",
             agents_diagram.render_context(self.data)),
        ]
        # §4.3 Riscos §11 consolidados (Task C8, Group 10).
        sections.append(("secao-11", "partials/riscos_secao11.html.j2",
                         riscos_secao11.render_context(self.data)))
        # §4.4 Sankey lacunas Modo 1 -> status pos-Modo 2 (Task C7, Group 9).
        sections.append(("sankey", "partials/lacunas_m1_m2.html.j2",
                         lacunas_m1_m2.render_context(self.data)))
        # §4.5 Red-team audit panel (Task C8, Group 10).
        sections.append(("redteam", "partials/redteam_panel.html.j2",
                         redteam_panel.render_context(self.data)))
        # §5 VD-002 radar (Task C5, Group 7).
        sections.append(("vd002", "partials/vd002_radar.html.j2",
                         vd002_radar.render_context(self.data)))
        # §6 Contingência (Task C9, Group 11).
        sections.append(("contingencia", "partials/contingencia.html.j2",
                         contingencia.render_context(self.data)))
        # §7 Alertas P1/P2/P3 (Task C9, Group 11).
        sections.append(("alertas", "partials/alertas.html.j2",
                         alertas.render_context(self.data)))
        # §8 Recomendação narrativa + next_steps (Task C9, Group 11).
        sections.append(("recomendacao", "partials/recomendacao.html.j2",
                         recomendacao.render_context(self.data)))
        # §9 Audit trail (Task C10, Group 12). This is the only section whose
        # render_context reads from disk; it auto-resolves outputs/audit/ from
        # __file__. No more stubs after this — bundle is complete.
        sections.append(("audit", "partials/audit_trail.html.j2",
                         audit_trail.render_context(self.data)))
        return sections

    def build(self, output_path: Path) -> None:
        """Renders base.html.j2 and writes the result to `output_path`."""
        html = self.env.get_template("base.html.j2").render(
            project=self.data.slug,
            generated_at=self.vendor.manifest_timestamp,
            sections=self._gather_sections(),
            vendor_inline=self.vendor.inline_all(),
        )
        output_path.write_text(html, encoding="utf-8")
