# tests/test_html_builder_shell.py
"""Integration test: HTMLBuilder produces a self-contained HTML5 page from SAIPEM data.

Locks the shell shape (sidebar + main + classification bar + footer), confirms
the vendor inliner is wired in (fonts + scripts present), the §1 Hero is
populated, and the 13 stub anchors still render so subsequent groups have
something to attach to.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VENDOR_DIR = REPO_ROOT / "scripts" / "assets" / "vendor"


def test_html_builder_produces_valid_shell(tmp_path, saipem_project_dir):
    from builders._shared import load_project
    from builders.html_builder import HTMLBuilder

    data = load_project(saipem_project_dir)
    out = tmp_path / "relatorio-interativo.html"
    HTMLBuilder(data, vendor_dir=VENDOR_DIR).build(out)

    assert out.exists()
    html = out.read_text(encoding="utf-8")
    # Valid HTML5 shell
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="pt-BR">' in html
    assert "<title>" in html

    # Sidebar + main present
    assert 'id="sidebar"' in html
    assert 'id="main"' in html
    # Classification bar
    assert "CONFIDENCIAL" in html

    # Vendor inlined (Group 3 integration)
    assert "@font-face" in html
    assert "data:font/woff2;base64," in html
    assert "<script>" in html
    assert "mermaid" in html.lower()
    assert "Chart" in html

    # Hero section populated (Task C2)
    assert 'id="hero"' in html
    assert "RECOMENDAÇÃO" in html  # uppercase label from template
    # Recomendação real do SAIPEM é "atencao" (per VERSION.md context)
    assert "ATENÇÃO" in html.upper() or "SAUDÁVEL" in html.upper() or "CRÍTICO" in html.upper()

    # §2 Tipo + §3 Checklist populated (Task C3)
    assert 'id="tipo"' in html
    assert 'id="checklist"' in html
    # Real SAIPEM values: proposta=compra, produto=subsea, docs_total=93
    # Slice between the tipo section header and the next section to assert
    # the stub paragraph is gone and real labels appear inside.
    tipo_start = html.index('id="tipo"')
    # The next section is "checklist"; slice up to it to scope the assertion.
    tipo_end = html.index('id="checklist"', tipo_start)
    tipo_html = html[tipo_start:tipo_end]
    assert "(seção stub" not in tipo_html
    assert "compra" in tipo_html.lower()
    assert "subsea" in tipo_html.lower()
    assert "Sinais usados" in tipo_html or "sinais usados" in tipo_html.lower()

    # Checklist section: slice up to next real/stub section
    checklist_start = html.index('id="checklist"')
    # Next anchor after checklist is masterplan-overview (stub) — slice to it
    checklist_end = html.index('id="masterplan-overview"', checklist_start)
    checklist_html = html[checklist_start:checklist_end]
    assert "(seção stub" not in checklist_html
    # SAIPEM totals: 93 documentos, 83 recebidos
    assert "93" in checklist_html
    assert "83" in checklist_html
    # Lacunas críticas (SAIPEM has 2: Datasheet X65 + AVL Petrobras)
    assert "lacuna" in checklist_html.lower() or "Lacuna" in checklist_html

    # Stub anchor still present (sanity for unfinished groups)
    assert 'id="audit"' in html

    # Footer present
    assert "v0.6.0" in html

    # §4 MASTERPLAN overview populated (Task C4) — slice up to next section
    mp_start = html.index('id="masterplan-overview"')
    mp_end = html.index('id="items"', mp_start)
    mp_html = html[mp_start:mp_end]
    assert "(seção stub" not in mp_html
    # Heatmap SVG: 11 sections x 4 states = 44 rect cells
    assert 'class="heatmap"' in mp_html
    rect_count = mp_html.count("<rect")
    assert rect_count == 44, f"Expected 44 heatmap cells, got {rect_count}"
    # Section labels present in SVG
    assert "§1 Identifica" in mp_html
    assert "§11" in mp_html

    # §4.1 items explorer populated (Task C4)
    items_start = html.index('id="items"')
    # Next anchor after items is agents-diagram (stub)
    items_end = html.index('id="agents-diagram"', items_start)
    items_html = html[items_start:items_end]
    assert "(seção stub" not in items_html
    # Cross-filter event bus present
    assert "window.__eav_filter" in items_html
    # Filter sidebar UI
    assert 'id="f-search"' in items_html
    assert 'class="f-section"' in items_html
    assert 'id="f-clear"' in items_html
    # Data-attrs on rows: at least one section=5 (SAIPEM has §5 Soldagem items)
    assert 'data-section="5"' in items_html
    # Detail rows for expand toggle
    assert 'class="item-detail"' in items_html

    # §4.2 agents diagram populated (Task C6) — slice between agents-diagram and secao-11
    agents_start = html.index('id="agents-diagram"')
    agents_end = html.index('id="secao-11"', agents_start)
    agents_html = html[agents_start:agents_end]
    assert "(seção stub" not in agents_html
    # Mermaid diagram div + flowchart LR source
    assert 'class="mermaid"' in agents_html
    assert "flowchart LR" in agents_html
    # state.modo1 / state.modo2 endpoints
    assert "state.modo1" in agents_html
    assert "state.modo2" in agents_html
    # All 5 agent labels appear (specialist depends on product_type; SAIPEM=subsea)
    assert "Tech-Engineer" in agents_html
    assert "Commercial-Log" in agents_html
    assert "Subsea-Specialist" in agents_html
    assert "Riscos-Flagger" in agents_html
    assert "Red-Team" in agents_html
    # Click-to-show detail panel
    assert 'id="agent-detail-panel"' in agents_html
    assert "window.__eav_show_agent" in agents_html
    # Anchor remains exactly once (we removed it from the stub tuple)
    assert html.count('id="agents-diagram"') == 1
    # Mermaid init wired in base.html.j2
    assert "mermaid.initialize" in html
    assert "mermaid.run" in html

    # §4.3 Riscos §11 consolidados (Task C8, Group 10) — slice between secao-11 and sankey
    secao11_start = html.index('id="secao-11"')
    secao11_end = html.index('id="sankey"', secao11_start)
    secao11_html = html[secao11_start:secao11_end]
    assert "(seção stub" not in secao11_html
    assert html.count('id="secao-11"') == 1
    # SAIPEM secao_11_riscos populated -> 6 narrativas branch OR disabled placeholder
    has_grid = "§11.1" in secao11_html or "11.1" in secao11_html
    has_disabled11 = "§11 não disponível" in secao11_html or "nao disponivel" in secao11_html.lower()
    assert has_grid or has_disabled11, "expected §11 grid or disabled placeholder"
    if has_grid:
        # 6 narrativas: §11.1 .. §11.6 present
        for n in range(1, 7):
            assert f"§11.{n}" in secao11_html, f"missing §11.{n} card"
        # Niveis present (SAIPEM has PARCIAL and ALTO)
        assert "PARCIAL" in secao11_html or "ALTO" in secao11_html

    # §4.4 Sankey populated (Task C7, Group 9) — slice between sankey and redteam
    sankey_start = html.index('id="sankey"')
    sankey_end = html.index('id="redteam"', sankey_start)
    sankey_html = html[sankey_start:sankey_end]
    assert "(seção stub" not in sankey_html
    assert html.count('id="sankey"') == 1
    # Either rendered sankey OR graceful disabled placeholder — both are real content
    has_svg = 'id="sankey-vd002"' in sankey_html
    has_disabled = "Não disponível" in sankey_html or "Nao disponivel" in sankey_html
    assert has_svg or has_disabled, "expected sankey svg or disabled placeholder"
    if has_svg:
        # SAIPEM modo2 v0.2 has lacunas_modo1_status populated -> svg branch
        assert "d3.sankey" in sankey_html
        # 3 status badges visible
        assert "Resolvida" in sankey_html
        assert "Impacto reduzido" in sankey_html
        assert "Ainda crítica" in sankey_html
        # SAIPEM has 2 lacunas -> 2 mapped
        assert "2" in sankey_html

    # §4.5 Red-team panel populated (Task C8, Group 10) — slice between redteam and vd002
    redteam_start = html.index('id="redteam"')
    redteam_end = html.index('id="vd002"', redteam_start)
    redteam_html = html[redteam_start:redteam_end]
    assert "(seção stub" not in redteam_html
    assert html.count('id="redteam"') == 1
    # SAIPEM proposal_type=compra -> full panel (not skip placeholder)
    assert "Não aplicável" not in redteam_html, "redteam unexpectedly skipped for compra"
    # Veredito badge present (SAIPEM redteam veredito = 'saudavel')
    assert "Veredito" in redteam_html
    assert "SAUDAVEL" in redteam_html.upper() or "SAUDÁVEL" in redteam_html.upper()
    # Paranoia gauge SVG
    assert "Paranoia ratio" in redteam_html or "paranoia" in redteam_html.lower()
    assert "<svg" in redteam_html
    # KPI cards: 6 KPIs
    assert "items auditados" in redteam_html.lower() or "auditados" in redteam_html.lower()
    assert "alucin" in redteam_html.lower()
    # Patches table (SAIPEM has 5 patches)
    assert "Patches sugeridos" in redteam_html
    assert "P-001" in redteam_html
    assert "rt-patches-table" in redteam_html

    # §5 VD-002 radar populated (Task C5) — slice between vd002 and contingencia
    vd002_start = html.index('id="vd002"')
    vd002_end = html.index('id="contingencia"', vd002_start)
    vd002_html = html[vd002_start:vd002_end]
    assert "(seção stub" not in vd002_html
    # Canvas for Chart.js radar
    assert 'id="radar-vd002"' in vd002_html
    # Chart.js instantiation present (Chart.js v4 syntax)
    assert "new Chart" in vd002_html
    assert "type: 'radar'" in vd002_html or 'type: "radar"' in vd002_html
    # Dim labels visible in markup (table column or radar JSON)
    assert "D1" in vd002_html and "D6" in vd002_html
    # D4/D5 inverted marker
    assert "invertido" in vd002_html
    # SAIPEM: 9 preview categorias -> preview banner present
    assert "preview" in vd002_html.lower()
    # Anchor remains exactly once (we removed it from the stub tuple)
    assert html.count('id="vd002"') == 1

    # §6 Contingência populated (Task C9, Group 11) — slice between contingencia and alertas
    cont_start = html.index('id="contingencia"')
    cont_end = html.index('id="alertas"', cont_start)
    cont_html = html[cont_start:cont_end]
    assert "(seção stub" not in cont_html
    assert html.count('id="contingencia"') == 1
    # Chart.js canvas with unique id
    assert 'id="chart-contingencia"' in cont_html
    assert "new Chart" in cont_html
    # SAIPEM has valor_brl=0 -> warning banner shown; percentual=5%
    assert "pendente PFP" in cont_html or "Contingência pendente" in cont_html
    # Percentual KPI visible
    assert "5.0%" in cont_html or "5,0%" in cont_html or "5%" in cont_html
    # Breakdown table rows (SAIPEM has 5 breakdown items, e.g. FLAG-B-002)
    assert "FLAG-B-002" in cont_html
    assert "11_Pagamento" in cont_html or "Pagamento" in cont_html

    # §7 Alertas populated (Task C9, Group 11) — slice between alertas and recomendacao
    al_start = html.index('id="alertas"')
    al_end = html.index('id="recomendacao"', al_start)
    al_html = html[al_start:al_end]
    assert "(seção stub" not in al_html
    assert html.count('id="alertas"') == 1
    # All 3 priority labels visible (SAIPEM has 7+3+1=11 alertas)
    assert "P1" in al_html
    assert "P2" in al_html
    assert "P3" in al_html
    # SAIPEM alertas contain "FLAG-B-001" reference (P1-001)
    assert "FLAG-B-001" in al_html or "P1-001" in al_html
    # Counts visible (SAIPEM: 7 alertas P1)
    assert "7 alertas" in al_html or ">7<" in al_html

    # §8 Recomendação populated (Task C9, Group 11) — slice between recomendacao and audit
    rec_start = html.index('id="recomendacao"')
    rec_end = html.index('id="audit"', rec_start)
    rec_html = html[rec_start:rec_end]
    assert "(seção stub" not in rec_html
    assert html.count('id="recomendacao"') == 1
    # Big heading (SAIPEM recomendacao=atencao -> ATENÇÃO)
    assert "RECOMENDAÇÃO FINAL" in rec_html
    assert "ATENÇÃO" in rec_html.upper()
    # Justificativa rendered (SAIPEM has rationale starting with "Override")
    assert "Override" in rec_html or "Justificativa" in rec_html
    # Next steps numerated (SAIPEM has 3 proximos_passos)
    assert "Próximos passos" in rec_html or "proximos passos" in rec_html.lower()
    # Checkbox-style icon (☐) + at least one Modo 4 reference
    assert "☐" in rec_html
    assert "Modo 4" in rec_html or "Etapa 13" in rec_html
    # Assinatura block
    assert "Assinatura" in rec_html
    assert "PTC" in rec_html

    # §9 Audit trail populated (Task C10, Group 12) — slice between audit and </main>
    assert 'id="audit"' in html
    assert html.count('id="audit"') == 1
    audit_start = html.index('id="audit"')
    audit_end = html.index("</main>", audit_start)
    audit_html = html[audit_start:audit_end]
    assert "(seção stub" not in audit_html
    # Either real timeline (SAIPEM has 70 events) OR graceful placeholder
    has_timeline = 'id="audit-timeline"' in audit_html
    has_placeholder = "Sem audit events" in audit_html
    assert has_timeline or has_placeholder, "expected audit timeline or placeholder"
    if has_timeline:
        # Filter dropdown wired in
        assert 'id="audit-filter-action"' in audit_html
        # At least one ts in dd/mm hh:mm format (SAIPEM has many; just look for any '/' followed by ' ' near digits)
        import re as _re
        assert _re.search(r"\b\d{2}/\d{2}\s+\d{2}:\d{2}\b", audit_html), \
            "expected at least one dd/mm hh:mm timestamp in timeline"
        # Source-file note appears
        assert "audit-events.jsonl" in audit_html

    # Group 13 polish: scroll-spy, search, dark-mode, print CSS (Tasks C11+C12)
    # Scroll-spy uses IntersectionObserver
    assert "IntersectionObserver" in html
    # Dark mode persists via localStorage key 'eav-theme'
    assert "eav-theme" in html
    # Dark mode toggle uses data-theme attribute on <html>
    assert "data-theme" in html
    # Ctrl+K global search handler
    assert "key === 'k'" in html or "key === 'K'" in html
    # Print CSS hides sidebar + forces light theme
    assert "@media print" in html

    # Size sanity: >= 3 MB (vendor alone is 4 MB, but small projects may dedupe — be lenient)
    size_mb = len(html) / (1024 * 1024)
    assert size_mb >= 3.0, f"HTML too small: {size_mb:.2f} MB"
    assert size_mb <= 6.0, f"HTML too large: {size_mb:.2f} MB"
