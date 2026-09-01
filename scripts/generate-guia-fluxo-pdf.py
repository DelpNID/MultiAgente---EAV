#!/usr/bin/env python
"""
Gerador do PDF didatico do EAV Piloto

Produz um documento de ~22-26 paginas explicando o fluxo completo do sistema
multiagente EAV para audiencia NAO-TECNICA (analistas PTC, coordenadores,
Diretoria, novos colaboradores).

Cobre: o que e o sistema, conceitos-chave, fluxo completo, cada Modo
em detalhe, onde o humano entra, catalogo de KBs, catalogo de agentes,
glossario e FAQ.

Uso:
    python generate-guia-fluxo-pdf.py --output <path>

Default output: ../docs/EAV-Piloto-Guia-do-Fluxo.pdf
"""

import argparse
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm, inch, mm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, PageBreak, Image, KeepTogether,
    Table, TableStyle, ListFlowable, ListItem,
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

# ============================================================
# CONSTANTES DELP
# ============================================================
DELP_RED = colors.HexColor("#C00000")
DELP_RED_LIGHT = colors.HexColor("#F8D7DA")
DELP_DARK = colors.HexColor("#1F1F1F")
DELP_GRAY = colors.HexColor("#595959")
DELP_LIGHT_GRAY = colors.HexColor("#F2F2F2")
DELP_GREEN = colors.HexColor("#00A86B")
DELP_AMBER = colors.HexColor("#FFA500")
DELP_BLUE = colors.HexColor("#1F6FB5")
DELP_AMBER_LIGHT = colors.HexColor("#FFF3CD")
DELP_GREEN_LIGHT = colors.HexColor("#D4EDDA")

SCRIPT_DIR = Path(__file__).resolve().parent
BUNDLE_ROOT = SCRIPT_DIR.parent
LOGO_PATH = BUNDLE_ROOT / "assets" / "delp-logo.png"

VERSAO_BUNDLE = "v0.3.0"
DATA_DOC = datetime.now().strftime("%Y-%m-%d")
CLASSIFICACAO = "USO INTERNO DELP"


# ============================================================
# STYLES
# ============================================================
def make_styles():
    base = getSampleStyleSheet()
    s = {}

    s["title_cover"] = ParagraphStyle(
        "title_cover", parent=base["Title"],
        fontName="Helvetica-Bold", fontSize=36, leading=42,
        textColor=DELP_RED, alignment=TA_CENTER, spaceAfter=12,
    )
    s["subtitle_cover"] = ParagraphStyle(
        "subtitle_cover", parent=base["Title"],
        fontName="Helvetica", fontSize=18, leading=22,
        textColor=DELP_GRAY, alignment=TA_CENTER, spaceAfter=8,
    )
    s["h1"] = ParagraphStyle(
        "h1", parent=base["Heading1"],
        fontName="Helvetica-Bold", fontSize=20, leading=24,
        textColor=DELP_RED, spaceBefore=12, spaceAfter=10,
        keepWithNext=1,
    )
    s["h2"] = ParagraphStyle(
        "h2", parent=base["Heading2"],
        fontName="Helvetica-Bold", fontSize=14, leading=18,
        textColor=DELP_DARK, spaceBefore=12, spaceAfter=6,
        keepWithNext=1,
    )
    s["h3"] = ParagraphStyle(
        "h3", parent=base["Heading3"],
        fontName="Helvetica-Bold", fontSize=11, leading=14,
        textColor=DELP_RED, spaceBefore=8, spaceAfter=4,
        keepWithNext=1,
    )
    s["body"] = ParagraphStyle(
        "body", parent=base["BodyText"],
        fontName="Helvetica", fontSize=10.5, leading=15,
        textColor=DELP_DARK, alignment=TA_JUSTIFY, spaceAfter=6,
    )
    s["body_indent"] = ParagraphStyle(
        "body_indent", parent=base["BodyText"],
        fontName="Helvetica", fontSize=10, leading=14,
        textColor=DELP_DARK, alignment=TA_JUSTIFY, leftIndent=18, spaceAfter=4,
    )
    s["bullet"] = ParagraphStyle(
        "bullet", parent=base["BodyText"],
        fontName="Helvetica", fontSize=10.5, leading=15,
        textColor=DELP_DARK, leftIndent=18, bulletIndent=6, spaceAfter=3,
    )
    s["callout_title"] = ParagraphStyle(
        "callout_title", parent=base["BodyText"],
        fontName="Helvetica-Bold", fontSize=11, leading=14,
        textColor=colors.white, spaceAfter=4,
    )
    s["callout_body"] = ParagraphStyle(
        "callout_body", parent=base["BodyText"],
        fontName="Helvetica", fontSize=10, leading=13,
        textColor=DELP_DARK, spaceAfter=3,
    )
    s["italic_small"] = ParagraphStyle(
        "italic_small", parent=base["BodyText"],
        fontName="Helvetica-Oblique", fontSize=9, leading=12,
        textColor=DELP_GRAY,
    )
    s["small"] = ParagraphStyle(
        "small", parent=base["BodyText"],
        fontName="Helvetica", fontSize=9, leading=12,
        textColor=DELP_DARK,
    )
    s["mono"] = ParagraphStyle(
        "mono", parent=base["BodyText"],
        fontName="Courier", fontSize=9, leading=12,
        textColor=DELP_DARK,
        backColor=DELP_LIGHT_GRAY,
        borderPadding=4,
    )
    s["toc_line"] = ParagraphStyle(
        "toc_line", parent=base["BodyText"],
        fontName="Helvetica", fontSize=11, leading=18,
        textColor=DELP_DARK, spaceAfter=2,
    )
    s["cover_meta"] = ParagraphStyle(
        "cover_meta", parent=base["BodyText"],
        fontName="Helvetica", fontSize=10, leading=14,
        textColor=DELP_GRAY, alignment=TA_CENTER,
    )

    return s


STYLES = make_styles()


# ============================================================
# CALLOUT BOXES (componentes reutilizaveis)
# ============================================================
def callout_box(title, body, color, color_light, width=16 * cm):
    """Caixa de aviso/destaque com titulo colorido + corpo light."""
    title_para = Paragraph(f"<b>{title}</b>", STYLES["callout_title"])
    body_para = Paragraph(body, STYLES["callout_body"])
    tbl = Table(
        [[title_para], [body_para]],
        colWidths=[width],
        rowHeights=[None, None],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), color),
        ("BACKGROUND", (0, 1), (0, 1), color_light),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBEFORE", (0, 0), (0, -1), 4, color),
    ]))
    return tbl


def info_box(title, body, width=16 * cm):
    return callout_box(title, body, DELP_BLUE, colors.HexColor("#E7F1FA"), width)


def warning_box(title, body, width=16 * cm):
    return callout_box(title, body, DELP_AMBER, DELP_AMBER_LIGHT, width)


def critical_box(title, body, width=16 * cm):
    return callout_box(title, body, DELP_RED, DELP_RED_LIGHT, width)


def success_box(title, body, width=16 * cm):
    return callout_box(title, body, DELP_GREEN, DELP_GREEN_LIGHT, width)


def hitl_gate_box(modo_num, decisao_perguntada, width=16 * cm):
    """Caixa especifica para gates humanos."""
    title = f"🚦 GATE HUMANO — Card Modo {modo_num}"
    body = f"<b>O sistema PARA aqui.</b> Apresenta-se o resumo do Modo {modo_num} para o analista PTC. "
    body += f"O analista decide:<br/>"
    body += "<b>✅ Aprovado</b> — segue para próximo modo<br/>"
    body += "<b>✏️ Ajustar</b> — corrigir tipo de proposta/produto, override de flag, editar premissa<br/>"
    body += "<b>🔁 Re-rodar</b> — re-executar o modo após adicionar documentos ou clarificar inputs<br/>"
    body += "<b>❌ Cancelar</b> — encerrar análise deste projeto<br/><br/>"
    body += f"<i>Pergunta apresentada</i>: \"{decisao_perguntada}\"<br/>"
    body += "Cada decisão gera um audit_event registrado no log de auditoria."
    return callout_box(title, body, DELP_AMBER, DELP_AMBER_LIGHT, width)


