"""Builder do RTC-resumo-tecnico-comercial.docx (~20 paginas, paleta DELP)."""
from __future__ import annotations

from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from builders._shared import (
    ProjectData,
    DELP_RED_HEX,
    DELP_RED, DELP_DARK, DELP_GRAY, DELP_GREEN, DELP_AMBER,
    FONT_PRIMARY, FONT_TITLE,
    LOGO_PATH, logo_available,
    heuristic_explain,
    fmt_brl, fmt_pct, format_signal_line,
)


# =========================================================================
# UTILITARIOS docx (RTC-only helpers)
# =========================================================================

def set_cell_bg(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def set_cell_border(cell, color="C00000"):
    tc_pr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:color"), color)
        tcBorders.append(border)
    tc_pr.append(tcBorders)


def add_heading_delp(doc, text, level=1):
    p = doc.add_paragraph()
    run = p.add_run(text)
    if level == 0:
        run.font.size = Pt(22)
        run.font.color.rgb = DELP_RED
        run.font.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = DELP_RED
        run.font.bold = True
    elif level == 2:
        run.font.size = Pt(13)
        run.font.color.rgb = DELP_DARK
        run.font.bold = True
    else:
        run.font.size = Pt(11)
        run.font.color.rgb = DELP_DARK
        run.font.bold = True
    run.font.name = FONT_TITLE
    return p


def add_p(doc, text, bold=False, italic=False, size=11, color=None, align=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.name = FONT_PRIMARY
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = color
    if align:
        p.alignment = align
    return p


class RTCBuilder:
    def __init__(self, pd: ProjectData):
        self.pd = pd
        self.doc = Document()
        self._setup_styles()

    def _setup_styles(self):
        for section in self.doc.sections:
            section.top_margin = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin = Cm(2.5)
            section.right_margin = Cm(2.5)
        normal = self.doc.styles["Normal"]
        normal.font.name = FONT_PRIMARY
        normal.font.size = Pt(11)

    def build(self) -> Document:
        self._cover_page()
        self._executive_summary()
        self._tipo_proposta()
        self._checklist_documental()
        self._masterplan_sumario()
        self._vd002_sumario()
        self._contingencia()
        self._alertas_reuniao()
        self._recomendacao()
        self._assinaturas()
        return self.doc

    def _cover_page(self):
        pd = self.pd

        # Logo on top-right (replaces "DELP ENGENHARIA" text placeholder)
        self.doc.add_paragraph()
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if logo_available():
            run = p.add_run()
            run.add_picture(str(LOGO_PATH), width=Inches(2.4))
        else:
            r = p.add_run("DELP ENGENHARIA")
            r.font.size = Pt(11)
            r.font.bold = True
            r.font.color.rgb = DELP_RED
            r.font.name = FONT_TITLE

        p = self.doc.add_paragraph()
        r = p.add_run(pd.classificacao)
        r.font.size = Pt(8)
        r.font.color.rgb = DELP_GRAY
        r.font.italic = True
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        for _ in range(4):
            self.doc.add_paragraph()

        # Title
        p = self.doc.add_paragraph()
        r = p.add_run("Resumo Tecnico-Comercial")
        r.font.size = Pt(28)
        r.font.bold = True
        r.font.color.rgb = DELP_RED
        r.font.name = FONT_TITLE
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p = self.doc.add_paragraph()
        r = p.add_run("Analise Critica de Proposta Industrial")
        r.font.size = Pt(14)
        r.font.color.rgb = DELP_GRAY
        r.font.name = FONT_TITLE
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Red separator
        p = self.doc.add_paragraph()
        r = p.add_run("─" * 50)
        r.font.color.rgb = DELP_RED
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for _ in range(2):
            self.doc.add_paragraph()

        # Project info table (no borders, just layout)
        tbl = self.doc.add_table(rows=6, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        info = [
            ("Projeto", pd.title or pd.slug),
            ("Cliente final", pd.cliente_final or "—"),
            ("Cliente direto (EPC)", pd.cliente_direto or "—"),
            ("Tipo de proposta", f"{pd.proposal_type.upper()} (confianca {pd.proposal_type_confidence:.2f})"),
            ("Tipo de produto", f"{pd.product_type.upper()} (confianca {pd.product_type_confidence:.2f})"),
            ("Data da analise", pd.data_analise),
        ]
        for i, (k, v) in enumerate(info):
            tbl.rows[i].cells[0].text = ""
            tbl.rows[i].cells[1].text = ""
            p1 = tbl.rows[i].cells[0].paragraphs[0]
            r1 = p1.add_run(k)
            r1.font.bold = True
            r1.font.size = Pt(11)
            r1.font.color.rgb = DELP_DARK
            p2 = tbl.rows[i].cells[1].paragraphs[0]
            r2 = p2.add_run(str(v))
            r2.font.size = Pt(11)
            r2.font.color.rgb = DELP_DARK

        for _ in range(8):
            self.doc.add_paragraph()

        p = self.doc.add_paragraph()
        r = p.add_run(f"Versao do documento: {pd.versao_documento}")
        r.font.size = Pt(9)
        r.font.color.rgb = DELP_GRAY
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p = self.doc.add_paragraph()
        r = p.add_run("Gerado automaticamente pelo sistema SuperAgents Team - Vertical EAV")
        r.font.size = Pt(8)
        r.font.color.rgb = DELP_GRAY
        r.font.italic = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self.doc.add_page_break()

    def _executive_summary(self):
        pd = self.pd
        add_heading_delp(self.doc, "1. Sumario Executivo", level=1)

        sinopse = (
            f"A proposta {pd.title or pd.slug} ({pd.cliente_direto} para {pd.cliente_final}) "
            f"foi classificada como tipo {pd.proposal_type.upper()} / produto {pd.product_type.upper()} "
            f"com confianca {pd.proposal_type_confidence:.2f} e {pd.product_type_confidence:.2f} respectivamente. "
            f"A analise multi-agente produziu {pd.masterplan_items_total} itens MASTERPLAN, "
            f"{len(pd.flags_consolidados)} flags consolidados e contingencia calculada "
            f"em {fmt_brl(pd.contingencia_valor_brl)} ({fmt_pct(pd.contingencia_percentual)} sobre custo direto)."
        )
        add_p(self.doc, sinopse, size=11)

        self.doc.add_paragraph()

        # Recomendacao em destaque
        rec_color, rec_icon, rec_text = self._rec_visual(pd.recomendacao_geral)
        add_heading_delp(self.doc, "Recomendacao", level=2)

        tbl = self.doc.add_table(rows=1, cols=1)
        cell = tbl.rows[0].cells[0]
        set_cell_bg(cell, self._color_to_hex(rec_color))
        p = cell.paragraphs[0]
        r = p.add_run(f"  {rec_icon}   {rec_text}")
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.bold = True
        r.font.size = Pt(13)

        self.doc.add_paragraph()
        if pd.recomendacao_justificativa:
            add_p(self.doc, "Justificativa:", bold=True, size=11)
            add_p(self.doc, pd.recomendacao_justificativa, size=10)

        # KPIs em tabela
        add_heading_delp(self.doc, "Indicadores-chave", level=2)
        kpis = [
            ("Documentacao recebida", f"{pd.docs_recebidos}/{pd.docs_total} ({(pd.docs_recebidos/pd.docs_total*100 if pd.docs_total else 0):.0f}%)"),
            ("Lacunas criticas", f"{len([l for l in pd.lacunas_criticas if l])}"),
            ("Itens MASTERPLAN", f"{pd.masterplan_items_total} ({pd.masterplan_confirmados} CONFIRMADO / {pd.masterplan_premissas} PREMISSA / {pd.masterplan_nao_identificados} NAO_IDENT)"),
            ("Flags BLOQUEANTES", str(pd.flags_bloqueantes)),
            ("Flags RELEVANTES", str(pd.flags_relevantes)),
            ("Conflitos CGF", str(len(pd.cgf_conflitos))),
            ("Alertas P1 (Reuniao Fechamento)", str(len(pd.alertas_p1))),
            ("Score medio VD-002", f"{sum(pd.medias_dim.values())/6:.1f}/10"),
            ("Contingencia", f"{fmt_brl(pd.contingencia_valor_brl)} ({fmt_pct(pd.contingencia_percentual)})"),
        ]
        tbl = self.doc.add_table(rows=len(kpis), cols=2)
        for i, (k, v) in enumerate(kpis):
            c0 = tbl.rows[i].cells[0]
            c1 = tbl.rows[i].cells[1]
            set_cell_bg(c0, "F2F2F2")
            p0 = c0.paragraphs[0]
            r0 = p0.add_run(k)
            r0.font.bold = True
            r0.font.size = Pt(10)
            p1 = c1.paragraphs[0]
            r1 = p1.add_run(v)
            r1.font.size = Pt(10)

        # Top 3 BLOQUEANTES
        if pd.flags_consolidados:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, "Top 3 BLOQUEANTES", level=2)
            bloqs = [f for f in pd.flags_consolidados if str(f.get("tipo", "")).lower() == "bloqueante"][:3]
            if bloqs:
                for f in bloqs:
                    p = self.doc.add_paragraph(style="List Bullet")
                    r = p.add_run(f"{f.get('flag_id', '')}: ")
                    r.font.bold = True
                    r.font.color.rgb = DELP_RED
                    r2 = p.add_run(f"{f.get('label', '')} (severidade: {f.get('severidade', '—')})")
                    r2.font.size = Pt(10)
            else:
                add_p(self.doc, "Nenhum BLOQUEANTE consolidado.", italic=True, size=10)

        self.doc.add_page_break()

    def _tipo_proposta(self):
        pd = self.pd
        add_heading_delp(self.doc, "2. Tipo de Proposta e Tipo de Produto", level=1)

        add_heading_delp(self.doc, "Tipo de Proposta", level=2)
        add_p(self.doc, f"Classificacao: {pd.proposal_type.upper()}", bold=True, size=12, color=DELP_RED)
        add_p(self.doc, f"Confianca: {pd.proposal_type_confidence:.2f}", size=11)
        if pd.proposal_type_signals:
            add_p(self.doc, "Sinais usados pela detecao:", bold=True, size=11)
            for s in pd.proposal_type_signals[:5]:
                p = self.doc.add_paragraph(style="List Bullet")
                r = p.add_run(format_signal_line(s))  # Class J fix
                r.font.size = Pt(10)

        self.doc.add_paragraph()
        add_heading_delp(self.doc, "Tipo de Produto", level=2)
        add_p(self.doc, f"Classificacao: {pd.product_type.upper()}", bold=True, size=12, color=DELP_RED)
        add_p(self.doc, f"Confianca: {pd.product_type_confidence:.2f}", size=11)
        if pd.product_type_signals:
            add_p(self.doc, "Sinais tecnicos:", bold=True, size=11)
            for s in pd.product_type_signals[:5]:
                p = self.doc.add_paragraph(style="List Bullet")
                r = p.add_run(format_signal_line(s))  # Class J fix
                r.font.size = Pt(10)

        self.doc.add_page_break()

    def _checklist_documental(self):
        pd = self.pd
        add_heading_delp(self.doc, "3. Checklist Documental", level=1)

        add_p(self.doc,
              f"Total de documentos considerados: {pd.docs_total} "
              f"(arquivos fisicos: {pd.docs_fisicos}; lacunas esperadas: {pd.docs_pendentes}). "
              f"Recebidos: {pd.docs_recebidos}, Pendentes: {pd.docs_pendentes}, Ilegiveis: {pd.docs_ilegiveis}.",
              size=11)

        self.doc.add_paragraph()
        add_heading_delp(self.doc, "Matriz 3 status x 3 criticidades", level=2)

        tbl = self.doc.add_table(rows=4, cols=4)
        hdrs = ["", "Critico", "Importante", "Referencia"]
        for j, h in enumerate(hdrs):
            c = tbl.rows[0].cells[j]
            set_cell_bg(c, DELP_RED_HEX)
            r = c.paragraphs[0].add_run(h)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(10)

        rownames = ["Recebido", "Pendente", "Ilegivel"]
        for i, name in enumerate(rownames, start=1):
            c = tbl.rows[i].cells[0]
            set_cell_bg(c, "F2F2F2")
            r = c.paragraphs[0].add_run(name)
            r.font.bold = True
            r.font.size = Pt(10)
            for j in range(3):
                val = pd.matriz_3x3[i-1][j] if i-1 < len(pd.matriz_3x3) and j < len(pd.matriz_3x3[i-1]) else 0
                c = tbl.rows[i].cells[j+1]
                r = c.paragraphs[0].add_run(str(val))
                r.font.size = Pt(10)
                # Color cells with high pendente-critico (alarm)
                if name == "Pendente" and j == 0 and val > 0:
                    set_cell_bg(c, "FFE6E6")

        self.doc.add_paragraph()
        if pd.lacunas_criticas:
            add_heading_delp(self.doc, f"Lacunas criticas identificadas ({len(pd.lacunas_criticas)})", level=2)
            for lac in pd.lacunas_criticas[:8]:
                p = self.doc.add_paragraph(style="List Bullet")
                r = p.add_run(f"{lac.get('id', '')}: ")
                r.font.bold = True
                r.font.color.rgb = DELP_RED
                # Class B-detail fix: tipo_documento + proposed_action do state.json
                tipo_doc = str(lac.get("tipo_documento", lac.get("descricao", "—")) or "—")
                proposed = str(lac.get("proposed_action", "") or "")
                criticidade = str(lac.get("criticidade", "") or "")
                txt = tipo_doc
                if criticidade:
                    txt += f" [{criticidade}]"
                r2 = p.add_run(txt)
                r2.font.size = Pt(10)
                if proposed:
                    p2 = self.doc.add_paragraph(style="List Bullet 2")
                    r3 = p2.add_run(f"Ação proposta: {proposed[:200]}")
                    r3.font.size = Pt(9)
                    r3.font.italic = True
                    r3.font.color.rgb = DELP_GRAY

        self.doc.add_page_break()

    def _masterplan_sumario(self):
        pd = self.pd
        add_heading_delp(self.doc, "4. MASTERPLAN — Analise Tecnico-Comercial", level=1)

        add_p(self.doc,
              f"Total de {pd.masterplan_items_total} itens analisados nas 11 secoes do MASTERPLAN. "
              f"Distribuicao por estado: {pd.masterplan_confirmados} CONFIRMADO, "
              f"{pd.masterplan_premissas} PREMISSA, {pd.masterplan_nao_identificados} NAO_IDENTIFICADO.",
              size=11)

        # Tabela por secao
        self.doc.add_paragraph()
        add_heading_delp(self.doc, "Distribuicao por secao", level=2)

        tbl = self.doc.add_table(rows=1 + len(pd.masterplan_secoes), cols=5)
        hdrs = ["§", "Confirmado", "Premissa", "Nao Identificado", "Flags B/R"]
        for j, h in enumerate(hdrs):
            c = tbl.rows[0].cells[j]
            set_cell_bg(c, DELP_RED_HEX)
            r = c.paragraphs[0].add_run(h)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(10)

        secoes_ord = sorted(pd.masterplan_secoes.items())
        for i, (sec_id, data) in enumerate(secoes_ord, start=1):
            tbl.rows[i].cells[0].text = f"§{sec_id}"
            tbl.rows[i].cells[1].text = str(data.get("confirmados", 0))
            tbl.rows[i].cells[2].text = str(data.get("premissas", 0))
            tbl.rows[i].cells[3].text = str(data.get("nao_identificados", 0))
            tbl.rows[i].cells[4].text = f"{data.get('flags_b', 0)} / {data.get('flags_r', 0)}"
            for j in range(5):
                for run in tbl.rows[i].cells[j].paragraphs[0].runs:
                    run.font.size = Pt(10)

        # CGF Conflitos
        if pd.cgf_conflitos:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, "Conflitos CGF DELP vs Cliente/EPC", level=2)
            for c in pd.cgf_conflitos[:10]:
                p = self.doc.add_paragraph(style="List Bullet")
                r = p.add_run(f"{c.get('flag_id', '')}: ")
                r.font.bold = True
                r.font.color.rgb = DELP_RED
                # Class E-detail fix: usar label + severidade do state.json (não cgf_clause/saipem_clause)
                label = str(c.get("label", "") or "")
                severidade = str(c.get("severidade", c.get("severity", "—")) or "—")
                acao = str(c.get("proposed_action", "") or "")
                txt = f"{label[:200]} (severidade: {severidade})"
                r2 = p.add_run(txt)
                r2.font.size = Pt(10)
                if acao:
                    p2 = self.doc.add_paragraph(style="List Bullet 2")
                    r3 = p2.add_run(f"Ação: {acao[:200]}")
                    r3.font.size = Pt(9)
                    r3.font.italic = True
                    r3.font.color.rgb = DELP_GRAY

        # Top flags
        if pd.flags_consolidados:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, "Flags consolidados (top 10 por severidade)", level=2)
            top = sorted(pd.flags_consolidados, key=lambda f: {"CRITICA": 0, "ALTA": 1, "MEDIA": 2, "BAIXA": 3}.get(f.get("severidade", "BAIXA"), 4))[:10]
            tbl2 = self.doc.add_table(rows=1 + len(top), cols=4)
            for j, h in enumerate(["Flag", "Tipo", "Severidade", "Descricao"]):
                c = tbl2.rows[0].cells[j]
                set_cell_bg(c, DELP_RED_HEX)
                r = c.paragraphs[0].add_run(h)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.size = Pt(10)
            for i, f in enumerate(top, start=1):
                tbl2.rows[i].cells[0].text = f.get("flag_id", "")
                tbl2.rows[i].cells[1].text = f.get("tipo", "")
                tbl2.rows[i].cells[2].text = f.get("severidade", "")
                tbl2.rows[i].cells[3].text = f.get("label", "")[:80]
                for j in range(4):
                    for run in tbl2.rows[i].cells[j].paragraphs[0].runs:
                        run.font.size = Pt(9)

        self.doc.add_page_break()

        # v0.5.2 — NOVA §4.1: items detalhados por seção MASTERPLAN
        self._modo2_items_por_secao()
        # v0.5.0 — §4.2 a §4.5: detalhes por agente Modo 2 (renumerado)
        self._modo2_agente_detalhes()
        self._modo2_secao_11_riscos()
        self._modo2_lacunas_resolucao()
        self._modo2_auditoria_redteam()

    SECTION_NAMES_RTC = {
        1: "§1 Identificação", 2: "§2 Escopo", 3: "§3 Normas",
        4: "§4 Materiais", 5: "§5 Soldagem", 6: "§6 END",
        7: "§7 Pintura", 8: "§8 Documentação",
        9: "§9 Logística e Entrega", 10: "§10 Condições Comerciais",
        11: "§11 Riscos e Premissas",
    }

    def _modo2_items_por_secao(self):
        """v0.5.2 — §4.1 RTC: items detalhados agrupados por seção MASTERPLAN.

        Para cada §1-§11, mostra uma tabela com items respondidos:
        | ID | Pergunta | Estado | Resposta | Conf | Flag |

        Itens com flag (BLOQ/REL/OBS) destacam a ação proposta abaixo.
        """
        pd = self.pd
        if not pd.masterplan_items:
            return

        add_heading_delp(self.doc, "4.1 Respostas detalhadas por seção do MASTERPLAN", level=2)
        add_p(self.doc,
              "Cada agente Modo 2 responde perguntas do MASTERPLAN com Estado 3-valued "
              "(CONFIRMADO = encontrei nos documentos; PREMISSA = assumi com confidence < 1; "
              "NAO_IDENTIFICADO = lacuna documental). Items com flag BLOQUEANTE precisam "
              "resolução pre-PO. A resposta resumida abaixo está expandida na aba 'Items "
              "MASTERPLAN' do XLSX e nos arquivos brutos analises/modo2/<agente>.md.",
              size=10, italic=True, color=DELP_GRAY)

        # Group por section_id
        from collections import defaultdict
        by_section = defaultdict(list)
        for item in pd.masterplan_items:
            sid = item.get("section_id", 0)
            if 1 <= sid <= 11:
                by_section[sid].append(item)

        # Para cada §1-§11 com items
        for sid in sorted(by_section.keys()):
            items_in_section = sorted(by_section[sid], key=lambda i: i.get("item_num", 99))
            section_label = self.SECTION_NAMES_RTC.get(sid, f"§{sid}")
            n = len(items_in_section)

            self.doc.add_paragraph()
            add_heading_delp(self.doc, f"{section_label} ({n} item{'s' if n != 1 else ''})", level=3)

            # Counters de estado da secao
            confirmed = sum(1 for i in items_in_section if i.get("state") == "CONFIRMADO")
            premissa = sum(1 for i in items_in_section if i.get("state") == "PREMISSA")
            nao_ident = sum(1 for i in items_in_section if i.get("state") == "NAO_IDENTIFICADO")
            bloq = sum(1 for i in items_in_section if i.get("flag") == "bloqueante")
            rel = sum(1 for i in items_in_section if i.get("flag") == "relevante")
            obs = sum(1 for i in items_in_section if i.get("flag") == "observacao")

            summary_text = (
                f"Estado: {confirmed} CONFIRMADO / {premissa} PREMISSA / {nao_ident} NAO_IDENT. "
                f"Flags: {bloq} BLOQ / {rel} REL / {obs} OBS."
            )
            add_p(self.doc, summary_text, size=9, italic=True, color=DELP_GRAY)

            # Tabela compacta
            tbl = self.doc.add_table(rows=1 + n, cols=5)
            hdrs = ["ID", "Pergunta", "Estado", "Resposta resumida", "Conf"]
            for j, h in enumerate(hdrs):
                c = tbl.rows[0].cells[j]
                set_cell_bg(c, DELP_RED_HEX)
                r = c.paragraphs[0].add_run(h)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.size = Pt(9)

            for i, item in enumerate(items_in_section, start=1):
                row = tbl.rows[i]

                # ID
                row.cells[0].text = str(item.get("id", "")).replace("m2.", "")[:18]
                # Pergunta (label)
                row.cells[1].text = str(item.get("label", ""))[:120]
                # Estado
                state = str(item.get("state", ""))
                row.cells[2].text = {"CONFIRMADO": "✓ CONF",
                                     "PREMISSA": "~ PREM",
                                     "NAO_IDENTIFICADO": "? N/I"}.get(state, state[:8])
                # Resposta (truncated for table; full in XLSX)
                value_str = str(item.get("value", "") or "").replace("\n", " ").strip()
                # Pega primeiras 280 chars + sufixo se truncado
                if len(value_str) > 280:
                    value_str = value_str[:280] + "…"
                row.cells[3].text = value_str
                # Confidence
                conf = item.get("confidence")
                row.cells[4].text = f"{float(conf):.2f}" if conf not in (None, "") else "—"

                # Cor por estado/flag
                flag = str(item.get("flag", "") or "")
                if flag == "bloqueante":
                    row_color = "F8D7DA"
                elif flag == "relevante":
                    row_color = "FFF3CD"
                elif flag == "observacao":
                    row_color = "D6EAF8"
                elif state == "NAO_IDENTIFICADO":
                    row_color = "FCE4D6"
                else:
                    row_color = "FFFFFF"

                for j in range(5):
                    cell = row.cells[j]
                    set_cell_bg(cell, row_color)
                    for run in cell.paragraphs[0].runs:
                        run.font.size = Pt(8)
                        # ID bold + red
                        if j == 0:
                            run.font.bold = True
                            run.font.color.rgb = DELP_RED

                # Linha extra abaixo de cada item COM flag: ação proposta
                proposed = str(item.get("proposed_action", "") or "").strip()
                if proposed and flag in ("bloqueante", "relevante"):
                    # Adiciona sub-paragrafo NA mesma celula 3 (Resposta resumida)
                    cell = row.cells[3]
                    p = cell.add_paragraph()
                    r = p.add_run(f"→ Ação: {proposed[:180]}")
                    r.font.size = Pt(8)
                    r.font.italic = True
                    r.font.color.rgb = DELP_RED if flag == "bloqueante" else DELP_AMBER

        self.doc.add_page_break()

    def _modo2_agente_detalhes(self):
        """v0.5.0 — §4.1 detalhes dos agentes paralelos (tech, commercial, subsea)."""
        pd = self.pd
        if not pd.modo2_agents:
            return

        add_heading_delp(self.doc, "4.2 Analises detalhadas por agente especialista", level=2)
        add_p(self.doc,
              "Os agentes paralelos do Modo 2 sao especialistas em dimensoes distintas do MASTERPLAN. "
              "Cada um produz items numerados (m2.{agente}.{secao}.{n}) com estado 3-valued "
              "(CONFIRMADO/PREMISSA/NAO_IDENTIFICADO), confidence score, e flags de severidade. "
              "Heuristicas vermelhas (RH-*) sao alertas automaticos quando padroes de risco conhecidos "
              "sao detectados na proposta cliente.",
              size=10, italic=True, color=DELP_GRAY)

        # Tabela consolidada por agente (overview)
        self.doc.add_paragraph()
        agents_ordered = [k for k in ["tech_engineer", "commercial_log", "subsea_specialist",
                                       "vasos_specialist", "estruturas_specialist"]
                          if k in pd.modo2_agents]
        tbl = self.doc.add_table(rows=1 + len(agents_ordered), cols=7)
        hdrs = ["Agente", "Cobertura", "Items", "Conf.", "BLOQ", "REL", "OBS"]
        for j, h in enumerate(hdrs):
            c = tbl.rows[0].cells[j]
            set_cell_bg(c, DELP_RED_HEX)
            r = c.paragraphs[0].add_run(h)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(9)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for i, k in enumerate(agents_ordered, start=1):
            a = pd.modo2_agents[k]
            tbl.rows[i].cells[0].text = a["label"]
            tbl.rows[i].cells[1].text = a["secoes_label"][:40]
            tbl.rows[i].cells[2].text = f"{a['total']} ({a['confirmado']}C/{a['premissa']}P/{a['nao_identificado']}N)"
            tbl.rows[i].cells[3].text = f"{a['confidence_media']:.2f}" if a['confidence_media'] else "—"
            tbl.rows[i].cells[4].text = str(a['bloqueantes'])
            tbl.rows[i].cells[5].text = str(a['relevantes'])
            tbl.rows[i].cells[6].text = str(a['observacoes'])
            for j in range(7):
                for run in tbl.rows[i].cells[j].paragraphs[0].runs:
                    run.font.size = Pt(9)
            # Highlight BLOQ > 0
            if a['bloqueantes'] > 0:
                set_cell_bg(tbl.rows[i].cells[4], "F8D7DA")

        # Detalhe por agente (subseções)
        for k in agents_ordered:
            a = pd.modo2_agents[k]
            self.doc.add_paragraph()
            add_heading_delp(self.doc, f"{a['label']} — {a['secoes_label']}", level=3)

            # KPIs em linha
            kpi_text = (
                f"Items analisados: {a['total']} (CONFIRMADO {a['confirmado']} / "
                f"PREMISSA {a['premissa']} / NAO_IDENTIFICADO {a['nao_identificado']}). "
                f"Confidence media: {a['confidence_media']:.3f}. "
                f"Flags emitidas: {a['bloqueantes']} BLOQ + {a['relevantes']} REL + {a['observacoes']} OBS."
            )
            add_p(self.doc, kpi_text, size=10)

            # HH/ton band se subsea
            if a.get("hh_ton_band_qualitative"):
                dentro = "DENTRO DA BANDA" if a.get("hh_ton_dentro_banda") else "FORA DA BANDA"
                add_p(self.doc,
                      f"HH/ton qualitativa: {a['hh_ton_band_qualitative']} — {dentro}.",
                      size=10, bold=True,
                      color=DELP_GREEN if a.get("hh_ton_dentro_banda") else DELP_RED)

            # CGF conflitos para commercial
            if k == "commercial_log" and a.get("cgf_conflitos"):
                add_p(self.doc,
                      f"Conflitos CGF DELP detectados: {a['cgf_conflitos']} (detalhados em §4 acima).",
                      size=10, bold=True, color=DELP_RED)

            # Red heuristics aplicadas
            if a.get("red_heuristics_fired"):
                add_p(self.doc, "Heuristicas vermelhas aplicadas (RH-*):", bold=True, size=10)
                for rh in a["red_heuristics_fired"]:
                    p = self.doc.add_paragraph(style="List Bullet")
                    r = p.add_run(f"{rh}: ")
                    r.font.bold = True
                    r.font.color.rgb = DELP_RED
                    r.font.size = Pt(10)
                    r2 = p.add_run(heuristic_explain(rh))
                    r2.font.size = Pt(10)

        self.doc.add_page_break()

    def _modo2_secao_11_riscos(self):
        """v0.5.0 — §4.2 §11 MASTERPLAN narrativas (6 questoes de riscos consolidados)."""
        pd = self.pd
        if not pd.modo2_secao_11:
            return

        add_heading_delp(self.doc, "4.3 Riscos consolidados (MASTERPLAN §11)", level=2)
        add_p(self.doc,
              "O riscos-flagger consolida cross-agent as 6 perguntas obrigatorias de §11 do MASTERPLAN. "
              "Cada resposta resume premissas adotadas, lacunas de informacao, cronograma realista, "
              "risco de scope creep, contingencia recomendada e revisoes tecnicas futuras.",
              size=10, italic=True, color=DELP_GRAY)
        self.doc.add_paragraph()

        section_titles = {
            "11_1_premissas_adotadas": "§11.1 — Premissas adotadas",
            "11_2_dados_indefinidos": "§11.2 — Dados indefinidos / lacunas",
            "11_3_cronograma_realista": "§11.3 — Cronograma realista?",
            "11_4_risco_alteracao_escopo": "§11.4 — Risco de alteracao de escopo",
            "11_5_contingencia": "§11.5 — Contingencia recomendada",
            "11_6_revisoes_tecnicas_posteriores": "§11.6 — Revisoes tecnicas posteriores",
        }
        for key, title in section_titles.items():
            val = pd.modo2_secao_11.get(key, "").strip()
            if not val:
                continue
            add_p(self.doc, title, bold=True, size=11, color=DELP_RED)
            # Color body por keyword
            color = None
            if val.startswith(("ALTO", "TIGHT", "PARCIAL")):
                color = DELP_AMBER
            elif val.startswith(("MUITO ALTO", "CRITICO")):
                color = DELP_RED
            add_p(self.doc, val, size=10, color=color)
            self.doc.add_paragraph()

    def _modo2_lacunas_resolucao(self):
        """v0.5.0 — §4.3 como Modo 2 reduziu lacunas do Modo 1."""
        pd = self.pd
        if not pd.modo2_lacunas_modo1_status:
            return

        add_heading_delp(self.doc, "4.4 Resolucao de lacunas do Modo 1", level=2)
        add_p(self.doc,
              "O Modo 1 identifica lacunas documentais criticas; o Modo 2 investiga e atualiza o status "
              "de cada uma (resolvida, impacto reduzido, ainda critica). Lacunas com impacto reduzido "
              "frequentemente sao re-classificadas como RELEVANTE (acompanhar) em vez de BLOQUEANTE.",
              size=10, italic=True, color=DELP_GRAY)

        self.doc.add_paragraph()
        for lac in pd.modo2_lacunas_modo1_status:
            lac_id = str(lac.get("lacuna_id", ""))
            label = str(lac.get("label", ""))
            status = str(lac.get("status_pos_modo2", "")).replace("_", " ").upper()
            razao = str(lac.get("razao", ""))
            followup = str(lac.get("followup_flag", ""))

            p = self.doc.add_paragraph(style="List Bullet")
            r = p.add_run(f"{lac_id} {label}: ")
            r.font.bold = True
            r.font.color.rgb = DELP_RED
            r.font.size = Pt(11)
            r2 = p.add_run(status)
            r2.font.bold = True
            r2.font.size = Pt(11)
            if "REDUZIDO" in status or "RESOLVIDO" in status:
                r2.font.color.rgb = DELP_GREEN

            p2 = self.doc.add_paragraph(style="List Bullet 2")
            r3 = p2.add_run(razao)
            r3.font.size = Pt(10)
            r3.font.italic = True

            if followup:
                p3 = self.doc.add_paragraph(style="List Bullet 2")
                r4 = p3.add_run(f"Follow-up: {followup}")
                r4.font.size = Pt(10)
                r4.font.color.rgb = DELP_GRAY

    def _modo2_auditoria_redteam(self):
        """v0.5.0 — §4.4 auditoria red-team com paranoia ratio + patches detalhados."""
        pd = self.pd
        rt = pd.modo2_redteam_summary
        if not rt:
            return

        add_heading_delp(self.doc, "4.5 Auditoria adversarial (red-team)", level=2)
        add_p(self.doc,
              "O agente red-team audita TODOS os items dos 4 agentes anteriores em busca de 4 classes "
              "de falha: alucinacao (afirmacao sem fonte), premissa frouxa (suposicao com baixa "
              "confidence), contradicao cross-agent (dois agentes em conflito), e NAO_IDENTIFICADO "
              "orfao (sem acao proposta). Paranoia ratio = alucinacoes / items_auditados; veredito "
              "'saudavel' se < 0.05, 'paranoico' se > 0.15, 'complacente' se 0 com items > 50.",
              size=10, italic=True, color=DELP_GRAY)

        # KPIs auditoria
        self.doc.add_paragraph()
        veredito = rt.get("veredito", "").upper()
        ver_color = DELP_GREEN if veredito == "SAUDAVEL" else DELP_AMBER if veredito == "PARANOICO" else DELP_RED
        add_p(self.doc, f"Veredito: {veredito}", bold=True, size=12, color=ver_color)

        tbl = self.doc.add_table(rows=1 + 1, cols=6)
        hdrs = ["Items auditados", "Alucinacoes", "Premissas frouxas", "Contradicoes", "Paranoia ratio", "Red-lines preservadas"]
        for j, h in enumerate(hdrs):
            c = tbl.rows[0].cells[j]
            set_cell_bg(c, DELP_RED_HEX)
            r = c.paragraphs[0].add_run(h)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(9)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

        ratio_color = "D4EDDA" if rt.get("paranoia_ratio", 0) < 0.05 else "FFF3CD" if rt.get("paranoia_ratio", 0) < 0.15 else "F8D7DA"
        vals = [
            str(rt.get("items_auditados", 0)),
            str(rt.get("alucinacoes", 0)),
            str(rt.get("premissas_frouxas", 0)),
            str(rt.get("contradicoes", 0)),
            f"{rt.get('paranoia_ratio', 0):.3f} (limite {rt.get('limite_paranoia', 0.15):.2f})",
            str(rt.get("red_lines_preservadas", 0)),
        ]
        for j, v in enumerate(vals):
            c = tbl.rows[1].cells[j]
            r = c.paragraphs[0].add_run(v)
            r.font.size = Pt(10)
            r.font.bold = (j in (1, 2, 3, 4))
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if j == 4:
                set_cell_bg(c, ratio_color)

        # Patches detalhados
        if pd.modo2_redteam_patches_detalhados:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, f"Patches aplicados ({len(pd.modo2_redteam_patches_detalhados)})", level=3)
            add_p(self.doc,
                  "Patches sao correcoes propostas pelo red-team aos outputs dos agentes anteriores. "
                  "Tipos comuns: downgrade_specificity (remover valor numerico nao-documentado), "
                  "typo_correction, flag_renumber, flag_add (nova flag descoberta), "
                  "label_consistency (espelhar mudancas em flags relacionadas).",
                  size=9, italic=True, color=DELP_GRAY)

            tbl2 = self.doc.add_table(rows=1 + len(pd.modo2_redteam_patches_detalhados), cols=4)
            hdrs2 = ["Patch", "Tipo", "Alvo", "Descricao"]
            for j, h in enumerate(hdrs2):
                c = tbl2.rows[0].cells[j]
                set_cell_bg(c, DELP_RED_HEX)
                r = c.paragraphs[0].add_run(h)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.size = Pt(9)
            for i, patch in enumerate(pd.modo2_redteam_patches_detalhados, start=1):
                tbl2.rows[i].cells[0].text = str(patch.get("patch_id", ""))
                tbl2.rows[i].cells[1].text = str(patch.get("tipo", "")).replace("_", " ")
                tbl2.rows[i].cells[2].text = str(patch.get("alvo", ""))[:35]
                tbl2.rows[i].cells[3].text = str(patch.get("descricao", ""))[:180]
                for j in range(4):
                    for run in tbl2.rows[i].cells[j].paragraphs[0].runs:
                        run.font.size = Pt(8)

        self.doc.add_page_break()

    def _vd002_sumario(self):
        pd = self.pd
        add_heading_delp(self.doc, "5. VD-002 — Avaliacao Critica (21 cat x 6 dim)", level=1)

        add_p(self.doc, "Medias por dimensao:", bold=True, size=11)
        tbl = self.doc.add_table(rows=2, cols=6)
        dim_labels = [
            ("D1 Clareza", pd.medias_dim.get("d1", 0)),
            ("D2 Completude", pd.medias_dim.get("d2", 0)),
            ("D3 Consistencia", pd.medias_dim.get("d3", 0)),
            ("D4 Risco*", pd.medias_dim.get("d4", 0)),
            ("D5 Premissa*", pd.medias_dim.get("d5", 0)),
            ("D6 Impacto", pd.medias_dim.get("d6", 0)),
        ]
        for j, (lbl, _) in enumerate(dim_labels):
            c = tbl.rows[0].cells[j]
            set_cell_bg(c, DELP_RED_HEX)
            r = c.paragraphs[0].add_run(lbl)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(9)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for j, (_, val) in enumerate(dim_labels):
            c = tbl.rows[1].cells[j]
            r = c.paragraphs[0].add_run(f"{val:.1f}")
            r.font.size = Pt(12)
            r.font.bold = True
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            # Cor por score (D4 e D5 invertidos: alto = ruim)
            label = dim_labels[j][0]
            invertido = "Risco" in label or "Premissa" in label
            v = val if not invertido else (10 - val)
            if v >= 7:
                set_cell_bg(c, "D4EDDA")  # verde claro
            elif v >= 4:
                set_cell_bg(c, "FFF3CD")  # amarelo claro
            else:
                set_cell_bg(c, "F8D7DA")  # vermelho claro

        add_p(self.doc, "* D4 e D5 sao dimensoes INVERTIDAS (0 = sem risco/premissa; 10 = maximo).", italic=True, size=8, color=DELP_GRAY)

        # Categorias com atencao critica
        if pd.categorias_atencao_critica:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, f"Categorias com score < 5 ({len(pd.categorias_atencao_critica)})", level=2)
            tbl = self.doc.add_table(rows=1 + len(pd.categorias_atencao_critica), cols=3)
            hdrs = ["Cat.", "Score medio", "Comentario"]
            for j, h in enumerate(hdrs):
                c = tbl.rows[0].cells[j]
                set_cell_bg(c, DELP_RED_HEX)
                r = c.paragraphs[0].add_run(h)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.size = Pt(10)
            for i, cat in enumerate(pd.categorias_atencao_critica, start=1):
                tbl.rows[i].cells[0].text = f"[{cat.get('id')}] {cat.get('nome', cat.get('label', ''))}"
                tbl.rows[i].cells[1].text = f"{cat.get('score_medio', 0):.1f}"
                tbl.rows[i].cells[2].text = str(cat.get("nota", cat.get("comentario", "")) or "")[:200]
                for j in range(3):
                    for run in tbl.rows[i].cells[j].paragraphs[0].runs:
                        run.font.size = Pt(9)

        self.doc.add_page_break()

    def _contingencia(self):
        pd = self.pd
        add_heading_delp(self.doc, "6. Calculo de Contingencia", level=1)

        method_label = {
            "soma_impactos_mais_3": "Soma de impactos por categoria + 3% buffer (proposta tipo COMPRA firme)",
            "5_fixo": "Contingencia fixa 5% (estimativa preliminar)",
            "banda_3_8": "Banda 3-8% baseada em D4 ponderado (B2B)",
        }.get(pd.contingencia_metodo, pd.contingencia_metodo)

        add_p(self.doc, f"Metodo aplicado: {method_label}", bold=True, size=11)
        self.doc.add_paragraph()

        # Boxes destacados
        tbl = self.doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        c0 = tbl.rows[0].cells[0]
        set_cell_bg(c0, DELP_RED_HEX)
        p = c0.paragraphs[0]
        r = p.add_run("VALOR\n")
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(10)
        r2 = p.add_run(fmt_brl(pd.contingencia_valor_brl))
        r2.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r2.font.bold = True
        r2.font.size = Pt(18)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        c1 = tbl.rows[0].cells[1]
        set_cell_bg(c1, "1F1F1F")
        p = c1.paragraphs[0]
        r = p.add_run("PERCENTUAL\n")
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(10)
        r2 = p.add_run(fmt_pct(pd.contingencia_percentual))
        r2.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r2.font.bold = True
        r2.font.size = Pt(18)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self.doc.add_paragraph()
        if pd.custo_direto_estimado_brl:
            add_p(self.doc, f"Custo direto estimado: {fmt_brl(pd.custo_direto_estimado_brl)}", size=10, color=DELP_GRAY)

        # Class O fix: warning quando valor BRL pendente
        if pd.contingencia_valor_brl == 0 and pd.contingencia_percentual > 0:
            self.doc.add_paragraph()
            warn_p = self.doc.add_paragraph()
            warn_r = warn_p.add_run(
                "⚠ Valor em R$ pendente: o cálculo definitivo será feito quando a PFP (Planilha de "
                "Formação de Preço) DELP estiver disponível em Z:/ORCAMENTO/. O percentual "
                f"({pd.contingencia_percentual:.2f}%) é o teto calibrado da contingência."
            )
            warn_r.font.size = Pt(10)
            warn_r.font.italic = True
            warn_r.font.color.rgb = DELP_AMBER

        # Breakdown (Class P fix: usar categoria string + impacto_pct do state.json)
        if pd.contingencia_breakdown:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, "Breakdown por categoria (impacto % worst-case)", level=2)
            tbl = self.doc.add_table(rows=1 + len(pd.contingencia_breakdown), cols=4)
            hdrs = ["Flag", "Categoria", "Impacto %", "Descricao"]
            for j, h in enumerate(hdrs):
                c = tbl.rows[0].cells[j]
                set_cell_bg(c, DELP_RED_HEX)
                r = c.paragraphs[0].add_run(h)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.size = Pt(10)
            for i, item in enumerate(pd.contingencia_breakdown, start=1):
                tbl.rows[i].cells[0].text = str(item.get("flag_id", "") or "")
                tbl.rows[i].cells[1].text = str(item.get("categoria", "") or "")
                tbl.rows[i].cells[2].text = f"{item.get('impacto_pct', 0):.1f}%"
                tbl.rows[i].cells[3].text = str(item.get("descricao", "") or "")[:160]
                for j in range(4):
                    for run in tbl.rows[i].cells[j].paragraphs[0].runs:
                        run.font.size = Pt(9)

        self.doc.add_page_break()

    def _alertas_reuniao(self):
        pd = self.pd
        add_heading_delp(self.doc, "7. Alertas para Reuniao de Fechamento (Etapa 13 IT-964)", level=1)

        add_p(self.doc,
              f"Total: {len(pd.alertas_p1)} P1 (criticos) + {len(pd.alertas_p2)} P2 (importantes) + {len(pd.alertas_p3)} P3 (observacoes).",
              size=11)

        for prio, alertas, color_hex, label in [
            (1, pd.alertas_p1, "C00000", "P1 - Criticos (negociar antes de assinatura)"),
            (2, pd.alertas_p2, "FFA500", "P2 - Importantes (acompanhar)"),
            (3, pd.alertas_p3, "1F6FB5", "P3 - Observacoes"),
        ]:
            if not alertas:
                continue
            self.doc.add_paragraph()
            add_heading_delp(self.doc, label, level=2)
            for a in alertas[:11]:
                p = self.doc.add_paragraph(style="List Bullet")
                # Class H fix: alertas são strings formatadas no state.json
                txt = a.get("texto", a.get("label", str(a))) if isinstance(a, dict) else str(a)
                r = p.add_run(txt[:400])
                r.font.size = Pt(10)
                if prio == 1:
                    r.font.color.rgb = DELP_RED

        self.doc.add_page_break()

    def _recomendacao(self):
        pd = self.pd
        add_heading_delp(self.doc, "8. Recomendacao Final e Proximos Passos", level=1)

        # Recomendacao destacada
        rec_color, rec_icon, rec_text = self._rec_visual(pd.recomendacao_geral)
        tbl = self.doc.add_table(rows=1, cols=1)
        cell = tbl.rows[0].cells[0]
        set_cell_bg(cell, self._color_to_hex(rec_color))
        p = cell.paragraphs[0]
        r = p.add_run(f"  {rec_icon}   {rec_text}")
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.bold = True
        r.font.size = Pt(16)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self.doc.add_paragraph()
        if pd.recomendacao_justificativa:
            add_p(self.doc, "Justificativa:", bold=True, size=11)
            add_p(self.doc, pd.recomendacao_justificativa, size=10)

        if pd.proximos_passos:
            self.doc.add_paragraph()
            add_heading_delp(self.doc, "Proximos passos", level=2)
            for i, passo in enumerate(pd.proximos_passos, start=1):
                p = self.doc.add_paragraph()
                r = p.add_run(f"{i}. ")
                r.font.bold = True
                r.font.color.rgb = DELP_RED
                r2 = p.add_run(passo)
                r2.font.size = Pt(10)

        self.doc.add_page_break()

    def _assinaturas(self):
        add_heading_delp(self.doc, "9. Aprovacoes", level=1)
        add_p(self.doc,
              "Este documento foi gerado a partir das analises dos Modos 1, 2 e 3 do sistema SuperAgents Team / Vertical EAV. "
              "Eh uma ferramenta de apoio a decisao do PTC. Toda decisao final e do analista humano responsavel.",
              italic=True, size=10, color=DELP_GRAY)

        self.doc.add_paragraph()
        self.doc.add_paragraph()

        # Class Q fix: preencher nome do analista (passado via --analista flag)
        analista_display = self.pd.analista_ptc if self.pd.analista_ptc and self.pd.analista_ptc != "<a preencher>" else "Nome / CRE / Data"
        roles = [
            ("Analista PTC (autor da analise)", analista_display),
            ("Coordenador Tecnico (revisao tecnica)", "Nome / CRE / Data"),
            ("Diretoria EAV (aprovacao comercial)", "Nome / Cargo / Data"),
        ]
        tbl = self.doc.add_table(rows=len(roles) * 3, cols=1)
        for i, (role, fields) in enumerate(roles):
            r0 = i * 3
            tbl.rows[r0].cells[0].text = ""
            # signature line
            p = tbl.rows[r0].cells[0].paragraphs[0]
            r = p.add_run("_" * 60)
            r.font.color.rgb = DELP_GRAY
            # role
            p = tbl.rows[r0 + 1].cells[0].paragraphs[0]
            r = p.add_run(role)
            r.font.bold = True
            r.font.size = Pt(10)
            r.font.color.rgb = DELP_DARK
            # fields
            p = tbl.rows[r0 + 2].cells[0].paragraphs[0]
            r = p.add_run(fields)
            r.font.size = Pt(9)
            r.font.italic = True
            r.font.color.rgb = DELP_GRAY

    def _rec_visual(self, rec: str) -> tuple:
        """Returns (color, icon, text) for recomendacao."""
        rec = rec.lower()
        if rec in ("apta", "aprovada", "ok"):
            return (DELP_GREEN, "✓", "PROPOSTA APTA — prosseguir com fechamento")
        if rec in ("atencao", "atenção"):
            return (DELP_AMBER, "⚠", "ATENCAO — pendencias materiais a resolver antes do fechamento")
        if rec in ("riscos_materiais", "riscos materiais"):
            return (DELP_RED, "✕", "RISCOS MATERIAIS — re-avaliacao necessaria antes de prosseguir")
        return (DELP_GRAY, "?", f"Recomendacao: {rec.upper()}")

    def _color_to_hex(self, rgb: RGBColor) -> str:
        r, g, b = rgb[0], rgb[1], rgb[2]
        return f"{r:02X}{g:02X}{b:02X}"
