"""Builder do VD-002-analise-critica-orcamento.xlsx (13 abas, conditional formatting)."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.drawing.image import Image as XLImage

from builders._shared import (
    ProjectData,
    LOGO_PATH, logo_available,
    heuristic_explain,
    fmt_brl, fmt_pct,
)


class VD002Builder:
    def __init__(self, pd: ProjectData):
        self.pd = pd
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        self.gray_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        self.header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        self.body_font = Font(name="Calibri", size=10)
        self.center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        self.left = Alignment(horizontal="left", vertical="center", wrap_text=True)
        self.thin_border = Border(
            left=Side(style="thin", color="C00000"),
            right=Side(style="thin", color="C00000"),
            top=Side(style="thin", color="C00000"),
            bottom=Side(style="thin", color="C00000"),
        )

    def build(self) -> Workbook:
        self._dashboard()
        self._matriz_21x6()
        self._items_detalhados()
        self._flags_consolidados()
        self._cgf_conflitos()
        self._contingencia()
        self._alertas_reuniao()
        # v0.5.0 — 5 novas abas detalhando cada agente Modo 2
        self._aba_modo2_agentes_overview()
        self._aba_modo2_secao_11_riscos()
        self._aba_modo2_lacunas_resolucao()
        self._aba_modo2_redteam_auditoria()
        self._aba_modo2_redteam_patches()
        # v0.5.2 — aba completa com todos os 76 items detalhados
        self._aba_items_masterplan()
        return self.wb

    # Mapeamento §1-§11 para nomes legíveis (KB-05 MASTERPLAN)
    SECTION_NAMES = {
        1: "§1 Identificação",
        2: "§2 Escopo",
        3: "§3 Normas",
        4: "§4 Materiais",
        5: "§5 Soldagem",
        6: "§6 END",
        7: "§7 Pintura",
        8: "§8 Documentação",
        9: "§9 Logística",
        10: "§10 Condições Comerciais",
        11: "§11 Riscos e Premissas",
    }

    AGENT_LABELS = {
        "tech_engineer": "Tech-Eng",
        "commercial_log": "Commercial",
        "subsea_specialist": "Subsea",
        "vasos_specialist": "Vasos",
        "estruturas_specialist": "Estruturas",
        "riscos_flagger": "Flagger",
    }

    def _aba_items_masterplan(self):
        """v0.5.2 — Aba 'Items MASTERPLAN': TODOS os items detalhados de cada agente.

        70+ rows (21 tech + 13 commercial + 36 subsea + 6 flagger §11).
        Auto-filter por: seção, agente, estado, flag, confidence, red_heuristic.
        Coluna 'Value' com wrap_text e altura proporcional ao conteudo.
        """
        if not self.pd.masterplan_items:
            return
        ws = self.wb.create_sheet("Items MASTERPLAN")
        pd = self.pd

        ws["A1"] = f"MASTERPLAN — Items detalhados ({len(pd.masterplan_items)} respostas)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:L1")

        ws["A2"] = ("Cada linha = uma pergunta do MASTERPLAN respondida por um agente Modo 2. "
                    "Estado 3-valued (CONFIRMADO/PREMISSA/NAO_IDENTIFICADO) + confidence + flag de severidade. "
                    "Use filtros nas colunas para focar (ex: Seção=§5 e Estado=NAO_IDENTIFICADO mostra "
                    "lacunas em Soldagem).")
        ws["A2"].font = Font(size=10, italic=True, color="595959")
        ws.merge_cells("A2:L2")
        ws.row_dimensions[2].height = 35

        headers = [
            "ID", "Agente", "Seção", "Item #",
            "Pergunta MASTERPLAN", "Estado",
            "Resposta extraída do dossie",
            "Confiança", "Flag", "Razão da flag", "Ação proposta", "Heurística",
        ]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center
            c.border = self.thin_border

        # Sort por section_id, depois por item_num
        items_sorted = sorted(
            pd.masterplan_items,
            key=lambda i: (i.get("section_id", 99), i.get("item_num", 99), str(i.get("id", "")))
        )

        for i, item in enumerate(items_sorted, start=5):
            ws.cell(row=i, column=1, value=str(item.get("id", "")))
            ws.cell(row=i, column=1).font = Font(bold=True, color="C00000", size=9)

            agent_key = item.get("agent_key", "")
            ws.cell(row=i, column=2, value=self.AGENT_LABELS.get(agent_key, agent_key))
            ws.cell(row=i, column=3, value=self.SECTION_NAMES.get(item.get("section_id", 0), f"§{item.get('section_id', '?')}"))
            ws.cell(row=i, column=4, value=item.get("item_num", "") or "")

            ws.cell(row=i, column=5, value=str(item.get("label", "")))
            state = str(item.get("state", ""))
            ws.cell(row=i, column=6, value=state)

            # Value pode ser string longa multi-linha; preservar
            value_str = str(item.get("value", "") or "")
            ws.cell(row=i, column=7, value=value_str)

            conf = item.get("confidence", "")
            ws.cell(row=i, column=8, value=float(conf) if conf not in ("", None) else None)
            ws.cell(row=i, column=8).number_format = "0.00"

            flag = str(item.get("flag", "") or "")
            ws.cell(row=i, column=9, value=flag if flag != "None" else "")
            ws.cell(row=i, column=10, value=str(item.get("flag_reason", "") or ""))
            ws.cell(row=i, column=11, value=str(item.get("proposed_action", "") or ""))
            ws.cell(row=i, column=12, value=str(item.get("red_heuristic_triggered", "") or ""))

            # Cor por estado + flag
            row_color = "FFFFFF"
            if flag == "bloqueante":
                row_color = "F8D7DA"  # vermelho claro
            elif flag == "relevante":
                row_color = "FFF3CD"  # amarelo claro
            elif flag == "observacao":
                row_color = "D6EAF8"  # azul claro
            elif state == "NAO_IDENTIFICADO":
                row_color = "FCE4D6"  # laranja claro
            elif state == "PREMISSA":
                row_color = "FEF3E2"  # amarelo bem claro

            # Bold estado
            ws.cell(row=i, column=6).font = Font(bold=True, size=9)
            ws.cell(row=i, column=6).alignment = self.center

            for j in range(1, 13):
                c = ws.cell(row=i, column=j)
                if not c.font.bold:
                    c.font = self.body_font
                c.fill = PatternFill(start_color=row_color, end_color=row_color, fill_type="solid")
                if j in (5, 7, 10, 11):  # textos longos
                    c.alignment = Alignment(wrap_text=True, vertical="top")
                else:
                    c.alignment = self.center if j in (1, 2, 3, 4, 6, 8, 9, 12) else self.left
                c.border = self.thin_border

            # Altura proporcional ao conteúdo (value é o mais longo)
            value_lines = value_str.count("\n") + max(1, len(value_str) // 80)
            ws.row_dimensions[i].height = min(140, max(28, value_lines * 14))

        ws.auto_filter.ref = f"A4:L{4 + max(1, len(items_sorted))}"
        ws.freeze_panes = "A5"

        widths = [
            ("A", 16),   # ID
            ("B", 12),   # Agente
            ("C", 18),   # Seção
            ("D", 7),    # Item #
            ("E", 38),   # Pergunta
            ("F", 16),   # Estado
            ("G", 70),   # Resposta
            ("H", 10),   # Confiança
            ("I", 12),   # Flag
            ("J", 45),   # Razão
            ("K", 45),   # Ação
            ("L", 14),   # Heurística
        ]
        for c, w in widths:
            ws.column_dimensions[c].width = w

    def _aba_modo2_agentes_overview(self):
        """v0.5.0 — Aba 'Analise por Agente': KPIs + red heuristics de cada agente paralelo."""
        ws = self.wb.create_sheet("Analise por Agente")
        pd = self.pd

        ws["A1"] = "Modo 2 — Analise detalhada por agente especialista"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:H1")
        ws["A2"] = ("Cada agente paralelo cobre dimensoes distintas do MASTERPLAN. "
                    "Heuristicas vermelhas (RH-*) sao alertas automaticos quando padroes de risco "
                    "conhecidos sao detectados.")
        ws["A2"].font = Font(italic=True, color="595959", size=10)
        ws.merge_cells("A2:H2")

        # Tabela overview
        headers = ["Agente", "Cobertura", "Items", "Confirmado", "Premissa", "NaoIdent", "Conf media", "BLOQ"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        agents_ordered = [k for k in ["tech_engineer", "commercial_log", "subsea_specialist",
                                       "vasos_specialist", "estruturas_specialist"]
                          if k in pd.modo2_agents]
        row = 5
        for k in agents_ordered:
            a = pd.modo2_agents[k]
            ws.cell(row=row, column=1, value=a["label"]).font = Font(bold=True)
            ws.cell(row=row, column=2, value=a["secoes_label"])
            ws.cell(row=row, column=3, value=a["total"])
            ws.cell(row=row, column=4, value=a["confirmado"])
            ws.cell(row=row, column=5, value=a["premissa"])
            ws.cell(row=row, column=6, value=a["nao_identificado"])
            ws.cell(row=row, column=7, value=a["confidence_media"] if a["confidence_media"] else None)
            ws.cell(row=row, column=8, value=a["bloqueantes"])
            if a["bloqueantes"] > 0:
                ws.cell(row=row, column=8).fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")
            ws.cell(row=row, column=7).number_format = "0.000"
            for j in range(1, 9):
                ws.cell(row=row, column=j).alignment = self.center if j != 1 and j != 2 else self.left
                ws.cell(row=row, column=j).font = Font(bold=(j == 1))
                ws.cell(row=row, column=j).border = self.thin_border
            row += 1

        # Detalhe red heuristics por agente
        row += 2
        ws.cell(row=row, column=1, value="Heuristicas Vermelhas aplicadas").font = Font(bold=True, size=12, color="C00000")
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        row += 2

        rh_headers = ["Agente", "RH ID", "Descricao"]
        for j, h in enumerate(rh_headers, start=1):
            c = ws.cell(row=row, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=8)
        row += 1

        for k in agents_ordered:
            a = pd.modo2_agents[k]
            if not a.get("red_heuristics_fired"):
                continue
            for rh_id in a["red_heuristics_fired"]:
                ws.cell(row=row, column=1, value=a["label"])
                ws.cell(row=row, column=2, value=rh_id).font = Font(bold=True, color="C00000")
                ws.cell(row=row, column=3, value=heuristic_explain(rh_id))
                ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=8)
                for j in range(1, 4):
                    ws.cell(row=row, column=j).alignment = self.left
                    ws.cell(row=row, column=j).border = self.thin_border
                row += 1

        # HH/ton band para subsea/vasos/estruturas
        for k in agents_ordered:
            a = pd.modo2_agents[k]
            if a.get("hh_ton_band_qualitative"):
                row += 1
                dentro = "DENTRO da banda" if a.get("hh_ton_dentro_banda") else "FORA da banda (acompanhar)"
                cor = "D4EDDA" if a.get("hh_ton_dentro_banda") else "F8D7DA"
                ws.cell(row=row, column=1, value=f"{a['label']} — HH/ton qualitativa").font = Font(bold=True)
                ws.cell(row=row, column=2, value=a["hh_ton_band_qualitative"])
                ws.cell(row=row, column=3, value=dentro)
                ws.cell(row=row, column=3).fill = PatternFill(start_color=cor, end_color=cor, fill_type="solid")
                ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=8)
                row += 1

        # Custos
        if pd.modo2_cost_total_tokens or pd.modo2_cost_duration_minutes:
            row += 2
            ws.cell(row=row, column=1, value="Custo Modo 2 (estimado)").font = Font(bold=True, size=11, color="C00000")
            row += 1
            ws.cell(row=row, column=1, value="Tokens LLM totais:")
            ws.cell(row=row, column=2, value=pd.modo2_cost_total_tokens)
            row += 1
            ws.cell(row=row, column=1, value="Wallclock estimado (min):")
            ws.cell(row=row, column=2, value=pd.modo2_cost_duration_minutes)

        widths = [("A", 22), ("B", 38), ("C", 14), ("D", 12), ("E", 10), ("F", 10), ("G", 12), ("H", 8)]
        for c, w in widths:
            ws.column_dimensions[c].width = w

    def _aba_modo2_secao_11_riscos(self):
        """v0.5.0 — Aba '§11 Riscos': 6 narrativas consolidadas do MASTERPLAN."""
        ws = self.wb.create_sheet("§11 Riscos")
        pd = self.pd

        ws["A1"] = "MASTERPLAN §11 — Riscos consolidados (riscos-flagger)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:C1")

        ws["A2"] = ("As 6 perguntas obrigatorias §11 do MASTERPLAN sao respondidas pelo riscos-flagger "
                    "consolidando insights cross-agent. Niveis criticos (ALTO, TIGHT, CRITICO) "
                    "destacados em vermelho/amarelo.")
        ws["A2"].font = Font(italic=True, color="595959", size=10)
        ws.merge_cells("A2:C2")

        section_titles = [
            ("11_1_premissas_adotadas", "§11.1 Premissas adotadas"),
            ("11_2_dados_indefinidos", "§11.2 Dados indefinidos / lacunas"),
            ("11_3_cronograma_realista", "§11.3 Cronograma realista?"),
            ("11_4_risco_alteracao_escopo", "§11.4 Risco de alteracao escopo"),
            ("11_5_contingencia", "§11.5 Contingencia recomendada"),
            ("11_6_revisoes_tecnicas_posteriores", "§11.6 Revisoes tecnicas futuras"),
        ]

        ws["A4"] = "Pergunta"
        ws["B4"] = "Resposta consolidada"
        ws["C4"] = "Nivel"
        for c in ("A4", "B4", "C4"):
            ws[c].font = self.header_font
            ws[c].fill = self.header_fill
            ws[c].alignment = self.center

        row = 5
        for key, title in section_titles:
            val = str(pd.modo2_secao_11.get(key, "") or "").strip()
            if not val:
                continue
            ws.cell(row=row, column=1, value=title).font = Font(bold=True, color="C00000", size=11)
            ws.cell(row=row, column=2, value=val)
            ws.cell(row=row, column=2).alignment = Alignment(wrap_text=True, vertical="top")

            # Nivel detection
            nivel, cor = "OK", "D4EDDA"
            if val.startswith(("MUITO ALTO", "CRITICO")):
                nivel, cor = "CRITICO", "F8D7DA"
            elif val.startswith(("ALTO", "TIGHT")):
                nivel, cor = "ALTO", "FCE4D6"
            elif val.startswith("PARCIAL"):
                nivel, cor = "PARCIAL", "FFF3CD"

            ws.cell(row=row, column=3, value=nivel).font = Font(bold=True)
            ws.cell(row=row, column=3).fill = PatternFill(start_color=cor, end_color=cor, fill_type="solid")
            ws.cell(row=row, column=3).alignment = self.center
            for j in range(1, 4):
                ws.cell(row=row, column=j).border = self.thin_border
            ws.row_dimensions[row].height = 60
            row += 1

        for c, w in [("A", 32), ("B", 90), ("C", 12)]:
            ws.column_dimensions[c].width = w

    def _aba_modo2_lacunas_resolucao(self):
        """v0.5.0 — Aba 'Lacunas M1→M2': mostra como Modo 2 reduziu lacunas Modo 1."""
        if not self.pd.modo2_lacunas_modo1_status:
            return
        ws = self.wb.create_sheet("Lacunas M1→M2")
        pd = self.pd

        ws["A1"] = "Resolucao de lacunas Modo 1 pelo Modo 2"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:E1")

        ws["A2"] = ("O Modo 1 identifica lacunas documentais criticas. O Modo 2 investiga e atualiza "
                    "o status (resolvida, impacto reduzido, ainda critica). Lacunas com impacto "
                    "reduzido frequentemente sao re-classificadas como RELEVANTE em vez de BLOQUEANTE.")
        ws["A2"].font = Font(italic=True, color="595959", size=10)
        ws.merge_cells("A2:E2")

        headers = ["Lacuna ID", "Label", "Status pos-Modo 2", "Razao", "Follow-up flag"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        for i, lac in enumerate(pd.modo2_lacunas_modo1_status, start=5):
            ws.cell(row=i, column=1, value=str(lac.get("lacuna_id", ""))).font = Font(bold=True, color="C00000")
            ws.cell(row=i, column=2, value=str(lac.get("label", "")))
            status = str(lac.get("status_pos_modo2", "")).replace("_", " ").upper()
            ws.cell(row=i, column=3, value=status).font = Font(bold=True)
            cor = "D4EDDA" if "REDUZIDO" in status or "RESOLVIDO" in status else "F8D7DA"
            ws.cell(row=i, column=3).fill = PatternFill(start_color=cor, end_color=cor, fill_type="solid")
            ws.cell(row=i, column=3).alignment = self.center
            ws.cell(row=i, column=4, value=str(lac.get("razao", "")))
            ws.cell(row=i, column=4).alignment = Alignment(wrap_text=True, vertical="top")
            ws.cell(row=i, column=5, value=str(lac.get("followup_flag", "")))
            ws.row_dimensions[i].height = 50
            for j in range(1, 6):
                ws.cell(row=i, column=j).border = self.thin_border

        for c, w in [("A", 12), ("B", 32), ("C", 22), ("D", 70), ("E", 36)]:
            ws.column_dimensions[c].width = w

    def _aba_modo2_redteam_auditoria(self):
        """v0.5.0 — Aba 'Auditoria Red-Team': KPIs + paranoia ratio + veredito."""
        rt = self.pd.modo2_redteam_summary
        if not rt:
            return
        ws = self.wb.create_sheet("Auditoria Red-Team")
        pd = self.pd

        ws["A1"] = "Modo 2 — Auditoria adversarial (red-team)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:D1")

        ws["A2"] = ("Audita TODOS os items dos 4 agentes anteriores em busca de 4 classes de falha: "
                    "alucinacao, premissa frouxa, contradicao cross-agent, NAO_IDENTIFICADO orfao. "
                    "Paranoia ratio = alucinacoes / items_auditados. Veredito 'saudavel' se < 0.05, "
                    "'paranoico' se > 0.15, 'complacente' se 0 com items > 50.")
        ws["A2"].font = Font(italic=True, color="595959", size=10)
        ws.merge_cells("A2:D2")
        ws.row_dimensions[2].height = 50

        veredito = rt.get("veredito", "").upper()
        ver_cor = "D4EDDA" if veredito == "SAUDAVEL" else "FFF3CD" if veredito == "PARANOICO" else "F8D7DA"

        ws["A4"] = "Veredito:"
        ws["A4"].font = Font(bold=True, size=12)
        ws["B4"] = veredito
        ws["B4"].font = Font(bold=True, size=14, color="C00000")
        ws["B4"].fill = PatternFill(start_color=ver_cor, end_color=ver_cor, fill_type="solid")
        ws["B4"].alignment = self.center

        # KPIs
        kpis = [
            ("Items auditados", rt.get("items_auditados", 0), None),
            ("Alucinacoes detectadas", rt.get("alucinacoes", 0), "F8D7DA" if rt.get("alucinacoes", 0) > 0 else None),
            ("Premissas frouxas", rt.get("premissas_frouxas", 0), "FFF3CD" if rt.get("premissas_frouxas", 0) > 0 else None),
            ("Contradicoes cross-agent", rt.get("contradicoes", 0), "FFF3CD" if rt.get("contradicoes", 0) > 0 else None),
            ("NAO_IDENTIFICADO orfaos", rt.get("nao_identificados_orfaos", 0), "F8D7DA" if rt.get("nao_identificados_orfaos", 0) > 0 else None),
            ("Paranoia ratio", f"{rt.get('paranoia_ratio', 0):.3f} (limite {rt.get('limite_paranoia', 0.15):.2f})", None),
            ("Red-lines preservadas", rt.get("red_lines_preservadas", 0), "D4EDDA"),
        ]
        for i, (label, val, cor) in enumerate(kpis, start=6):
            ws.cell(row=i, column=1, value=label).font = Font(bold=True)
            ws.cell(row=i, column=2, value=val)
            if cor:
                ws.cell(row=i, column=2).fill = PatternFill(start_color=cor, end_color=cor, fill_type="solid")
            for j in range(1, 3):
                ws.cell(row=i, column=j).border = self.thin_border

        for c, w in [("A", 28), ("B", 32), ("C", 18), ("D", 18)]:
            ws.column_dimensions[c].width = w

    def _aba_modo2_redteam_patches(self):
        """v0.5.0 — Aba 'Patches Red-Team': lista detalhada de cada patch aplicado."""
        if not self.pd.modo2_redteam_patches_detalhados:
            return
        ws = self.wb.create_sheet("Patches Red-Team")
        pd = self.pd

        ws["A1"] = f"Patches red-team aplicados ({len(pd.modo2_redteam_patches_detalhados)})"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:E1")

        ws["A2"] = ("Patches sao correcoes propostas pelo red-team aos outputs dos agentes anteriores. "
                    "Tipos comuns: downgrade_specificity (remover valor numerico nao-documentado), "
                    "typo_correction, flag_renumber, flag_add, label_consistency.")
        ws["A2"].font = Font(italic=True, color="595959", size=10)
        ws.merge_cells("A2:E2")
        ws.row_dimensions[2].height = 35

        headers = ["Patch ID", "Tipo", "Alvo", "Descricao", "Aplicar em"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        for i, patch in enumerate(pd.modo2_redteam_patches_detalhados, start=5):
            ws.cell(row=i, column=1, value=str(patch.get("patch_id", ""))).font = Font(bold=True, color="C00000")
            ws.cell(row=i, column=2, value=str(patch.get("tipo", "")).replace("_", " "))
            ws.cell(row=i, column=3, value=str(patch.get("alvo", "")))
            ws.cell(row=i, column=4, value=str(patch.get("descricao", "")))
            ws.cell(row=i, column=4).alignment = Alignment(wrap_text=True, vertical="top")
            ws.cell(row=i, column=5, value=str(patch.get("aplicar_em", "")))
            ws.row_dimensions[i].height = 45
            for j in range(1, 6):
                ws.cell(row=i, column=j).border = self.thin_border

        ws.auto_filter.ref = f"A4:E{4 + len(pd.modo2_redteam_patches_detalhados)}"

        for c, w in [("A", 12), ("B", 22), ("C", 28), ("D", 80), ("E", 22)]:
            ws.column_dimensions[c].width = w

    def _dashboard(self):
        ws = self.wb.create_sheet("Dashboard")
        pd = self.pd

        # Logo strip (rows 1-2)
        if logo_available():
            try:
                img = XLImage(str(LOGO_PATH))
                img.width = 180
                img.height = 53
                ws.add_image(img, "A1")
                ws.row_dimensions[1].height = 45
            except Exception as e:
                print(f"[WARN] Falha embedando logo no xlsx: {e}")

        # Title bar (row 3)
        ws.merge_cells("A3:F3")
        ws["A3"] = f"DASHBOARD — VD-002  |  {pd.title or pd.slug}"
        ws["A3"].font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
        ws["A3"].fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        ws["A3"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[3].height = 30

        ws.merge_cells("A4:F4")
        ws["A4"] = f"Cliente: {pd.cliente_final} via {pd.cliente_direto}  |  Data: {pd.data_analise}  |  {pd.classificacao}"
        ws["A4"].font = Font(name="Calibri", size=9, italic=True, color="595959")
        ws["A4"].alignment = Alignment(horizontal="center")

        # KPIs row
        row = 6
        ws[f"A{row}"] = "INDICADORES-CHAVE"
        ws[f"A{row}"].font = Font(name="Calibri", size=12, bold=True, color="C00000")
        row += 2

        kpis = [
            ("Tipo de Proposta", pd.proposal_type.upper(), f"conf {pd.proposal_type_confidence:.2f}"),
            ("Tipo de Produto", pd.product_type.upper(), f"conf {pd.product_type_confidence:.2f}"),
            ("Docs Recebidos", f"{pd.docs_recebidos}/{pd.docs_total}", f"{(pd.docs_recebidos/pd.docs_total*100 if pd.docs_total else 0):.0f}%"),
            ("Lacunas Criticas", str(len(pd.lacunas_criticas)), ""),
            ("Itens MASTERPLAN", str(pd.masterplan_items_total), f"{pd.masterplan_confirmados}/{pd.masterplan_premissas}/{pd.masterplan_nao_identificados}"),
            ("Flags BLOQUEANTES", str(pd.flags_bloqueantes), ""),
            ("Conflitos CGF", str(len(pd.cgf_conflitos)), ""),
            ("Score Medio VD-002", f"{sum(pd.medias_dim.values())/6:.1f}", "de 10"),
            ("Contingencia", fmt_brl(pd.contingencia_valor_brl), fmt_pct(pd.contingencia_percentual)),
            ("Alertas P1 (Reuniao)", str(len(pd.alertas_p1)), ""),
        ]
        for i, (lbl, val, sub) in enumerate(kpis):
            r = row + i
            ws[f"A{r}"] = lbl
            ws[f"A{r}"].font = Font(name="Calibri", size=10, bold=True)
            ws[f"A{r}"].fill = self.gray_fill
            ws[f"B{r}"] = val
            ws[f"B{r}"].font = Font(name="Calibri", size=11, bold=True, color="C00000")
            ws[f"C{r}"] = sub
            ws[f"C{r}"].font = Font(name="Calibri", size=9, color="595959")

        # Médias por dimensão
        row += len(kpis) + 2
        ws[f"A{row}"] = "MEDIAS POR DIMENSAO (VD-002)"
        ws[f"A{row}"].font = Font(name="Calibri", size=12, bold=True, color="C00000")
        row += 2

        ws[f"A{row}"] = "D1 Clareza"
        ws[f"B{row}"] = "D2 Completude"
        ws[f"C{row}"] = "D3 Consistencia"
        ws[f"D{row}"] = "D4 Risco*"
        ws[f"E{row}"] = "D5 Premissa*"
        ws[f"F{row}"] = "D6 Impacto"
        for col in "ABCDEF":
            ws[f"{col}{row}"].font = self.header_font
            ws[f"{col}{row}"].fill = self.header_fill
            ws[f"{col}{row}"].alignment = self.center
        row += 1
        vals = [pd.medias_dim.get("d1", 0), pd.medias_dim.get("d2", 0), pd.medias_dim.get("d3", 0),
                pd.medias_dim.get("d4", 0), pd.medias_dim.get("d5", 0), pd.medias_dim.get("d6", 0)]
        for i, val in enumerate(vals):
            col = chr(ord("A") + i)
            ws[f"{col}{row}"] = val
            ws[f"{col}{row}"].font = Font(name="Calibri", size=14, bold=True)
            ws[f"{col}{row}"].alignment = self.center
            # Color
            inv = i in (3, 4)  # D4 e D5 invertidos
            v = val if not inv else (10 - val)
            if v >= 7:
                ws[f"{col}{row}"].fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
            elif v >= 4:
                ws[f"{col}{row}"].fill = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")
            else:
                ws[f"{col}{row}"].fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")

        row += 1
        ws.merge_cells(f"A{row}:F{row}")
        ws[f"A{row}"] = "* D4 (Risco) e D5 (Premissa) sao dimensoes INVERTIDAS: 0 = sem risco/premissa, 10 = maximo"
        ws[f"A{row}"].font = Font(name="Calibri", size=8, italic=True, color="595959")

        # Recomendacao
        row += 3
        rec_colors = {"apta": "00A86B", "atencao": "FFA500", "riscos_materiais": "C00000"}
        rec_color = rec_colors.get(pd.recomendacao_geral.lower(), "595959")
        ws.merge_cells(f"A{row}:F{row}")
        ws[f"A{row}"] = f"RECOMENDACAO: {pd.recomendacao_geral.upper().replace('_', ' ')}"
        ws[f"A{row}"].font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
        ws[f"A{row}"].fill = PatternFill(start_color=rec_color, end_color=rec_color, fill_type="solid")
        ws[f"A{row}"].alignment = self.center
        ws.row_dimensions[row].height = 30

        # Column widths
        for col, width in [("A", 28), ("B", 22), ("C", 22), ("D", 22), ("E", 22), ("F", 22)]:
            ws.column_dimensions[col].width = width

    def _matriz_21x6(self):
        ws = self.wb.create_sheet("Matriz 21x6")
        pd = self.pd

        ws["A1"] = "VD-002 - Matriz 21 categorias x 6 dimensoes"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:I1")

        headers = ["#", "Categoria", "D1 Clareza", "D2 Completude", "D3 Consistencia",
                   "D4 Risco*", "D5 Premissa*", "D6 Impacto", "Score medio"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=3, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center
            c.border = self.thin_border

        for i, cat in enumerate(pd.categorias_vd002, start=4):
            ws.cell(row=i, column=1, value=cat.get("id"))
            # Class D fix: usar "nome" do state.json v0.2 (não "label" antigo)
            ws.cell(row=i, column=2, value=str(cat.get("nome", cat.get("label", "")) or ""))
            ws.cell(row=i, column=3, value=float(cat.get("d1", 0) or 0))
            ws.cell(row=i, column=4, value=float(cat.get("d2", 0) or 0))
            ws.cell(row=i, column=5, value=float(cat.get("d3", 0) or 0))
            ws.cell(row=i, column=6, value=float(cat.get("d4", 0) or 0))
            ws.cell(row=i, column=7, value=float(cat.get("d5", 0) or 0))
            # Class M fix: D6 column shows numeric + label (e.g., "8 (alto)")
            d6_num = int(cat.get("d6_numeric", 5) or 5)
            d6_lbl = str(cat.get("d6_label", "medio") or "medio")
            ws.cell(row=i, column=8, value=f"{d6_num} ({d6_lbl})")
            ws.cell(row=i, column=9, value=float(cat.get("score_medio", 0) or 0))
            for j in range(1, 10):
                c = ws.cell(row=i, column=j)
                c.font = self.body_font
                if j == 2:
                    c.alignment = self.left
                else:
                    c.alignment = self.center
                c.border = self.thin_border

        # Conditional formatting nas células de scores (D1-D6 + score_medio)
        # 0 = vermelho, 10 = verde para D1/D2/D3/D6
        # 0 = verde, 10 = vermelho para D4/D5 (invertidos)
        normal_rule = ColorScaleRule(
            start_type="num", start_value=0, start_color="F8D7DA",
            mid_type="num", mid_value=5, mid_color="FFF3CD",
            end_type="num", end_value=10, end_color="D4EDDA",
        )
        inverted_rule = ColorScaleRule(
            start_type="num", start_value=0, start_color="D4EDDA",
            mid_type="num", mid_value=5, mid_color="FFF3CD",
            end_type="num", end_value=10, end_color="F8D7DA",
        )
        last_row = 3 + len(pd.categorias_vd002)
        ws.conditional_formatting.add(f"C4:E{last_row}", normal_rule)  # D1, D2, D3
        ws.conditional_formatting.add(f"F4:G{last_row}", inverted_rule)  # D4, D5
        ws.conditional_formatting.add(f"H4:I{last_row}", normal_rule)  # D6, Score

        ws.freeze_panes = "C4"
        ws.column_dimensions["A"].width = 5
        ws.column_dimensions["B"].width = 26
        for c in "CDEFGHI":
            ws.column_dimensions[c].width = 14

        # Note
        ws.cell(row=last_row + 2, column=1, value="* D4 e D5 sao dimensoes invertidas: 0 = melhor, 10 = pior").font = Font(size=8, italic=True, color="595959")
        ws.merge_cells(start_row=last_row + 2, start_column=1, end_row=last_row + 2, end_column=9)

    def _items_detalhados(self):
        ws = self.wb.create_sheet("Items detalhados")
        ws["A1"] = "Items MASTERPLAN detalhados — Modo 2"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:G1")

        ws.cell(row=3, column=1, value="(Items individuais dos Modo 2 outputs - usar filtro na linha 3 para navegar)").font = Font(italic=True, color="595959", size=9)
        # Counts summary
        pd = self.pd
        ws.cell(row=5, column=1, value="Total").font = Font(bold=True)
        ws.cell(row=5, column=2, value=pd.masterplan_items_total)
        ws.cell(row=6, column=1, value="CONFIRMADO").font = Font(bold=True, color="00A86B")
        ws.cell(row=6, column=2, value=pd.masterplan_confirmados)
        ws.cell(row=7, column=1, value="PREMISSA").font = Font(bold=True, color="FFA500")
        ws.cell(row=7, column=2, value=pd.masterplan_premissas)
        ws.cell(row=8, column=1, value="NAO_IDENTIFICADO").font = Font(bold=True, color="C00000")
        ws.cell(row=8, column=2, value=pd.masterplan_nao_identificados)

        ws.cell(row=10, column=1, value="Distribuicao por secao MASTERPLAN").font = Font(bold=True, size=12, color="C00000")
        headers = ["Secao", "Confirmado", "Premissa", "Nao Identificado", "Flags Bloq.", "Flags Relev.", "Total"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=12, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        row = 13
        for sec_id, data in sorted(pd.masterplan_secoes.items()):
            conf = data.get("confirmados", 0)
            prem = data.get("premissas", 0)
            ni = data.get("nao_identificados", 0)
            ws.cell(row=row, column=1, value=f"§{sec_id}")
            ws.cell(row=row, column=2, value=conf)
            ws.cell(row=row, column=3, value=prem)
            ws.cell(row=row, column=4, value=ni)
            ws.cell(row=row, column=5, value=data.get("flags_b", 0))
            ws.cell(row=row, column=6, value=data.get("flags_r", 0))
            ws.cell(row=row, column=7, value=conf + prem + ni)
            for j in range(1, 8):
                ws.cell(row=row, column=j).font = self.body_font
                ws.cell(row=row, column=j).alignment = self.center
            row += 1

        for c, w in [("A", 16), ("B", 14), ("C", 14), ("D", 18), ("E", 14), ("F", 14), ("G", 10)]:
            ws.column_dimensions[c].width = w

    def _flags_consolidados(self):
        """v0.5.1 — Aba Flags com TODAS as 31 flags (BLOQUEANTES+RELEVANTES+OBSERVAÇÕES)
        e auto-filter por severidade. Cor por severidade + colunas detalhadas (flag_reason,
        proposed_action, red_heuristic_triggered).
        """
        ws = self.wb.create_sheet("Flags")
        pd = self.pd

        # Counters por severidade (lidos do array, não dos counters separados — fonte única)
        n_bloq = sum(1 for f in pd.flags_consolidados if f.get("tipo") == "bloqueante")
        n_rel = sum(1 for f in pd.flags_consolidados if f.get("tipo") == "relevante")
        n_obs = sum(1 for f in pd.flags_consolidados if f.get("tipo") == "observacao")

        ws["A1"] = f"Flags Consolidados pos-redteam — Modo 2 ({len(pd.flags_consolidados)} total)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:I1")

        ws["A2"] = (
            f"🔴 BLOQUEANTES: {n_bloq}  |  🟡 RELEVANTES: {n_rel}  |  🔵 OBSERVAÇÕES: {n_obs}"
            f"     |  Use o filtro na coluna 'Severidade' para focar em uma categoria."
        )
        ws["A2"].font = Font(size=11, italic=True, bold=True, color="C00000")
        ws.merge_cells("A2:I2")

        # Header row em row 4 (auto-filter aplicado aqui)
        headers = [
            "Flag ID", "Severidade", "Prioridade", "Item-fonte",
            "Descricao (label)", "Razao da flag", "Acao proposta",
            "Agente origem", "Heuristica",
        ]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center
            c.border = self.thin_border

        # Sort: bloqueantes primeiro, depois relevantes, depois observacoes, dentro de cada
        # ordenar por prioridade asc
        TIPO_ORDER = {"bloqueante": 0, "relevante": 1, "observacao": 2}
        flags_sorted = sorted(
            pd.flags_consolidados,
            key=lambda f: (TIPO_ORDER.get(f.get("tipo", "observacao"), 3),
                           f.get("prioridade", 99) or 99,
                           f.get("flag_id", "")),
        )

        for i, f in enumerate(flags_sorted, start=5):
            ws.cell(row=i, column=1, value=str(f.get("flag_id", "")))
            ws.cell(row=i, column=2, value=str(f.get("severidade", "")).upper())
            ws.cell(row=i, column=3, value=f.get("prioridade", "") or "")
            ws.cell(row=i, column=4, value=str(f.get("source_item_id", "")))
            ws.cell(row=i, column=5, value=str(f.get("label", "")))
            ws.cell(row=i, column=6, value=str(f.get("flag_reason", "")))
            ws.cell(row=i, column=7, value=str(f.get("proposed_action", "")))
            ws.cell(row=i, column=8, value=str(f.get("source_agent", "")))
            ws.cell(row=i, column=9, value=str(f.get("red_heuristic", "")))

            # Cor por severidade
            tipo = str(f.get("tipo", "")).lower()
            color = {
                "bloqueante": "F8D7DA",  # vermelho claro
                "relevante": "FFF3CD",   # amarelo claro
                "observacao": "D6EAF8",  # azul claro
            }.get(tipo, "FFFFFF")
            # Bold a flag_id
            ws.cell(row=i, column=1).font = Font(bold=True, color="C00000", size=10)
            ws.cell(row=i, column=2).font = Font(bold=True, size=10)
            ws.cell(row=i, column=2).alignment = self.center
            ws.cell(row=i, column=3).alignment = self.center

            for j in range(1, 10):
                c = ws.cell(row=i, column=j)
                if not c.font.bold:
                    c.font = self.body_font
                c.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")
                if j in (5, 6, 7):  # label, razao, acao = wrap text
                    c.alignment = Alignment(wrap_text=True, vertical="top")
                c.border = self.thin_border

            # Row height proporcional ao label (heurística)
            label_len = len(str(f.get("label", ""))) + len(str(f.get("flag_reason", "")))
            ws.row_dimensions[i].height = min(120, max(35, label_len // 8))

        # Auto-filter incluindo a coluna severidade (col 2)
        ws.auto_filter.ref = f"A4:I{4 + max(1, len(flags_sorted))}"

        # Freeze panes — header sempre visível
        ws.freeze_panes = "A5"

        # Column widths otimizados pra leitura
        widths = [
            ("A", 14),   # Flag ID
            ("B", 14),   # Severidade
            ("C", 11),   # Prioridade
            ("D", 22),   # Item-fonte
            ("E", 50),   # Descricao
            ("F", 60),   # Razao
            ("G", 60),   # Acao
            ("H", 26),   # Agente origem
            ("I", 16),   # Heuristica
        ]
        for c, w in widths:
            ws.column_dimensions[c].width = w

    def _cgf_conflitos(self):
        ws = self.wb.create_sheet("CGF Conflitos")
        pd = self.pd
        ws["A1"] = f"Conflitos CGF DELP vs Cliente/EPC ({len(pd.cgf_conflitos)} total)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:E1")

        headers = ["Flag ID", "Clausula CGF DELP", "Clausula Cliente/EPC", "Severidade", "Resolucao Proposta"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=3, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        for i, conf in enumerate(pd.cgf_conflitos, start=4):
            ws.cell(row=i, column=1, value=conf.get("flag_id", ""))
            # Class E-detail fix (XLSX): label completo + severidade do state.json
            label = str(conf.get("label", conf.get("cgf_clause", "")) or "")
            ws.cell(row=i, column=2, value=label[:200])
            ws.cell(row=i, column=3, value=str(conf.get("section", conf.get("saipem_clause", "")) or ""))
            ws.cell(row=i, column=4, value=str(conf.get("severidade", conf.get("severity", "")) or ""))
            ws.cell(row=i, column=5, value=str(conf.get("proposed_action", conf.get("resolution", "")) or ""))
            sev = str(conf.get("severidade", conf.get("severity", "")) or "").upper()
            color = {"CRITICA": "F8D7DA", "ALTA": "FCE4D6", "MEDIA": "FFF3CD"}.get(sev, "FFFFFF")
            for j in range(1, 6):
                c = ws.cell(row=i, column=j)
                c.font = self.body_font
                c.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")
                c.alignment = self.left

        for c, w in [("A", 14), ("B", 50), ("C", 50), ("D", 12), ("E", 50)]:
            ws.column_dimensions[c].width = w

    def _contingencia(self):
        ws = self.wb.create_sheet("Contingencia")
        pd = self.pd
        ws["A1"] = f"Calculo de Contingencia — {pd.contingencia_metodo.replace('_', ' ').upper()}"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:D1")

        ws["A3"] = "Valor calculado:"
        ws["A3"].font = Font(bold=True, size=11)
        ws["B3"] = fmt_brl(pd.contingencia_valor_brl)
        ws["B3"].font = Font(bold=True, size=14, color="C00000")
        ws["A4"] = "Percentual:"
        ws["A4"].font = Font(bold=True, size=11)
        ws["B4"] = fmt_pct(pd.contingencia_percentual)
        ws["B4"].font = Font(bold=True, size=14, color="C00000")
        if pd.custo_direto_estimado_brl:
            ws["A5"] = "Custo direto estimado:"
            ws["A5"].font = Font(bold=True, size=11)
            ws["B5"] = fmt_brl(pd.custo_direto_estimado_brl)
            ws["B5"].font = Font(size=11, color="595959")

        ws["A7"] = "Breakdown por categoria"
        ws["A7"].font = Font(bold=True, size=12, color="C00000")

        # Class O fix (XLSX): warning quando valor BRL pendente
        if pd.contingencia_valor_brl == 0 and pd.contingencia_percentual > 0:
            ws.cell(row=6, column=1, value="⚠ Valor em R$ pendente PFP DELP — o percentual é o teto calibrado").font = Font(italic=True, color="FFA500", size=10)
            ws.merge_cells("A6:D6")

        # Class P fix (XLSX): headers + dados ajustados para % worst-case (não BRL)
        headers = ["Flag", "Categoria", "Impacto % worst", "Descricao"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=8, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        for i, item in enumerate(pd.contingencia_breakdown, start=9):
            ws.cell(row=i, column=1, value=str(item.get("flag_id", "") or ""))
            ws.cell(row=i, column=2, value=str(item.get("categoria", "") or ""))
            ws.cell(row=i, column=3, value=float(item.get("impacto_pct", 0) or 0))
            ws.cell(row=i, column=4, value=str(item.get("descricao", "") or "")[:200])

        last_row = 8 + len(pd.contingencia_breakdown)
        if pd.contingencia_breakdown:
            total_pct = sum(float(item.get("impacto_pct", 0) or 0) for item in pd.contingencia_breakdown)
            ws.cell(row=last_row + 1, column=1, value="TOTAL").font = Font(bold=True)
            ws.cell(row=last_row + 1, column=3, value=total_pct).font = Font(bold=True, color="C00000")
            ws.cell(row=last_row + 1, column=4, value=f"Worst case agregado: {total_pct:.1f}% — calibrado para {pd.contingencia_percentual:.1f}%").font = Font(italic=True)
            ws.cell(row=last_row + 1, column=1).fill = self.gray_fill
            ws.cell(row=last_row + 1, column=3).fill = self.gray_fill
            ws.cell(row=last_row + 1, column=4).fill = self.gray_fill

        # Format percentage cells
        for r in range(9, last_row + 2):
            ws.cell(row=r, column=3).number_format = '0.0"%"'

        for c, w in [("A", 14), ("B", 22), ("C", 16), ("D", 65)]:
            ws.column_dimensions[c].width = w

    def _alertas_reuniao(self):
        ws = self.wb.create_sheet("Alertas Reuniao")
        pd = self.pd
        ws["A1"] = "Alertas para Reuniao de Fechamento (Etapa 13 IT-964)"
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="C00000")
        ws.merge_cells("A1:C1")

        ws["A3"] = f"Total: {len(pd.alertas_p1) + len(pd.alertas_p2) + len(pd.alertas_p3)} | P1: {len(pd.alertas_p1)} | P2: {len(pd.alertas_p2)} | P3: {len(pd.alertas_p3)}"
        ws["A3"].font = Font(italic=True, color="595959")
        ws.merge_cells("A3:C3")

        headers = ["Prioridade", "Tipo", "Descricao / Acao"]
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=5, column=j, value=h)
            c.font = self.header_font
            c.fill = self.header_fill
            c.alignment = self.center

        row = 6
        for prio, alertas, prio_color in [
            ("P1", pd.alertas_p1, "C00000"),
            ("P2", pd.alertas_p2, "FFA500"),
            ("P3", pd.alertas_p3, "1F6FB5"),
        ]:
            for a in alertas:
                # Class H fix (XLSX): alertas são strings formatadas no state.json
                texto = a.get("texto", a.get("label", str(a))) if isinstance(a, dict) else str(a)
                # Parse "P1-XXX — descrição" → tipo + descrição
                if " — " in texto:
                    tipo_part, desc_part = texto.split(" — ", 1)
                else:
                    tipo_part, desc_part = texto[:30], texto
                ws.cell(row=row, column=1, value=prio).font = Font(bold=True, color="FFFFFF")
                ws.cell(row=row, column=1).fill = PatternFill(start_color=prio_color, end_color=prio_color, fill_type="solid")
                ws.cell(row=row, column=1).alignment = self.center
                ws.cell(row=row, column=2, value=tipo_part[:50])
                ws.cell(row=row, column=3, value=desc_part[:400])
                ws.cell(row=row, column=3).alignment = self.left
                row += 1

        for c, w in [("A", 12), ("B", 30), ("C", 80)]:
            ws.column_dimensions[c].width = w