# ============================================================
# DIAGRAMA DO FLUXO (ReportLab Drawing)
# ============================================================
def fluxo_diagram(width=17 * cm, height=21 * cm):
    """Diagrama vertical do fluxo: Inputs -> Modo 1 -> ... -> Entregaveis."""
    d = Drawing(width, height)

    # Vamos desenhar caixas em cascata vertical
    box_w = 12 * cm
    box_h = 1.5 * cm
    gap_y = 0.5 * cm

    cx = (width - box_w) / 2  # centro horizontal

    # 8 caixas: Inputs, Modo 1, Card 1, Modo 2, Card 2, Modo 3, Card 3, Modo 4
    items = [
        ("DOCUMENTOS DO CLIENTE (inputs/)", "PDFs, DOCs, XLSX — RFQ original", colors.HexColor("#E7F1FA"), DELP_BLUE, "doc"),
        ("MODO 1 — Checklist & Detecção", "modo1-checklist-extractor + proposal-type-detector", colors.white, DELP_RED, "modo"),
        ("Gate Humano — Card Modo 1", "Analista aprova tipo de proposta e produto detectados", DELP_AMBER_LIGHT, DELP_AMBER, "gate"),
        ("MODO 2 — MASTERPLAN (~70 itens)", "3 paralelos (tech + commercial + specialist) + flagger + redteam", colors.white, DELP_RED, "modo"),
        ("Gate Humano — Card Modo 2", "Analista resolve BLOQUEANTES e premissas críticas", DELP_AMBER_LIGHT, DELP_AMBER, "gate"),
        ("MODO 3 — VD-002 (21 cat × 6 dim)", "modo3-vd002-evaluator + cálculo de contingência", colors.white, DELP_RED, "modo"),
        ("Gate Humano — Card Modo 3", "Analista valida contingência e alertas de fechamento", DELP_AMBER_LIGHT, DELP_AMBER, "gate"),
        ("MODO 4 — Entregáveis", "RTC.docx + VD-002.xlsx + slides.pptx (Office, paleta DELP)", DELP_GREEN_LIGHT, DELP_GREEN, "entrega"),
    ]

    total_h = len(items) * (box_h + gap_y) - gap_y
    y_start = height - 0.3 * cm  # começar do topo

    last_box_center_y = None
    for i, (title, sub, bg, border, kind) in enumerate(items):
        y_top = y_start - i * (box_h + gap_y)
        y_bottom = y_top - box_h
        # caixa
        d.add(Rect(cx, y_bottom, box_w, box_h, fillColor=bg, strokeColor=border, strokeWidth=1.5))
        # titulo
        d.add(String(cx + 0.3 * cm, y_top - 0.55 * cm, title,
                     fontName="Helvetica-Bold", fontSize=10, fillColor=border))
        # subtitulo
        d.add(String(cx + 0.3 * cm, y_top - 1.05 * cm, sub,
                     fontName="Helvetica", fontSize=8, fillColor=DELP_DARK))
        # seta para o proximo
        if i < len(items) - 1:
            arrow_y_top = y_bottom
            arrow_y_bottom = y_bottom - gap_y
            arrow_x = cx + box_w / 2
            d.add(Line(arrow_x, arrow_y_top, arrow_x, arrow_y_bottom + 3, strokeColor=DELP_GRAY, strokeWidth=1.5))
            # arrowhead
            d.add(Polygon(
                [arrow_x - 3, arrow_y_bottom + 4, arrow_x + 3, arrow_y_bottom + 4, arrow_x, arrow_y_bottom - 1],
                fillColor=DELP_GRAY, strokeColor=DELP_GRAY,
            ))

    return d


# ============================================================
# TABELAS HELPERS
# ============================================================
def styled_table(data, col_widths, header_color=DELP_RED, header_text=colors.white, alt_row=True):
    """Tabela com header colorido e alternancia de linhas."""
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("TEXTCOLOR", (0, 0), (-1, 0), header_text),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("ALIGN", (0, 0), (-1, 0), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 1), (-1, -1), DELP_DARK),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.5, DELP_GRAY),
    ]
    if alt_row:
        for i in range(1, len(data)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i), DELP_LIGHT_GRAY))
    t.setStyle(TableStyle(style))
    return t


