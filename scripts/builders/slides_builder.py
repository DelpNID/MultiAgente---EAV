"""Builder do reuniao-fechamento.pptx (11 slides 16:9, paleta DELP)."""
from __future__ import annotations

from pptx import Presentation
from pptx.util import Inches as PPTInches, Pt as PPTPt
from pptx.dml.color import RGBColor as PPTRGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE

from builders._shared import (
    ProjectData,
    DELP_RED_PPT, DELP_DARK_PPT, DELP_GRAY_PPT,
    DELP_GREEN_PPT, DELP_AMBER_PPT, DELP_WHITE_PPT,
    FONT_PRIMARY, FONT_TITLE,
    LOGO_PATH, logo_available,
    fmt_brl, fmt_pct, format_signal_line,
)


class SlidesBuilder:
    def __init__(self, pd: ProjectData):
        self.pd = pd
        self.prs = Presentation()
        self.prs.slide_width = PPTInches(13.33)
        self.prs.slide_height = PPTInches(7.5)
        self.title_color = DELP_RED_PPT
        self.body_color = DELP_DARK_PPT

    def build(self) -> Presentation:
        self._slide_capa()
        self._slide_tipo_proposta()
        self._slide_checklist()
        self._slide_masterplan()
        self._slide_bloqueantes()
        self._slide_cgf_conflitos()
        self._slide_vd002_radar()
        self._slide_contingencia()
        self._slide_alertas_p1()
        self._slide_recomendacao()
        self._slide_proximos_passos()
        return self.prs

    def _blank_slide(self, with_band=True, title=None, subtitle=None):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])  # blank
        if with_band:
            # Red band top
            band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, self.prs.slide_width, PPTInches(0.5))
            band.fill.solid()
            band.fill.fore_color.rgb = DELP_RED_PPT
            band.line.fill.background()
            band.shadow.inherit = False
            tf = band.text_frame
            tf.margin_left = PPTInches(2.4)  # shifted right to make room for logo badge
            tf.margin_top = PPTInches(0.05)
            p = tf.paragraphs[0]
            p.text = f"{self.pd.classificacao}"
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(10)
                r.font.bold = True
                r.font.name = FONT_TITLE

            # White badge with logo (top-left, overlapping the red band)
            if logo_available():
                try:
                    badge = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PPTInches(0.15), PPTInches(0.07), PPTInches(2.0), PPTInches(0.5))
                    badge.fill.solid()
                    badge.fill.fore_color.rgb = DELP_WHITE_PPT
                    badge.line.color.rgb = DELP_WHITE_PPT
                    badge.shadow.inherit = False
                    slide.shapes.add_picture(str(LOGO_PATH), PPTInches(0.25), PPTInches(0.13), height=PPTInches(0.38))
                except Exception as e:
                    print(f"[WARN] Falha embedando logo no slide: {e}")
            # Footer
            footer = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, self.prs.slide_height - PPTInches(0.3), self.prs.slide_width, PPTInches(0.3))
            footer.fill.solid()
            footer.fill.fore_color.rgb = DELP_DARK_PPT
            footer.line.fill.background()
            tf = footer.text_frame
            tf.margin_left = PPTInches(0.3)
            tf.margin_top = PPTInches(0.03)
            p = tf.paragraphs[0]
            p.text = f"{self.pd.title or self.pd.slug}  |  {self.pd.data_analise}  |  {self.pd.versao_documento}"
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(9)
                r.font.name = FONT_PRIMARY
        if title:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(0.7), self.prs.slide_width - PPTInches(1), PPTInches(0.7))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = title
            for r in p.runs:
                r.font.color.rgb = self.title_color
                r.font.size = PPTPt(28)
                r.font.bold = True
                r.font.name = FONT_TITLE
        if subtitle:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(1.45), self.prs.slide_width - PPTInches(1), PPTInches(0.4))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = subtitle
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(14)
                r.font.italic = True
        return slide

    def _slide_capa(self):
        pd = self.pd
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        # Full red background
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, self.prs.slide_width, self.prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = DELP_RED_PPT
        bg.line.fill.background()

        # Logo badge top-left (white panel with logo)
        if logo_available():
            try:
                badge = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PPTInches(0.4), PPTInches(0.4), PPTInches(3.0), PPTInches(0.9))
                badge.fill.solid()
                badge.fill.fore_color.rgb = DELP_WHITE_PPT
                badge.line.color.rgb = DELP_WHITE_PPT
                badge.shadow.inherit = False
                slide.shapes.add_picture(str(LOGO_PATH), PPTInches(0.55), PPTInches(0.55), height=PPTInches(0.6))
            except Exception as e:
                print(f"[WARN] Falha embedando logo no slide capa: {e}")
                # Fallback text
                tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(0.4), PPTInches(3), PPTInches(0.4))
                tf = tb.text_frame
                p = tf.paragraphs[0]
                p.text = "DELP ENGENHARIA"
                for r in p.runs:
                    r.font.color.rgb = DELP_WHITE_PPT
                    r.font.size = PPTPt(14)
                    r.font.bold = True
        else:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(0.4), PPTInches(3), PPTInches(0.4))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = "DELP ENGENHARIA"
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(14)
                r.font.bold = True
                r.font.name = FONT_TITLE

        # Title
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(2.4), self.prs.slide_width - PPTInches(1), PPTInches(1.2))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = "Reuniao de Fechamento"
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(48)
            r.font.bold = True

        # Subtitle
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.7), self.prs.slide_width - PPTInches(1), PPTInches(0.7))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = pd.title or pd.slug
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(24)
            r.font.italic = True

        # Client info
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(4.8), self.prs.slide_width - PPTInches(1), PPTInches(1.0))
        tf = tb.text_frame
        for i, line in enumerate([
            f"Cliente final: {pd.cliente_final}",
            f"Cliente direto: {pd.cliente_direto}",
            f"Tipo: {pd.proposal_type.upper()} / {pd.product_type.upper()}",
        ]):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            p.text = line
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(16)

        # Footer date
        tb = slide.shapes.add_textbox(PPTInches(0.5), self.prs.slide_height - PPTInches(0.8), self.prs.slide_width - PPTInches(1), PPTInches(0.4))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = f"{pd.data_analise}  |  {pd.classificacao}  |  {pd.versao_documento}"
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(11)
            r.font.italic = True

    def _slide_tipo_proposta(self):
        pd = self.pd
        slide = self._blank_slide(title="Tipo de Proposta Detectado", subtitle="Modo 1 - Detection")

        # 2 boxes side by side
        for j, (label, val, conf) in enumerate([
            ("Tipo de Proposta", pd.proposal_type.upper(), pd.proposal_type_confidence),
            ("Tipo de Produto", pd.product_type.upper(), pd.product_type_confidence),
        ]):
            x = PPTInches(0.5 + j * 6.3)
            y = PPTInches(2.3)
            box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, PPTInches(5.8), PPTInches(2.3))
            box.fill.solid()
            box.fill.fore_color.rgb = DELP_RED_PPT if j == 0 else DELP_DARK_PPT
            box.line.fill.background()
            tf = box.text_frame
            tf.margin_left = PPTInches(0.3)
            tf.margin_top = PPTInches(0.3)
            p = tf.paragraphs[0]
            p.text = label
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(16)
                r.font.bold = True
            p = tf.add_paragraph()
            p.text = val
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(40)
                r.font.bold = True
            p = tf.add_paragraph()
            p.text = f"Confianca: {conf:.2f}"
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(14)
                r.font.italic = True

        # Signals area
        signals_label = ("Sinais usados:")
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(5.0), self.prs.slide_width - PPTInches(1), PPTInches(0.4))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = signals_label
        for r in p.runs:
            r.font.color.rgb = DELP_DARK_PPT
            r.font.size = PPTPt(12)
            r.font.bold = True

        signals = (pd.proposal_type_signals[:3] + pd.product_type_signals[:3])[:6]
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(5.4), self.prs.slide_width - PPTInches(1), PPTInches(1.5))
        tf = tb.text_frame
        for i, s in enumerate(signals):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            # Class J fix (PPTX): formatar signal dict como string
            p.text = f"• {format_signal_line(s)[:150]}"
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(11)

    def _slide_checklist(self):
        pd = self.pd
        slide = self._blank_slide(title="Checklist Documental", subtitle="Modo 1 - Inventario 3x3")

        # KPI strip
        kpis = [
            ("Total", pd.docs_total, DELP_DARK_PPT),
            ("Recebidos", pd.docs_recebidos, DELP_GREEN_PPT),
            ("Pendentes", pd.docs_pendentes, DELP_AMBER_PPT),
            ("Ilegiveis", pd.docs_ilegiveis, DELP_RED_PPT),
        ]
        for i, (lbl, val, color) in enumerate(kpis):
            x = PPTInches(0.5 + i * 3.1)
            box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, PPTInches(2.2), PPTInches(2.9), PPTInches(1.3))
            box.fill.solid()
            box.fill.fore_color.rgb = color
            box.line.fill.background()
            tf = box.text_frame
            tf.margin_left = PPTInches(0.2)
            tf.margin_top = PPTInches(0.15)
            p = tf.paragraphs[0]
            p.text = lbl
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(14)
                r.font.bold = True
            p = tf.add_paragraph()
            p.text = str(val)
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(32)
                r.font.bold = True

        # Lacunas críticas
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.8), self.prs.slide_width - PPTInches(1), PPTInches(0.4))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = f"Lacunas criticas identificadas ({len(pd.lacunas_criticas)})"
        for r in p.runs:
            r.font.color.rgb = DELP_RED_PPT
            r.font.size = PPTPt(16)
            r.font.bold = True

        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(4.3), self.prs.slide_width - PPTInches(1), PPTInches(2.5))
        tf = tb.text_frame
        for i, lac in enumerate(pd.lacunas_criticas[:6]):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            p.text = f"• {lac.get('id', '')}: {lac.get('descricao', '')[:120]}"
            for r in p.runs:
                r.font.color.rgb = DELP_DARK_PPT
                r.font.size = PPTPt(12)

    def _slide_masterplan(self):
        pd = self.pd
        slide = self._blank_slide(title="MASTERPLAN — Itens Consolidados", subtitle="Modo 2 - Analise 70 itens")

        # Counter boxes
        boxes = [
            (pd.masterplan_confirmados, "CONFIRMADO", DELP_GREEN_PPT),
            (pd.masterplan_premissas, "PREMISSA", DELP_AMBER_PPT),
            (pd.masterplan_nao_identificados, "NAO IDENTIF.", DELP_RED_PPT),
            (pd.flags_bloqueantes, "BLOQUEANTES", PPTRGBColor(0x8B, 0x00, 0x00)),
        ]
        for i, (val, lbl, color) in enumerate(boxes):
            x = PPTInches(0.5 + i * 3.1)
            box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, PPTInches(2.2), PPTInches(2.9), PPTInches(1.5))
            box.fill.solid()
            box.fill.fore_color.rgb = color
            box.line.fill.background()
            tf = box.text_frame
            tf.margin_left = PPTInches(0.2)
            tf.margin_top = PPTInches(0.2)
            p = tf.paragraphs[0]
            p.text = str(val)
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(40)
                r.font.bold = True
            p = tf.add_paragraph()
            p.text = lbl
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(12)
                r.font.bold = True

        # Bottom text
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(4.2), self.prs.slide_width - PPTInches(1), PPTInches(2.5))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = f"Total {pd.masterplan_items_total} itens analisados em 11 secoes do MASTERPLAN."
        for r in p.runs:
            r.font.color.rgb = DELP_DARK_PPT
            r.font.size = PPTPt(14)
            r.font.bold = True
        p = tf.add_paragraph()
        p.text = f"Flags consolidados: {pd.flags_bloqueantes} BLOQUEANTES, {pd.flags_relevantes} RELEVANTES, {pd.flags_observacoes} OBSERVACOES."
        for r in p.runs:
            r.font.color.rgb = DELP_GRAY_PPT
            r.font.size = PPTPt(13)
        if pd.redteam_recommendation:
            p = tf.add_paragraph()
            p.text = f"Red-team: {pd.redteam_recommendation.replace('_', ' ').upper()} ({pd.redteam_patches} patches, {pd.redteam_contradicoes} contradicoes)."
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(12)
                r.font.italic = True

    def _slide_bloqueantes(self):
        pd = self.pd
        slide = self._blank_slide(title="Top BLOQUEANTES — Acoes Antes do Fechamento", subtitle="Modo 2 - Flags consolidados")

        bloqs = [f for f in pd.flags_consolidados if str(f.get("tipo", "")).lower() == "bloqueante"][:5]
        if not bloqs:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.0), self.prs.slide_width - PPTInches(1), PPTInches(1.0))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = "Nenhum BLOQUEANTE consolidado."
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(18)
                r.font.italic = True
            return

        for i, f in enumerate(bloqs):
            y = PPTInches(2.2 + i * 0.9)
            # Bar
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PPTInches(0.5), y, PPTInches(0.15), PPTInches(0.8))
            bar.fill.solid()
            bar.fill.fore_color.rgb = DELP_RED_PPT
            bar.line.fill.background()

            tb = slide.shapes.add_textbox(PPTInches(0.8), y, self.prs.slide_width - PPTInches(1.3), PPTInches(0.8))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = f"{f.get('flag_id', '')}: "
            run.font.color.rgb = DELP_RED_PPT
            run.font.size = PPTPt(14)
            run.font.bold = True
            run2 = p.add_run()
            run2.text = f.get("label", "")[:100]
            run2.font.color.rgb = DELP_DARK_PPT
            run2.font.size = PPTPt(13)
            p = tf.add_paragraph()
            p.text = f"  → Acao: {f.get('acao', '')[:120]}"
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(11)
                r.font.italic = True

    def _slide_cgf_conflitos(self):
        pd = self.pd
        slide = self._blank_slide(title="Conflitos CGF DELP vs Cliente/EPC", subtitle="Modo 2 - Top 5 por severidade")

        criticos = sorted(pd.cgf_conflitos, key=lambda c: {"CRITICA": 0, "ALTA": 1, "MEDIA": 2, "BAIXA": 3}.get(c.get("severity", "BAIXA"), 4))[:5]
        if not criticos:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.0), self.prs.slide_width - PPTInches(1), PPTInches(1.0))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = "Nenhum conflito CGF identificado."
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(18)
                r.font.italic = True
            return

        # Table-ish
        for i, c in enumerate(criticos):
            y = PPTInches(2.2 + i * 0.95)
            sev = c.get("severity", "").upper()
            sev_color = DELP_RED_PPT if sev == "CRITICA" else (PPTRGBColor(0xFF, 0x80, 0x00) if sev == "ALTA" else DELP_AMBER_PPT)

            # Sev badge
            badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PPTInches(0.5), y, PPTInches(1.3), PPTInches(0.4))
            badge.fill.solid()
            badge.fill.fore_color.rgb = sev_color
            badge.line.fill.background()
            tf = badge.text_frame
            tf.margin_left = PPTInches(0.05)
            tf.margin_top = PPTInches(0.05)
            p = tf.paragraphs[0]
            p.text = sev
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(11)
                r.font.bold = True

            tb = slide.shapes.add_textbox(PPTInches(1.95), y, self.prs.slide_width - PPTInches(2.45), PPTInches(0.85))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = f"{c.get('flag_id', '')}: "
            r.font.color.rgb = DELP_RED_PPT
            r.font.size = PPTPt(12)
            r.font.bold = True
            r2 = p.add_run()
            # Class E-detail fix (PPTX): label do state.json
            r2.text = str(c.get("label", c.get("cgf_clause", "")) or "")[:140]
            r2.font.color.rgb = DELP_DARK_PPT
            r2.font.size = PPTPt(11)
            p = tf.add_paragraph()
            p.text = f"  → {str(c.get('proposed_action', c.get('resolution', '')) or '')[:120]}"
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(10)
                r.font.italic = True

    def _slide_vd002_radar(self):
        pd = self.pd
        slide = self._blank_slide(title="VD-002 — Medias por Dimensao", subtitle="Modo 3 - Avaliacao 21 cat x 6 dim")

        # Radar chart
        chart_data = CategoryChartData()
        chart_data.categories = ["D1 Clareza", "D2 Completude", "D3 Consistencia", "D4 Risco*", "D5 Premissa*", "D6 Impacto"]
        # Invert D4 e D5 for display (show as "saude" — alto = bom)
        d4_inv = 10 - pd.medias_dim.get("d4", 0)
        d5_inv = 10 - pd.medias_dim.get("d5", 0)
        chart_data.add_series("Score (alto = melhor)", (
            pd.medias_dim.get("d1", 0),
            pd.medias_dim.get("d2", 0),
            pd.medias_dim.get("d3", 0),
            d4_inv, d5_inv,
            pd.medias_dim.get("d6", 0),
        ))

        x, y, cx, cy = PPTInches(2.5), PPTInches(2.2), PPTInches(8.3), PPTInches(4.5)
        chart = slide.shapes.add_chart(XL_CHART_TYPE.RADAR, x, y, cx, cy, chart_data).chart
        chart.has_legend = False
        chart.has_title = False

        # Footer note
        tb = slide.shapes.add_textbox(PPTInches(0.5), self.prs.slide_height - PPTInches(0.6), self.prs.slide_width - PPTInches(1), PPTInches(0.3))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = "* D4 (Risco) e D5 (Premissa) sao invertidos no grafico: alto = bom (sem risco / sem premissa)"
        for r in p.runs:
            r.font.color.rgb = DELP_GRAY_PPT
            r.font.size = PPTPt(9)
            r.font.italic = True

    def _slide_contingencia(self):
        pd = self.pd
        slide = self._blank_slide(title="Calculo de Contingencia", subtitle=f"Metodo: {pd.contingencia_metodo.replace('_', ' ').upper()}")

        # Big numbers
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PPTInches(0.5), PPTInches(2.3), PPTInches(6.0), PPTInches(2.3))
        box.fill.solid()
        box.fill.fore_color.rgb = DELP_RED_PPT
        box.line.fill.background()
        tf = box.text_frame
        tf.margin_left = PPTInches(0.4)
        tf.margin_top = PPTInches(0.3)
        p = tf.paragraphs[0]
        p.text = "VALOR"
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(14)
            r.font.bold = True
        p = tf.add_paragraph()
        p.text = fmt_brl(pd.contingencia_valor_brl)
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(36)
            r.font.bold = True

        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PPTInches(6.8), PPTInches(2.3), PPTInches(6.0), PPTInches(2.3))
        box.fill.solid()
        box.fill.fore_color.rgb = DELP_DARK_PPT
        box.line.fill.background()
        tf = box.text_frame
        tf.margin_left = PPTInches(0.4)
        tf.margin_top = PPTInches(0.3)
        p = tf.paragraphs[0]
        p.text = "PERCENTUAL"
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(14)
            r.font.bold = True
        p = tf.add_paragraph()
        p.text = fmt_pct(pd.contingencia_percentual)
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(36)
            r.font.bold = True

        # Custo direto + breakdown top
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(4.9), self.prs.slide_width - PPTInches(1), PPTInches(2.0))
        tf = tb.text_frame
        if pd.custo_direto_estimado_brl:
            p = tf.paragraphs[0]
            p.text = f"Custo direto estimado: {fmt_brl(pd.custo_direto_estimado_brl)}"
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(12)
                r.font.italic = True

        if pd.contingencia_breakdown:
            p = tf.add_paragraph()
            p.text = "Top categorias por impacto:"
            for r in p.runs:
                r.font.color.rgb = DELP_DARK_PPT
                r.font.size = PPTPt(11)
                r.font.bold = True
            # Class P fix (PPTX): top 3 por impacto_pct + categoria string + flag_id
            top3 = sorted(pd.contingencia_breakdown, key=lambda x: -float(x.get("impacto_pct", 0) or 0))[:3]
            for item in top3:
                p = tf.add_paragraph()
                flag_id = str(item.get("flag_id", "") or "")
                cat = str(item.get("categoria", "") or "")
                pct = float(item.get("impacto_pct", 0) or 0)
                desc = str(item.get("descricao", "") or "")[:80]
                p.text = f"  • {flag_id} [{cat}] {pct:.1f}% — {desc}"
                for r in p.runs:
                    r.font.color.rgb = DELP_DARK_PPT
                    r.font.size = PPTPt(11)

    def _slide_alertas_p1(self):
        pd = self.pd
        slide = self._blank_slide(title="Alertas P1 — Reuniao de Fechamento", subtitle=f"Etapa 13 IT-964  |  {len(pd.alertas_p1)} alertas criticos")

        if not pd.alertas_p1:
            tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.0), self.prs.slide_width - PPTInches(1), PPTInches(1.0))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = "Nenhum alerta P1 identificado."
            for r in p.runs:
                r.font.color.rgb = DELP_GRAY_PPT
                r.font.size = PPTPt(18)
                r.font.italic = True
            return

        for i, a in enumerate(pd.alertas_p1[:7]):
            y = PPTInches(2.2 + i * 0.65)
            # Red dot
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, PPTInches(0.5), y + PPTInches(0.1), PPTInches(0.3), PPTInches(0.3))
            dot.fill.solid()
            dot.fill.fore_color.rgb = DELP_RED_PPT
            dot.line.fill.background()
            # Text — Class H fix: alertas são strings formatadas
            txt = a.get("texto", a.get("label", str(a))) if isinstance(a, dict) else str(a)
            tb = slide.shapes.add_textbox(PPTInches(0.95), y, self.prs.slide_width - PPTInches(1.45), PPTInches(0.65))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = txt[:240]
            for r in p.runs:
                r.font.color.rgb = DELP_DARK_PPT
                r.font.size = PPTPt(12)

    def _slide_recomendacao(self):
        pd = self.pd
        slide = self._blank_slide(with_band=True)

        rec_map = {
            "apta": (DELP_GREEN_PPT, "✓ PROPOSTA APTA", "Prosseguir com fechamento"),
            "atencao": (DELP_AMBER_PPT, "⚠ ATENCAO", "Pendencias materiais a resolver antes do fechamento"),
            "riscos_materiais": (DELP_RED_PPT, "✕ RISCOS MATERIAIS", "Re-avaliacao necessaria antes de prosseguir"),
        }
        color, head, sub = rec_map.get(pd.recomendacao_geral.lower(), (DELP_GRAY_PPT, "?", pd.recomendacao_geral.upper()))

        # Full color background (with top band already)
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, PPTInches(0.5), self.prs.slide_width, self.prs.slide_height - PPTInches(0.8))
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()

        # Title
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(0.7), self.prs.slide_width - PPTInches(1), PPTInches(0.7))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = "Recomendacao Final"
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(28)
            r.font.bold = True

        # Big rec text
        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(2.3), self.prs.slide_width - PPTInches(1), PPTInches(2.0))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = head
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(48)
            r.font.bold = True

        tb = slide.shapes.add_textbox(PPTInches(0.5), PPTInches(3.8), self.prs.slide_width - PPTInches(1), PPTInches(1.0))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = sub
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.color.rgb = DELP_WHITE_PPT
            r.font.size = PPTPt(20)
            r.font.italic = True

        # Justificativa
        if pd.recomendacao_justificativa:
            tb = slide.shapes.add_textbox(PPTInches(1.5), PPTInches(5.2), self.prs.slide_width - PPTInches(3), PPTInches(1.5))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = pd.recomendacao_justificativa[:300]
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.color.rgb = DELP_WHITE_PPT
                r.font.size = PPTPt(12)

    def _slide_proximos_passos(self):
        pd = self.pd
        slide = self._blank_slide(title="Proximos Passos", subtitle="Acoes recomendadas")

        if pd.proximos_passos:
            for i, passo in enumerate(pd.proximos_passos[:6]):
                y = PPTInches(2.2 + i * 0.75)
                # Number badge
                badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, PPTInches(0.5), y, PPTInches(0.5), PPTInches(0.5))
                badge.fill.solid()
                badge.fill.fore_color.rgb = DELP_RED_PPT
                badge.line.fill.background()
                tf = badge.text_frame
                tf.margin_left = PPTInches(0.05)
                tf.margin_top = PPTInches(0.03)
                p = tf.paragraphs[0]
                p.text = str(i + 1)
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.color.rgb = DELP_WHITE_PPT
                    r.font.size = PPTPt(16)
                    r.font.bold = True
                # Text
                tb = slide.shapes.add_textbox(PPTInches(1.2), y + PPTInches(0.05), self.prs.slide_width - PPTInches(1.7), PPTInches(0.6))
                tf = tb.text_frame
                p = tf.paragraphs[0]
                p.text = passo[:200]
                for r in p.runs:
                    r.font.color.rgb = DELP_DARK_PPT
                    r.font.size = PPTPt(13)
        else:
            # Defaults
            defaults = [
                "Reuniao de fechamento (Etapa 13 IT-964): apresentar este RTC, alertas P1 e contingencia",
                "Negociar carve-outs nos conflitos CGF CRITICAS",
                "Solicitar ao cliente esclarecimentos sobre lacunas criticas",
                "Submeter proposta final ao comite de aprovacao DELP",
                "Registrar audit trail completo da decisao do PTC",
            ]
            for i, passo in enumerate(defaults):
                y = PPTInches(2.2 + i * 0.75)
                badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, PPTInches(0.5), y, PPTInches(0.5), PPTInches(0.5))
                badge.fill.solid()
                badge.fill.fore_color.rgb = DELP_RED_PPT
                badge.line.fill.background()
                tf = badge.text_frame
                tf.margin_left = PPTInches(0.05)
                p = tf.paragraphs[0]
                p.text = str(i + 1)
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.color.rgb = DELP_WHITE_PPT
                    r.font.size = PPTPt(16)
                    r.font.bold = True
                tb = slide.shapes.add_textbox(PPTInches(1.2), y + PPTInches(0.05), self.prs.slide_width - PPTInches(1.7), PPTInches(0.6))
                tf = tb.text_frame
                p = tf.paragraphs[0]
                p.text = passo
                for r in p.runs:
                    r.font.color.rgb = DELP_DARK_PPT
                    r.font.size = PPTPt(13)