# ============================================================
# PAGE TEMPLATE (header + footer com logo)
# ============================================================
class GuiaPageTemplate(PageTemplate):
    def __init__(self, id, frames, has_header=True):
        super().__init__(id, frames, onPage=self._on_page)
        self.has_header = has_header
        self.page_w = A4[0]
        self.page_h = A4[1]

    def _on_page(self, canvas, doc):
        canvas.saveState()

        if self.has_header:
            # Header band (red strip top)
            canvas.setFillColor(DELP_RED)
            canvas.rect(0, self.page_h - 1.2 * cm, self.page_w, 1.2 * cm, fill=1, stroke=0)
            # Logo on white badge top-left
            try:
                if LOGO_PATH.exists():
                    canvas.setFillColor(colors.white)
                    canvas.rect(0.5 * cm, self.page_h - 1.1 * cm, 3.2 * cm, 1.0 * cm, fill=1, stroke=0)
                    canvas.drawImage(str(LOGO_PATH), 0.65 * cm, self.page_h - 1.0 * cm,
                                     width=2.9 * cm, height=0.85 * cm,
                                     preserveAspectRatio=True, mask="auto")
            except Exception:
                pass
            # Classificacao right
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica-Bold", 9)
            canvas.drawRightString(self.page_w - 0.6 * cm, self.page_h - 0.8 * cm,
                                   f"CONFIDENCIAL — {CLASSIFICACAO}")

        # Footer band
        canvas.setFillColor(DELP_DARK)
        canvas.rect(0, 0, self.page_w, 0.8 * cm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(0.6 * cm, 0.3 * cm,
                          f"EAV Piloto {VERSAO_BUNDLE}  •  Guia do Fluxo Multiagente  •  DELP Engenharia")
        canvas.drawRightString(self.page_w - 0.6 * cm, 0.3 * cm, f"Página {doc.page}")

        canvas.restoreState()


# ============================================================
# CONTEUDO DO PDF (cada metodo = uma secao)
# ============================================================

class GuiaPDF:
    def __init__(self, output_path: Path):
        self.output_path = output_path
        self.story = []

    def build(self):
        # Frame interna (com margens generosas pra header/footer)
        cover_frame = Frame(
            2.5 * cm, 1.2 * cm,
            A4[0] - 5 * cm, A4[1] - 2.4 * cm,
            id="cover", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        )
        body_frame = Frame(
            2.5 * cm, 1.2 * cm,
            A4[0] - 5 * cm, A4[1] - 2.8 * cm,
            id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        )

        cover_tpl = GuiaPageTemplate("cover", [cover_frame], has_header=False)
        body_tpl = GuiaPageTemplate("body", [body_frame], has_header=True)

        doc = BaseDocTemplate(
            str(self.output_path),
            pagesize=A4,
            pageTemplates=[cover_tpl, body_tpl],
            title="EAV Piloto — Guia do Fluxo Multiagente",
            author="DELP Engenharia",
            subject="Sistema multiagente EAV — explicação do fluxo completo",
        )

        # Capa usa cover_tpl, resto usa body_tpl (via NextPageTemplate)
        from reportlab.platypus.doctemplate import NextPageTemplate
        self._capa()
        self.story.append(NextPageTemplate("body"))
        self.story.append(PageBreak())

        self._sumario()
        self.story.append(PageBreak())
        self._sec_o_que_e()
        self.story.append(PageBreak())
        self._sec_conceitos()
        self.story.append(PageBreak())
        self._sec_fluxo_completo()
        self.story.append(PageBreak())
        self._sec_modo1()
        self.story.append(PageBreak())
        self._sec_modo2()
        self.story.append(PageBreak())
        self._sec_modo3()
        self.story.append(PageBreak())
        self._sec_modo4()
        self.story.append(PageBreak())
        self._sec_hitl()
        self.story.append(PageBreak())
        self._sec_kbs()
        self.story.append(PageBreak())
        self._sec_agentes()
        self.story.append(PageBreak())
        self._sec_glossario()
        self.story.append(PageBreak())
        self._sec_faq()

        doc.build(self.story)

    # --------------------------------------------------------
    # CAPA
    # --------------------------------------------------------
    def _capa(self):
        # Logo no centro-superior
        self.story.append(Spacer(1, 3 * cm))
        if LOGO_PATH.exists():
            img = Image(str(LOGO_PATH), width=6 * cm, height=1.78 * cm)
            img.hAlign = "CENTER"
            self.story.append(img)
        self.story.append(Spacer(1, 1 * cm))

        self.story.append(Paragraph("EAV Piloto", STYLES["title_cover"]))
        self.story.append(Paragraph("Guia do Fluxo Multiagente", STYLES["subtitle_cover"]))
        self.story.append(Spacer(1, 0.3 * cm))
        self.story.append(HRFlowable(width="40%", thickness=2, color=DELP_RED, hAlign="CENTER"))
        self.story.append(Spacer(1, 0.6 * cm))
        self.story.append(Paragraph(
            "Como o sistema analisa propostas industriais RFQ —<br/>"
            "modo a modo, agente por agente, com você no comando.",
            STYLES["cover_meta"]
        ))

        self.story.append(Spacer(1, 4 * cm))

        # Bloco de informações (data, versão, classificação)
        info_data = [
            ["Versão do bundle", VERSAO_BUNDLE],
            ["Data do documento", DATA_DOC],
            ["Vertical / Tenant", "EAV (Engenharia de Aplicações e Vendas) / DELP Engenharia"],
            ["Classificação", f"CONFIDENCIAL — {CLASSIFICACAO}"],
            ["Audiência", "PTC · Coordenação Técnica · Diretoria · Novos colaboradores"],
        ]
        t = Table(info_data, colWidths=[5 * cm, 9 * cm])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("TEXTCOLOR", (0, 0), (0, -1), DELP_RED),
            ("TEXTCOLOR", (1, 0), (1, -1), DELP_DARK),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LINEABOVE", (0, 0), (-1, 0), 0.5, DELP_GRAY),
            ("LINEBELOW", (0, -1), (-1, -1), 0.5, DELP_GRAY),
        ]))
        t.hAlign = "CENTER"
        self.story.append(t)

        self.story.append(Spacer(1, 2 * cm))
        self.story.append(Paragraph(
            "Sistema SuperAgents Team — Vertical EAV piloto<br/>"
            "Plataforma multi-agente para análise de propostas técnico-comerciais",
            STYLES["italic_small"]
        ))

    # --------------------------------------------------------
    # SUMARIO
    # --------------------------------------------------------
    def _sumario(self):
        self.story.append(Paragraph("Sumário", STYLES["h1"]))
        self.story.append(Spacer(1, 0.3 * cm))

        sumario = [
            ("1. O que é o EAV Piloto?", "3"),
            ("2. Conceitos-chave para quem nunca viu o sistema", "4"),
            ("3. O fluxo completo (diagrama)", "5"),
            ("4. Modo 1 — Checklist Documental & Detecção de Tipo", "7"),
            ("5. Modo 2 — MASTERPLAN (Análise Técnico-Comercial)", "9"),
            ("6. Modo 3 — VD-002 (Avaliação Crítica & Contingência)", "12"),
            ("7. Modo 4 — Entregáveis (RTC + VD-002 + Slides)", "14"),
            ("8. Onde o humano entra (HITL — Human in the Loop)", "16"),
            ("9. Knowledge Bases — o conhecimento DELP que os agentes consultam", "17"),
            ("10. Catálogo de agentes (todos os 13)", "18"),
            ("11. Glossário", "20"),
            ("12. Perguntas frequentes (FAQ)", "21"),
        ]

        for title, pg in sumario:
            line = f'{title} <font color="#595959">{". " * (60 - len(title))} {pg}</font>'
            self.story.append(Paragraph(line, STYLES["toc_line"]))

        self.story.append(Spacer(1, 1 * cm))
        self.story.append(info_box(
            "Como ler este documento",
            "Não precisa ser sequencial. Cada Modo (capítulos 4-7) é independente — pode pular direto para o que te interessa. "
            "Se você é novo na DELP, comece pelo capítulo 1 e 2. Se você é PTC e já conhece o EAV manual, pule para o capítulo 3 (fluxo completo) e siga em frente."
        ))

    # --------------------------------------------------------
    # SECAO 1: O QUE E
    # --------------------------------------------------------
    def _sec_o_que_e(self):
        self.story.append(Paragraph("1. O que é o EAV Piloto?", STYLES["h1"]))

        self.story.append(Paragraph(
            "<b>EAV</b> é o setor de <b>Engenharia de Aplicações e Vendas</b> da DELP. "
            "Os profissionais PTC (Proposta Técnico-Comercial) recebem RFQs — pedidos formais de cotação — "
            "de clientes industriais (Petrobras via Saipem, McDermott, Equinor, etc.) e precisam analisar volumes "
            "documentais densos em prazos curtos.",
            STYLES["body"]
        ))

        self.story.append(Paragraph(
            "Uma análise crítica completa envolve:",
            STYLES["body"]
        ))

        bullets = [
            "Inventariar dezenas a centenas de documentos (PDFs, planilhas, desenhos, especificações técnicas)",
            "Identificar lacunas documentais (o que falta? o que o cliente esqueceu de mandar?)",
            "Detectar premissas técnicas implícitas (o que estamos assumindo sem que o cliente tenha dito?)",
            "Cruzar normas técnicas (Petrobras N-XXX, DNV, ASME, AWS, ISO, NACE) com o escopo solicitado",
            "Analisar conflitos contratuais (CGF DELP vs cláusulas do cliente/EPC)",
            "Calcular contingência de forma defensável (% sobre custo direto que cobre riscos)",
            "Preparar Reunião de Fechamento (Etapa 13 IT-964) com alertas para Diretoria",
        ]
        for b in bullets:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

        self.story.append(Paragraph(
            "Esse trabalho consome <b>dias de PTC</b> e tem risco real de:",
            STYLES["body"]
        ))
        riscos = [
            "Documentos críticos passarem despercebidos",
            "Premissas não-explícitas virarem prejuízo na execução",
            "Contradições internas entre Especificação Técnica e Condições Gerais não serem detectadas",
            "Cálculo de contingência variar entre PTCs (cada um aplica método ligeiramente diferente)",
            "Perda de lições aprendidas (cada projeto isolado)",
        ]
        for r in riscos:
            self.story.append(Paragraph(r, STYLES["bullet"], bulletText="•"))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(success_box(
            "A solução do EAV Piloto",
            "O sistema multi-agente faz a <b>análise crítica em horas em vez de dias</b>, com saída padronizada, "
            "rastreável e auditável. <b>NÃO substitui o PTC humano</b> — gera análises estruturadas que o PTC "
            "revisa, ajusta e aprova. Toda decisão final continua sendo do analista."
        ))

        self.story.append(Paragraph(
            "O sistema é dividido em <b>4 modos sequenciais</b> que correspondem ao IT-964 (Instrução de Trabalho "
            "do Fluxograma Comercial EAV) e ao MASTERPLAN da DELP. Cada modo termina com um <b>gate humano</b> — "
            "um ponto de aprovação onde o PTC decide se continua, ajusta ou re-roda.",
            STYLES["body"]
        ))

    # --------------------------------------------------------
    # SECAO 2: CONCEITOS-CHAVE
    # --------------------------------------------------------
    def _sec_conceitos(self):
        self.story.append(Paragraph("2. Conceitos-chave para quem nunca viu o sistema", STYLES["h1"]))

        self.story.append(Paragraph("Agente runtime", STYLES["h3"]))
        self.story.append(Paragraph(
            "Um <b>agente</b> é um especialista virtual treinado para uma função específica. Cada agente tem:",
            STYLES["body"]
        ))
        for b in [
            "Um <b>prompt</b> (instruções escritas em português que dizem o que fazer)",
            "<b>Knowledge bindings</b> (referências a manuais DELP que ele deve consultar)",
            "Um <b>output schema</b> (formato estruturado do que ele deve produzir)",
            "Um <b>versionamento</b> (ex: 0.1.0-draft, 1.0, 1.1) — quando o prompt muda, a versão muda",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))
        self.story.append(Paragraph(
            "Exemplo: <b>modo2-subsea-specialist</b> é um agente especializado em produtos subsea (FLETs, ILTs, "
            "manifolds, jumpers). Ele conhece normas Petrobras N-133, N-2301, DNV-ST-0126, sour service NACE MR0175 e KPIs de homem-hora "
            "típicos do setor (HH/ton 80-350 para subsea).",
            STYLES["body"]
        ))

        self.story.append(Paragraph("Orquestrador", STYLES["h3"]))
        self.story.append(Paragraph(
            "É o Claude Code com quem você conversa em português. Ele <b>não</b> faz a análise técnica diretamente — "
            "ele coordena. Quando você diz \"rode o Modo 1\", o orquestrador:",
            STYLES["body"]
        ))
        for b in [
            "Lê o workflow do Modo 1 (em <i>workflows/workflow-modo1-checklist.md</i>)",
            "Lê os prompts dos agentes necessários (em <i>prompts/</i>)",
            "Despacha cada agente com as instruções e knowledge bindings",
            "Coleta os outputs e salva em <i>analises/modo1/</i>",
            "Apresenta um card de fechamento e aguarda sua decisão",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

        self.story.append(Paragraph("Knowledge Base (KB)", STYLES["h3"]))
        self.story.append(Paragraph(
            "São os <b>manuais oficiais DELP</b> em formato markdown, dentro de <i>knowledge/kb/</i>. "
            "Há 7 KBs canônicas: <b>IT-964</b> (fluxograma comercial), <b>PGQ</b> (processo de elaboração), "
            "<b>VD-002</b> (avaliação crítica 21×6), <b>CGF-DELP</b> (termos gerais de fornecimento), "
            "<b>MASTERPLAN</b> (estrutura das ~70 perguntas), <b>Contexto Técnico-RFQ</b>, <b>Classificação</b>.",
            STYLES["body"]
        ))
        self.story.append(Paragraph(
            "Os agentes <b>consultam</b> essas KBs (não decoram). Quando uma norma é atualizada, basta "
            "atualizar o arquivo da KB que todos os agentes passam a usar a versão nova — sem reescrever prompts.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("HITL (Human in the Loop) — gate humano", STYLES["h3"]))
        self.story.append(Paragraph(
            "Pontos do fluxo onde o sistema <b>PARA</b> e aguarda sua decisão. Após cada Modo, o orquestrador "
            "apresenta um <b>Card</b> com o resumo da análise e quatro opções: Aprovar, Ajustar, Re-rodar, Cancelar.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("Audit trail", STYLES["h3"]))
        self.story.append(Paragraph(
            "Todo evento relevante — início de cada agente, conclusão, sua decisão no gate, ajustes manuais — "
            "é registrado em <i>outputs/audit/&lt;data&gt;/audit-events.jsonl</i>. Permite auditoria depois "
            "(quem decidiu o quê, quando, com que justificativa).",
            STYLES["body"]
        ))

        self.story.append(Paragraph("Cost tracking", STYLES["h3"]))
        self.story.append(Paragraph(
            "Cada execução de agente registra o consumo de tokens (custo da API Anthropic) em "
            "<i>outputs/cost/&lt;data&gt;/cost-events.jsonl</i>. Permite saber exatamente quanto custou cada análise.",
            STYLES["body"]
        ))

    # --------------------------------------------------------
    # SECAO 3: FLUXO COMPLETO
    # --------------------------------------------------------
    def _sec_fluxo_completo(self):
        self.story.append(Paragraph("3. O fluxo completo (diagrama)", STYLES["h1"]))

        self.story.append(Paragraph(
            "O sistema segue um pipeline linear: <b>Documentos → Modo 1 → Modo 2 → Modo 3 → Modo 4</b>. "
            "Após cada Modo há um gate humano (você aprova). O caminho completo gera 3 entregáveis prontos "
            "para Reunião de Fechamento.",
            STYLES["body"]
        ))

        self.story.append(Spacer(1, 0.3 * cm))
        diagram = fluxo_diagram(width=15 * cm, height=18 * cm)
        diagram.hAlign = "CENTER"
        self.story.append(diagram)

        self.story.append(Spacer(1, 0.5 * cm))
        self.story.append(Paragraph(
            "<b>Tempo total</b>: ~30-45 minutos (sem extração de PDFs) ou ~60-90 minutos (com extração completa). "
            "<b>Custo total</b>: ~$5-7 USD (apenas Modos 1-3, que usam LLM) + ~$0,05 (Modo 4 full é Python determinístico). "
            "O sistema pode pausar entre modos — você não precisa ficar olhando enquanto roda.",
            STYLES["body"]
        ))

    # --------------------------------------------------------
    # SECAO 4: MODO 1
    # --------------------------------------------------------
    def _sec_modo1(self):
        self.story.append(Paragraph("4. Modo 1 — Checklist Documental & Detecção de Tipo", STYLES["h1"]))

        self.story.append(Paragraph("Objetivo", STYLES["h2"]))
        self.story.append(Paragraph(
            "Inventariar toda a documentação recebida do cliente, classificar cada documento por <b>status</b> "
            "(Recebido / Pendente / Ilegível) × <b>criticidade</b> (Crítico / Importante / Referência), identificar "
            "lacunas críticas (documentos esperados que não vieram), e detectar de forma automática:",
            STYLES["body"]
        ))
        for b in [
            "<b>Tipo de proposta</b>: <i>estimativa</i> (preliminar), <i>b2b</i> (parcial), ou <i>compra</i> (firme)",
            "<b>Tipo de produto</b>: <i>subsea</i> (offshore tubulado), <i>vasos</i> (ASME BPVC), ou <i>estruturas</i> (AWS D1.1)",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

        self.story.append(Paragraph("Agentes envolvidos", STYLES["h2"]))
        modo1_agentes = [
            ["Agente", "Função", "Quando"],
            ["pdf-extractor", "Converte PDFs/DOCX em texto (.md) para os outros agentes poderem ler. Opcional.", "Apenas se houver binários sem extração prévia"],
            ["modo1-checklist-extractor", "O 'inventariante'. Lê todos os arquivos em <i>inputs/</i> e produz a matriz 3×3.", "Sempre"],
            ["proposal-type-detector", "Classifica a proposta em 2 dimensões (tipo + produto) com nível de confiança.", "Sempre"],
        ]
        modo1_agentes = [[Paragraph(c, STYLES["small"]) for c in row] for row in modo1_agentes]
        t = styled_table(modo1_agentes, col_widths=[4.5 * cm, 7.5 * cm, 4 * cm])
        self.story.append(t)

        self.story.append(Paragraph("Knowledge Bases consultadas", STYLES["h2"]))
        kbs_modo1 = [
            ["KB", "Função"],
            ["DELP-KB-01 (IT-964)", "Fluxograma comercial EAV — define o que cada etapa deve produzir"],
            ["DELP-KB-05 §1-2 (MASTERPLAN)", "Identificação + Escopo — define quais documentos uma proposta tipicamente traz"],
            ["DELP-KB-07 (Classificação)", "Decision trees para classificar tipo de proposta e produto"],
        ]
        kbs_modo1 = [[Paragraph(c, STYLES["small"]) for c in row] for row in kbs_modo1]
        self.story.append(styled_table(kbs_modo1, col_widths=[5.5 * cm, 10.5 * cm]))

        self.story.append(Paragraph("O que é produzido", STYLES["h2"]))
        outputs_modo1 = [
            ["Arquivo", "Conteúdo"],
            ["analises/modo1/checklist-documental.md", "Matriz 3×3 + contagens (Σ por linha e coluna) + lacunas críticas com proposed_action"],
            ["analises/modo1/tipo-detectado.json", "proposal_type + product_type + confiança + sinais textuais + ambiguidades"],
        ]
        outputs_modo1 = [[Paragraph(c, STYLES["small"]) for c in row] for row in outputs_modo1]
        self.story.append(styled_table(outputs_modo1, col_widths=[6 * cm, 10 * cm]))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(hitl_gate_box(
            1,
            "Aprovado para Modo 2? Ou ajustar tipo / re-rodar com mais documentos?"
        ))

        self.story.append(Paragraph(
            "<b>Tempo típico</b>: 5-10 min (modo degradado, sem extração PDF) · "
            "<b>Custo típico</b>: ~$0,50 USD",
            STYLES["italic_small"]
        ))

    # --------------------------------------------------------
    # SECAO 5: MODO 2
    # --------------------------------------------------------
    def _sec_modo2(self):
        self.story.append(Paragraph("5. Modo 2 — MASTERPLAN (Análise Técnico-Comercial)", STYLES["h1"]))

        self.story.append(Paragraph("Objetivo", STYLES["h2"]))
        self.story.append(Paragraph(
            "Realizar a análise completa do MASTERPLAN (11 seções, ~70 perguntas técnico-comercial-logísticas) "
            "aplicando o <b>modelo de 3 estados</b> (CONFIRMADO / PREMISSA / NAO_IDENTIFICADO) e <b>3 flags</b> "
            "(BLOQUEANTE / RELEVANTE / OBSERVAÇÃO). Inclui rascunho do VD-002 §1-9 e auditoria adversarial.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("Modelo de 3 estados", STYLES["h2"]))
        estados = [
            ["Estado", "Significado", "Confiança", "Source obrigatório?"],
            ["CONFIRMADO", "Extraído do documento + verificável", "≥ 0,85", "Sim — doc + página citada"],
            ["PREMISSA", "Inferido baseado em padrão DELP ou KB", "0,5 a 0,85", "Sim — KB-ref ou pattern"],
            ["NAO_IDENTIFICADO", "Ausente após busca exaustiva", "< 0,5", "Não, mas precisa proposed_action"],
        ]
        estados = [[Paragraph(c, STYLES["small"]) for c in row] for row in estados]
        self.story.append(styled_table(estados, col_widths=[3.5 * cm, 6 * cm, 2.5 * cm, 4 * cm]))

        self.story.append(Paragraph("Flags transversais", STYLES["h2"]))
        flags = [
            ["Flag", "Significado", "Tratamento"],
            ["🔴 BLOQUEANTE", "Proposta NÃO prossegue sem resolver", "Top 5; analista DEVE responder no Card"],
            ["🟡 RELEVANTE", "Afeta proposta mas não bloqueia", "Top 10; revisão opcional"],
            ["🔵 OBSERVAÇÃO", "Registrar para o RTC", "Lista compacta; vai para o relatório"],
        ]
        flags = [[Paragraph(c, STYLES["small"]) for c in row] for row in flags]
        self.story.append(styled_table(flags, col_widths=[3.5 * cm, 6.5 * cm, 6 * cm]))

        self.story.append(Paragraph("Agentes envolvidos — 3 paralelos + 2 sequenciais", STYLES["h2"]))
        self.story.append(Paragraph(
            "O Modo 2 é o mais complexo. Roda <b>3 especialistas em paralelo</b> (cada um cobre uma fatia do MASTERPLAN) e depois "
            "<b>2 agentes sequenciais</b> para consolidar e auditar.",
            STYLES["body"]
        ))

        modo2_agentes = [
            ["Agente", "Cobertura MASTERPLAN", "Quando"],
            ["modo2-tech-engineer", "§1 Identificação · §2 Escopo · §3 Normas", "Sempre (paralelo)"],
            ["modo2-commercial-log", "§9 Logística · §10 Comercial", "Sempre (paralelo)"],
            ["modo2-subsea-specialist", "§4-8 com profundidade subsea (N-133, DNV, sour service, X65, cladding, PWHT)", "Se product_type = subsea (paralelo)"],
            ["modo2-vasos-specialist", "§4-8 com profundidade vasos (ASME BPVC Sec VIII, U-stamp, fadiga)", "Se product_type = vasos (paralelo)"],
            ["modo2-estruturas-specialist", "§4-8 com profundidade estruturas (AWS D1.1, ASTM A36/A572, galvanização)", "Se product_type = estruturas (paralelo)"],
            ["modo2-riscos-flagger", "§11 Riscos + consolidação de flags + draft VD-002 §1-9", "Sempre (sequencial, após os 3 paralelos)"],
            ["modo2-redteam", "Auditoria adversarial: contradições, premissas frouxas, hallucinations", "Sempre (sequencial, último)"],
        ]
        modo2_agentes = [[Paragraph(c, STYLES["small"]) for c in row] for row in modo2_agentes]
        self.story.append(styled_table(modo2_agentes, col_widths=[5 * cm, 7 * cm, 4 * cm]))

        self.story.append(Paragraph("Por que rodar 3 agentes em paralelo?", STYLES["h3"]))
        self.story.append(Paragraph(
            "Performance + especialização. Cada agente foca em uma camada (técnica, comercial, ou específica do produto). "
            "Rodando em paralelo, os 3 outputs ficam prontos quase no mesmo tempo de um único agente — economia de wall-clock real "
            "que viabiliza análise em horas, não dias.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("O que é o red-team?", STYLES["h3"]))
        self.story.append(Paragraph(
            "É um agente <b>adversarial</b>: a tarefa dele é <b>atacar</b> a análise produzida pelos outros 4. "
            "Procura contradições, premissas mal-justificadas, NAO_IDENTIFICADO sem proposed_action, IDs inventados, "
            "excerpts hallucinados. Quando flagger e red-team são bem afinados, falsos positivos caem para zero.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("O que é produzido", STYLES["h2"]))
        outputs_modo2 = [
            ["Arquivo", "Conteúdo"],
            ["analises/modo2/tech-engineer.md", "Itens §1-3 (Identificação + Escopo + Normas) com 3-estado + flags"],
            ["analises/modo2/commercial-log.md", "Itens §9-10 (Logística + Comercial) + identificação de conflitos CGF"],
            ["analises/modo2/<product>-specialist.md", "Itens §4-8 com profundidade técnica do produto"],
            ["analises/modo2/riscos-flagger.md", "§11 Riscos + flags consolidados (tabela) + cgf_conflitos + VD-002 §1-9 draft"],
            ["analises/modo2/redteam.md", "Patches identificados (contradições, premissas frouxas, IDs inválidos)"],
        ]
        outputs_modo2 = [[Paragraph(c, STYLES["small"]) for c in row] for row in outputs_modo2]
        self.story.append(styled_table(outputs_modo2, col_widths=[6.5 * cm, 9.5 * cm]))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(hitl_gate_box(
            2,
            "Aprovado para Modo 3? Ou ajustar premissas / responder NAO_IDENTIFICADO antes de seguir?"
        ))

        self.story.append(Paragraph(
            "<b>Tempo típico</b>: 15-25 min · <b>Custo típico</b>: ~$3-4 USD (o mais caro dos modos)",
            STYLES["italic_small"]
        ))

    # --------------------------------------------------------
    # SECAO 6: MODO 3
    # --------------------------------------------------------
    def _sec_modo3(self):
        self.story.append(Paragraph("6. Modo 3 — VD-002 (Avaliação Crítica & Contingência)", STYLES["h1"]))

        self.story.append(Paragraph("Objetivo", STYLES["h2"]))
        self.story.append(Paragraph(
            "Aplicar o instrumento <b>VD-002 Rev28</b> da DELP: avaliar a proposta em <b>21 categorias × 6 dimensões "
            "= 126 scores</b>, calcular contingência financeira por método específico ao tipo de proposta, e produzir "
            "a lista de alertas para a Reunião de Fechamento (Etapa 13 IT-964).",
            STYLES["body"]
        ))

        self.story.append(Paragraph("As 21 categorias", STYLES["h2"]))
        cats_text = (
            "<b>Identificação</b>: 1. Projeto · 2. Cliente<br/>"
            "<b>Técnico</b>: 3. ETs · 4. Materiais · 5. Soldagem · 6. END · 7. Pintura · 8. Documentação<br/>"
            "<b>Comercial/Logística</b>: 9. Logística · 10. INCOTERM · 11. Pagamento · 12. Garantia · 13. Multa · 14. Performance Bond<br/>"
            "<b>Operacional</b>: 15. Schedule · 16. Recursos · 17. Subcontratação · 18. Terceirização · 19. Importação/Câmbio<br/>"
            "<b>Riscos</b>: 20. Riscos Externos · 21. Riscos Internos"
        )
        self.story.append(Paragraph(cats_text, STYLES["body"]))

        self.story.append(Paragraph("As 6 dimensões (cada categoria recebe 6 scores)", STYLES["h2"]))
        dims = [
            ["Dimensão", "Significado", "Escala"],
            ["D1 Clareza", "Quão clara está a informação na proposta cliente?", "0 (obscuro) → 10 (claro)"],
            ["D2 Completude", "Quão completa está a documentação?", "0 (zero) → 10 (todos os items)"],
            ["D3 Consistência", "Há contradições internas?", "0 (muitas) → 10 (nenhuma)"],
            ["D4 Risco ⚠", "Quanto risco a categoria representa? (INVERTIDA)", "0 (sem risco) → 10 (máximo)"],
            ["D5 Premissa ⚠", "Quanto está sendo assumido? (INVERTIDA)", "0 (tudo confirmado) → 10 (tudo premissa)"],
            ["D6 Impacto", "Qual o impacto monetário se a categoria falhar?", "Baixo / Médio / Alto"],
        ]
        dims = [[Paragraph(c, STYLES["small"]) for c in row] for row in dims]
        self.story.append(styled_table(dims, col_widths=[3 * cm, 9 * cm, 4 * cm]))

        self.story.append(Paragraph("Cálculo de contingência (varia por tipo de proposta)", STYLES["h2"]))
        cont_data = [
            ["Tipo de proposta", "Método", "Fórmula"],
            ["Estimativa", "Fixo 5%", "Contingência = 5% sobre custo direto"],
            ["B2B", "Banda 3-8%", "Σ(D4 × pesos categoria) → clamp(3, 8) %"],
            ["Compra (firme)", "Soma de impactos + 3%", "Σ impactos BRL por categoria + 3% buffer sobre custo direto"],
        ]
        cont_data = [[Paragraph(c, STYLES["small"]) for c in row] for row in cont_data]
        self.story.append(styled_table(cont_data, col_widths=[3.5 * cm, 3.5 * cm, 9 * cm]))

        self.story.append(Paragraph("Agente envolvido", STYLES["h2"]))
        self.story.append(Paragraph(
            "<b>modo3-vd002-evaluator</b> — agente único que lê os 5 outputs do Modo 2 + outputs do Modo 1, "
            "atribui os 126 scores justificadamente, calcula contingência e produz os alertas P1/P2/P3 para "
            "Reunião de Fechamento.",
            STYLES["body"]
        ))

        self.story.append(Paragraph("KBs consultadas", STYLES["h2"]))
        kbs3 = [
            ["KB", "Função"],
            ["DELP-KB-03 (VD-002 Rev28)", "Modelo completo de 21×6, escalas, calibração"],
            ["DELP-KB-07 (Classificação)", "Fórmulas de contingência por tipo de proposta"],
            ["DELP-KB-01 §13 (IT-964)", "Etapa 13 — Reunião de Fechamento (formato de alertas)"],
        ]
        kbs3 = [[Paragraph(c, STYLES["small"]) for c in row] for row in kbs3]
        self.story.append(styled_table(kbs3, col_widths=[5.5 * cm, 10.5 * cm]))

        self.story.append(Paragraph("O que é produzido", STYLES["h2"]))
        out3 = [
            ["Arquivo", "Conteúdo"],
            ["analises/modo3/vd002.md", "126 scores + médias por dimensão + cálculo de contingência detalhado + alertas P1/P2/P3 + recomendação geral (apta / atenção / riscos_materiais)"],
        ]
        out3 = [[Paragraph(c, STYLES["small"]) for c in row] for row in out3]
        self.story.append(styled_table(out3, col_widths=[6 * cm, 10 * cm]))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(hitl_gate_box(
            3,
            "Aprovado para gerar entregáveis (Modo 4)? Cálculo de contingência defensável? Alertas estão claros?"
        ))

        self.story.append(Paragraph(
            "<b>Tempo típico</b>: 5-10 min · <b>Custo típico</b>: ~$1,50 USD",
            STYLES["italic_small"]
        ))

    # --------------------------------------------------------
    # SECAO 7: MODO 4
    # --------------------------------------------------------
    def _sec_modo4(self):
        self.story.append(Paragraph("7. Modo 4 — Entregáveis (RTC + VD-002 + Slides)", STYLES["h1"]))

        self.story.append(Paragraph(
            "Após Modo 3 aprovado, o sistema consolida tudo em entregáveis prontos para distribuição. "
            "<b>Duas variantes</b>: MVP (rápido, markdown) e full (production-grade, Office com identidade visual DELP).",
            STYLES["body"]
        ))

        self.story.append(Paragraph("Modo 4-MVP — preview rápido em markdown", STYLES["h2"]))
        self.story.append(Paragraph(
            "Indicado para <b>preview iterativo</b> durante a análise. Gera 3 arquivos legíveis em qualquer editor "
            "de texto, prontos para copiar/colar conteúdo:",
            STYLES["body"]
        ))
        mvp = [
            ["Arquivo", "Conteúdo", "Para que serve"],
            ["RTC-resumo-executivo.md", "Resumo de 11 seções, 2-3 páginas, leitura em 5 min", "Esboço rápido para revisão"],
            ["VD-002-matriz-21x6.csv", "Planilha simples (abre em Excel/Sheets)", "Análise de dados ad-hoc"],
            ["reuniao-fechamento-slides.md", "Slides em Markdown (Marp/Pandoc-ready)", "Preview de mensagens-chave"],
        ]
        mvp = [[Paragraph(c, STYLES["small"]) for c in row] for row in mvp]
        self.story.append(styled_table(mvp, col_widths=[5 * cm, 7 * cm, 4 * cm]))
        self.story.append(Paragraph(
            "Tempo: 2-3 min · Custo: ~$0,50 USD · Agente: <b>modo4-entregaveis-mvp</b>",
            STYLES["italic_small"]
        ))

        self.story.append(Paragraph("Modo 4 full — entregáveis Office production-grade", STYLES["h2"]))
        self.story.append(Paragraph(
            "Indicado para <b>shipment real</b> (cliente / Diretoria / Reunião de Fechamento). Gera 3 arquivos "
            "Office editáveis com identidade DELP (paleta <b>#C00000</b>, classificação CONFIDENCIAL, logo embedado).",
            STYLES["body"]
        ))
        full = [
            ["Arquivo", "Conteúdo", "Para quem"],
            ["RTC-resumo-tecnico-comercial.docx", "~12 páginas Word: Capa branded + Sumário Executivo + Tipo + Checklist + MASTERPLAN + VD-002 + Contingência + Alertas + Recomendação + Assinaturas", "Coordenação Técnica + Diretoria"],
            ["VD-002-analise-critica-orcamento.xlsx", "6 abas Excel: Dashboard + Matriz 21×6 (conditional formatting) + Items + Flags (auto-filter) + CGF Conflitos + Contingência + Alertas", "PTC para trabalhar / simular cenários"],
            ["reuniao-fechamento.pptx", "11 slides PowerPoint (16:9): Capa full-bleed + Tipo + Checklist + MASTERPLAN + Top BLOQUEANTES + CGF + Radar VD-002 + Contingência + Alertas P1 + Recomendação + Próximos Passos", "Reunião de Fechamento (Etapa 13 IT-964)"],
        ]
        full = [[Paragraph(c, STYLES["small"]) for c in row] for row in full]
        self.story.append(styled_table(full, col_widths=[5 * cm, 8 * cm, 3 * cm]))
        self.story.append(Paragraph(
            "Tempo: <b>15 segundos</b> · Custo: ~$0,05 USD · Agente orquestrador: <b>modo4-entregaveis-full</b> · "
            "Script: <b>scripts/generate-entregaveis.py</b> (Python determinístico — python-docx + openpyxl + python-pptx)",
            STYLES["italic_small"]
        ))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(success_box(
            "Por que Modo 4 full é tão mais rápido e barato?",
            "Modo 4 full é <b>determinístico</b>: um script Python lê os outputs dos Modos 1+2+3 e renderiza diretamente "
            "para .docx/.xlsx/.pptx. Não usa LLM (Anthropic API) para gerar o conteúdo dos arquivos — só para orquestrar. "
            "Por isso: 12× mais rápido e 40× mais barato que o MVP, com qualidade visual superior."
        ))

    # --------------------------------------------------------
    # SECAO 8: HITL
    # --------------------------------------------------------
    def _sec_hitl(self):
        self.story.append(Paragraph("8. Onde o humano entra (HITL — Human in the Loop)", STYLES["h1"]))

        self.story.append(Paragraph(
            "O sistema é <b>colaborativo</b>, não autônomo. Há 4 momentos onde o analista PTC obrigatoriamente entra:",
            STYLES["body"]
        ))

        gates = [
            ["Gate", "Quando", "O que decidir"],
            ["Card Modo 1", "Após inventário documental + detecção de tipo", "Tipo de proposta e produto estão corretos? Lacunas críticas são aceitáveis para seguir?"],
            ["Card Modo 2", "Após MASTERPLAN completo (3 paralelos + flagger + redteam)", "BLOQUEANTES foram resolvidos? Premissas estão razoáveis? Alguma contradição precisa de ajuste?"],
            ["Card Modo 3", "Após VD-002 21×6 + cálculo de contingência", "Contingência é defensável? Alertas para Reunião estão completos? Recomendação geral procede?"],
            ["Inspeção Modo 4", "Após entregáveis gerados", "Arquivos Office estão visualmente OK? Algum ajuste antes de distribuir?"],
        ]
        gates = [[Paragraph(c, STYLES["small"]) for c in row] for row in gates]
        self.story.append(styled_table(gates, col_widths=[3 * cm, 5 * cm, 8 * cm]))

        self.story.append(Paragraph("Decisões disponíveis em cada gate", STYLES["h2"]))
        for b in [
            "<b>✅ Aprovado</b> — segue para o próximo modo",
            "<b>✏️ Ajustar</b> — analista corrige proposal_type/product_type manualmente, sobrescreve uma flag, edita uma premissa ou responde a um NAO_IDENTIFICADO. Cada override gera um <i>audit_event</i> rastreável",
            "<b>🔁 Re-rodar</b> — analista adiciona documentos faltantes em <i>inputs/</i> e pede re-execução do modo. O sistema vai re-rodar apenas os agentes afetados (idempotência)",
            "<b>❌ Cancelar</b> — encerrar análise deste projeto",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

        self.story.append(Paragraph("Onde mais o humano intervém (informalmente)", STYLES["h2"]))
        for b in [
            "Antes do Modo 1: decidir se roda <i>pdf-extractor</i> (custa mais mas dá análise mais profunda) ou pula (mais barato, classificação por filenames)",
            "Durante: pode interromper a qualquer momento se notar comportamento estranho",
            "Após Modo 4: pode editar manualmente os arquivos .docx/.xlsx/.pptx (são editáveis em Office padrão) — adicionar logo customizado, assinatura digital, observações executivas adicionais",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

        self.story.append(Spacer(1, 0.2 * cm))
        self.story.append(critical_box(
            "Princípio inegociável",
            "<b>O analista PTC é o responsável final pela proposta.</b> O sistema é uma ferramenta de apoio à decisão — "
            "produz análise estruturada, identifica riscos, calcula contingência defensável — mas <b>nunca</b> envia "
            "nada para o cliente / Diretoria sem aprovação humana explícita. Todo o audit trail existe justamente para "
            "registrar quem aprovou o quê, quando."
        ))

    # --------------------------------------------------------
    # SECAO 9: KBs
    # --------------------------------------------------------
    def _sec_kbs(self):
        self.story.append(Paragraph("9. Knowledge Bases — o conhecimento DELP que os agentes consultam", STYLES["h1"]))

        self.story.append(Paragraph(
            "As <b>7 Knowledge Bases (KBs)</b> são manuais oficiais DELP em formato markdown, armazenados em "
            "<i>knowledge/kb/</i> dentro do bundle. Os agentes runtime as consultam dinamicamente quando precisam "
            "(via <i>knowledge_bindings</i> declarados em cada prompt).",
            STYLES["body"]
        ))

        kbs = [
            ["KB", "Nome completo", "Função", "Usada por"],
            ["DELP-KB-01", "IT-964 — Fluxograma Comercial EAV (Rev 01)", "Define as 13 etapas do processo comercial. Etapa 13 = Reunião de Fechamento.", "Modos 1, 3, 4"],
            ["DELP-KB-02", "PGQ-7.2.2-01 — Elaboração de Propostas (Rev 31)", "Processo de qualidade para elaboração e análise crítica de propostas.", "Modo 2"],
            ["DELP-KB-03", "VD-002 — Análise Crítica de Orçamentos (Rev 28)", "Modelo 21×6 para avaliação crítica. Define escalas, calibração, fórmulas.", "Modos 2 (preview), 3 (completo)"],
            ["DELP-KB-04", "CGF-DELP — General Supply Terms (v1 2023, EN)", "Termos gerais de fornecimento DELP. Usado para identificar conflitos com EPC/cliente.", "Modo 2 (commercial-log + flagger)"],
            ["DELP-KB-05", "MASTERPLAN — Análise Documentação Orçamentária (Rev 00)", "Estrutura das ~70 perguntas em 11 seções que o Modo 2 cobre.", "Modos 1, 2 (todos os agentes)"],
            ["DELP-KB-06", "Contexto Técnico-RFQ DELP", "Conhecimento técnico DELP por produto: normas, KPIs HH/ton, padrões.", "Modo 2 (specialists)"],
            ["DELP-KB-07", "Classificação de Propostas — Tipos & Regras", "Decision trees para classificar proposal_type e product_type. Fórmulas de contingência.", "Modos 1, 3"],
        ]
        kbs = [[Paragraph(c, STYLES["small"]) for c in row] for row in kbs]
        self.story.append(styled_table(kbs, col_widths=[2.5 * cm, 4 * cm, 6.5 * cm, 3 * cm]))

        self.story.append(Paragraph("Como atualizar uma KB", STYLES["h2"]))
        self.story.append(Paragraph(
            "Quando uma norma é atualizada (ex: VD-002 sai do Rev28 para Rev29), basta a equipe de engenharia DELP "
            "substituir o arquivo <i>knowledge/kb/DELP-KB-03_VD-002_Rev29.md</i> e bumpar a versão no <i>manifest.yaml</i>. "
            "Nenhum prompt precisa ser reescrito — os agentes <b>consultam</b>, não decoram.",
            STYLES["body"]
        ))

    # --------------------------------------------------------
    # SECAO 10: AGENTES
    # --------------------------------------------------------
    def _sec_agentes(self):
        self.story.append(Paragraph("10. Catálogo de agentes (todos os 13)", STYLES["h1"]))

        self.story.append(Paragraph(
            "Cada agente vive como um arquivo <i>.md</i> em <i>prompts/</i> do bundle. Versionados independentemente. "
            "Quando o prompt muda, a versão muda (ex: 0.1.0-draft → 0.1.1 → 1.0). O número da versão aparece no "
            "frontmatter de cada output (rastreabilidade total: você sabe qual versão do agente produziu qual saída).",
            STYLES["body"]
        ))

        agentes = [
            ["#", "Agente", "Tipo", "Função"],
            ["1", "pdf-extractor", "Pré-processador", "Extrai texto de PDFs/DOCX para .md (opcional, condicional)"],
            ["2", "modo1-checklist-extractor", "Inventariante", "Lê inputs/, classifica em matriz 3×3, identifica lacunas"],
            ["3", "proposal-type-detector", "Classificador", "Detecta tipo de proposta e produto + confiança + sinais"],
            ["4", "modo2-tech-engineer", "Analista (paralelo)", "Cobre §1-3 MASTERPLAN (Identificação · Escopo · Normas)"],
            ["5", "modo2-commercial-log", "Analista (paralelo)", "Cobre §9-10 (Logística · Comercial) + detecta conflitos CGF"],
            ["6", "modo2-subsea-specialist", "Especialista (paralelo)", "§4-8 com profundidade subsea (N-133, DNV, NACE)"],
            ["7", "modo2-vasos-specialist", "Especialista (paralelo)", "§4-8 com profundidade vasos (ASME BPVC Sec VIII)"],
            ["8", "modo2-estruturas-specialist", "Especialista (paralelo)", "§4-8 com profundidade estruturas (AWS D1.1)"],
            ["9", "modo2-riscos-flagger", "Consolidador (sequencial)", "§11 Riscos + flags consolidados + VD-002 §1-9 draft"],
            ["10", "modo2-redteam", "Auditor adversarial (sequencial)", "Ataca a análise, busca contradições e premissas frouxas"],
            ["11", "modo3-vd002-evaluator", "Avaliador (único)", "21×6 = 126 scores + contingência + alertas Reunião de Fechamento"],
            ["12", "modo4-entregaveis-mvp", "Gerador rápido (LLM)", "Produz 3 entregáveis em markdown (preview iterativo)"],
            ["13", "modo4-entregaveis-full", "Orquestrador determinístico", "Invoca script Python que produz 3 entregáveis Office com paleta DELP"],
        ]
        agentes = [[Paragraph(c, STYLES["small"]) for c in row] for row in agentes]
        self.story.append(styled_table(agentes, col_widths=[0.8 * cm, 4.5 * cm, 3.5 * cm, 7.2 * cm]))

        self.story.append(Paragraph("Tipos de agentes — taxonomia", STYLES["h2"]))
        for b in [
            "<b>Pré-processador</b>: agente opcional que prepara dados (extração de PDF/DOCX). Não bloqueia o pipeline se falhar.",
            "<b>Inventariante / Classificador</b>: agentes do Modo 1 que estruturam a documentação.",
            "<b>Analista (paralelo)</b>: agente que cobre uma fatia do MASTERPLAN e roda simultaneamente com outros. Output independente.",
            "<b>Especialista (paralelo)</b>: agente de produto (subsea, vasos, estruturas). Roda em paralelo aos analistas, condicional ao tipo de produto.",
            "<b>Consolidador (sequencial)</b>: aguarda os paralelos terminarem para agregar, dedup e prioritizar.",
            "<b>Auditor adversarial (sequencial)</b>: ataca a análise consolidada para encontrar fraquezas antes do humano olhar.",
            "<b>Avaliador (único)</b>: roda sozinho, consome todos os outputs anteriores.",
            "<b>Gerador rápido (LLM)</b>: agente LLM que produz markdown rapidamente.",
            "<b>Orquestrador determinístico</b>: agente leve que apenas invoca script Python (sem LLM gerar conteúdo dos arquivos).",
        ]:
            self.story.append(Paragraph(b, STYLES["bullet"], bulletText="•"))

    # --------------------------------------------------------
    # SECAO 11: GLOSSARIO
    # --------------------------------------------------------
    def _sec_glossario(self):
        self.story.append(Paragraph("11. Glossário", STYLES["h1"]))

        termos = [
            ("Agent runtime", "Agente do produto (vive em <i>prompts/</i>); produz outputs estruturados"),
            ("Audit trail", "Trilha completa de eventos (início/fim de agente, decisões humanas) em JSONL"),
            ("BLOQUEANTE", "Flag de severidade máxima — a proposta não prossegue sem resolver"),
            ("Bundle", "A pasta <i>eav-piloto/</i> distribuível ao analista (auto-contida)"),
            ("Card", "Resumo apresentado ao analista no fim de cada modo, com 4 opções de decisão"),
            ("CGF-DELP", "Condições Gerais de Fornecimento DELP — o contrato-padrão"),
            ("Contingência", "% (ou valor BRL) adicionado ao preço para cobrir riscos identificados"),
            ("CONFIRMADO", "Estado de item extraído do documento + verificável (com source)"),
            ("ETs", "Especificações Técnicas (anexos da proposta cliente)"),
            ("Etapa 13", "Reunião de Fechamento — etapa final do IT-964"),
            ("FLET", "Flowline End Termination — peça subsea"),
            ("HITL", "Human-In-The-Loop — gate humano de aprovação"),
            ("ILT", "In-Line Tee — peça subsea (T inline)"),
            ("Idempotência", "Re-executar com mesmos inputs gera mesmo output (sem dobrar custo)"),
            ("IT-964", "Instrução de Trabalho do Fluxograma Comercial EAV"),
            ("Knowledge Bindings", "Lista de KBs que um agente declara consultar (no frontmatter do prompt)"),
            ("LLM", "Large Language Model — a 'inteligência' por trás dos agentes (Anthropic Claude)"),
            ("MASTERPLAN", "Instrumento DELP com 11 seções e ~70 perguntas para análise de proposta"),
            ("NAO_IDENTIFICADO", "Estado de item ausente após busca exaustiva (precisa proposed_action)"),
            ("Orquestrador", "O Claude com quem você conversa em português; coordena os agentes"),
            ("Paralelo", "Múltiplos agentes rodando ao mesmo tempo (não esperam um pelo outro)"),
            ("PGQ", "Procedimento de Gestão da Qualidade DELP"),
            ("PREMISSA", "Estado de item inferido (não-confirmado) com justificativa explícita"),
            ("Prompt", "Instruções do agente em português (vivem em <i>prompts/&lt;agente&gt;.md</i>)"),
            ("PTC", "Proposta Técnico-Comercial (e o profissional que a elabora)"),
            ("Red-team", "Agente adversarial que tenta achar erros na análise"),
            ("RFQ", "Request for Quotation — pedido formal de cotação do cliente"),
            ("RTC", "Resumo Técnico-Comercial — entregável principal do Modo 4"),
            ("Sequencial", "Agente que só roda depois que outros terminam"),
            ("Source", "Citação obrigatória da origem (doc + página) de um item CONFIRMADO"),
            ("VD-002", "Instrumento DELP de avaliação crítica em 21 categorias × 6 dimensões"),
            ("Workflow", "Descrição do fluxo de um modo (DAG em markdown em <i>workflows/</i>)"),
        ]

        gloss_data = [["Termo", "Definição"]] + [[t, d] for t, d in termos]
        gloss_data = [[Paragraph(c, STYLES["small"]) for c in row] for row in gloss_data]
        self.story.append(styled_table(gloss_data, col_widths=[4 * cm, 12 * cm]))

    # --------------------------------------------------------
    # SECAO 12: FAQ
    # --------------------------------------------------------
    def _sec_faq(self):
        self.story.append(Paragraph("12. Perguntas frequentes (FAQ)", STYLES["h1"]))

        faqs = [
            (
                "Posso confiar 100% no que o sistema produz?",
                "<b>Não.</b> O sistema é uma ferramenta de apoio à decisão. Toda análise deve ser revisada pelo PTC. "
                "Há agentes (red-team) que atacam adversarialmente a análise para reduzir erros, mas isso não substitui "
                "o julgamento humano. Em propostas de alto valor / complexidade, peça revisão dupla."
            ),
            (
                "Quanto custa rodar uma análise completa?",
                "<b>~$5-7 USD</b> de chamadas à API Anthropic para os Modos 1-3 (LLM). O Modo 4 full é praticamente "
                "grátis ($0,05) porque é Python determinístico. Custo é registrado em <i>outputs/cost/&lt;data&gt;/</i> "
                "para auditoria. Para uma proposta de R$ milhões, é negligível."
            ),
            (
                "Quanto tempo demora?",
                "<b>~30-45 minutos</b> wall-clock (com pdf-extractor pulado, classificação por filenames). "
                "<b>~60-90 minutos</b> se rodar pdf-extractor (extração real de PDFs). Você não precisa ficar olhando — "
                "pode aprovar os gates conforme aparecem."
            ),
            (
                "E se um agente cometer um erro?",
                "Todos os outputs são <b>persistidos em arquivos</b> (<i>analises/modo*/...</i>). Você pode abrir, "
                "revisar, editar manualmente. Cada decisão sua (override) gera um <i>audit_event</i>. Não há \"caixa-preta\" "
                "— tudo é inspecionável."
            ),
            (
                "Como rastreio o que aconteceu em uma análise?",
                "Três artefatos: (1) <i>analises/modo*/</i> com os outputs estruturados; (2) <i>outputs/audit/&lt;data&gt;/audit-events.jsonl</i> "
                "com a trilha de eventos; (3) <i>outputs/cost/&lt;data&gt;/cost-events.jsonl</i> com o consumo de tokens. "
                "Tudo é texto-plano e auditável."
            ),
            (
                "Posso usar o sistema sem entender Python?",
                "<b>Sim, para análise.</b> Você só precisa abrir o Claude Code na pasta do bundle e conversar em português. "
                "Python é necessário só uma vez — para instalar as dependências do Modo 4 full (<i>pip install python-docx "
                "openpyxl python-pptx pyyaml</i>). O TI da DELP pode preparar isso."
            ),
            (
                "E se eu quiser uma análise mais profunda em alguma seção?",
                "Após o Card de cada modo, escolha \"Ajustar\". O sistema aceita que você responda manualmente a "
                "NAO_IDENTIFICADO, sobrescreva flags, edite premissas. Ou re-rode o modo após adicionar documentos "
                "em <i>inputs/</i>."
            ),
            (
                "O sistema funciona para outros produtos além de subsea?",
                "<b>Sim.</b> O Modo 2 tem 3 especialistas: subsea, vasos (ASME BPVC) e estruturas (AWS D1.1). O "
                "<i>proposal-type-detector</i> classifica automaticamente e roda o especialista certo. Outros produtos "
                "(serviços, montagem em campo, caldeiraria) ainda estão no roadmap."
            ),
            (
                "Posso adaptar para outro cliente ou outro vertical da DELP?",
                "Sim — essa é a visão da plataforma <b>SuperAgents Team</b>. EAV é o vertical piloto. Field, Materiais, "
                "Caldeiraria, Jurídico, Financeiro, Mooring e Serviços estão no roadmap. Multi-tenant (vários clientes/empresas) "
                "também está previsto."
            ),
            (
                "O que acontece se a Anthropic ficar fora do ar?",
                "Os Modos 1-3 não rodam (dependem de LLM). Mas o Modo 4 full <b>continua funcionando</b> (é Python local "
                "que lê os outputs persistidos). Se você já tem os outputs dos Modos 1-3 em disco, pode regenerar entregáveis offline."
            ),
            (
                "Onde reportar bugs ou sugestões?",
                "Em <i>outputs/feedback/&lt;data&gt;-modo&lt;N&gt;.md</i> dentro do bundle. A equipe de engenharia DELP "
                "consolida e atualiza prompts/scripts em próximas versões. Inclua: versão do bundle (de <i>VERSION.md</i>), "
                "projeto afetado, modo onde ocorreu, trecho do audit log próximo do erro."
            ),
            (
                "Posso editar manualmente os arquivos .docx/.xlsx/.pptx?",
                "<b>Sim, encorajamos.</b> Os arquivos são Office padrão. Adicione logos customizados, assinatura digital, "
                "comentários executivos, ajustes de paleta. O sistema gera a base estruturada — o toque final é seu."
            ),
        ]

        for q, a in faqs:
            self.story.append(Paragraph(f"❓ {q}", STYLES["h3"]))
            self.story.append(Paragraph(a, STYLES["body"]))
            self.story.append(Spacer(1, 0.15 * cm))

        self.story.append(Spacer(1, 0.5 * cm))
        self.story.append(HRFlowable(width="100%", thickness=1, color=DELP_RED))
        self.story.append(Spacer(1, 0.3 * cm))
        self.story.append(Paragraph(
            f"<i>Documento gerado em {DATA_DOC} a partir do bundle EAV piloto {VERSAO_BUNDLE}. "
            "Para versão atualizada, contate a equipe de engenharia DELP.</i>",
            STYLES["italic_small"]
        ))


# ============================================================
# MAIN
# ============================================================
def main():
    parser = argparse.ArgumentParser(description="Gerador do PDF didatico do EAV Piloto")
    default_out = BUNDLE_ROOT / "docs" / "EAV-Piloto-Guia-do-Fluxo.pdf"
    parser.add_argument("--output", default=str(default_out), help="Caminho do PDF de saida")
    args = parser.parse_args()

    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Gerando PDF: {output}")
    GuiaPDF(output).build()
    print(f"[OK] PDF gerado: {output} ({output.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
