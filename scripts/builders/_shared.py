"""Shared module: ProjectData, paleta DELP, helpers docx/xlsx, formatters,
loaders (state.json), and red-heuristics catalog.

This module is imported by the three builders (rtc_builder, vd002_builder,
slides_builder) and by the entrypoint scripts/generate-entregaveis.py.

Path math note: this file lives at scripts/builders/_shared.py; BUNDLE_ROOT
needs `.parent.parent.parent` (vs `.parent` when it lived in scripts/).
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

# ----- python-docx (used by RGBColor constants) -----
from docx.shared import RGBColor

# ----- python-pptx (for the *_PPT color constants used by slides) -----
from pptx.dml.color import RGBColor as PPTRGBColor


# =========================================================================
# CONSTANTES DE IDENTIDADE VISUAL DELP
# =========================================================================

DELP_RED_HEX = "C00000"
DELP_RED = RGBColor(0xC0, 0x00, 0x00)
DELP_DARK = RGBColor(0x1F, 0x1F, 0x1F)
DELP_GRAY = RGBColor(0x59, 0x59, 0x59)
DELP_GREEN = RGBColor(0x00, 0xA8, 0x6B)
DELP_AMBER = RGBColor(0xFF, 0xA5, 0x00)

DELP_RED_PPT = PPTRGBColor(0xC0, 0x00, 0x00)
DELP_DARK_PPT = PPTRGBColor(0x1F, 0x1F, 0x1F)
DELP_GRAY_PPT = PPTRGBColor(0x59, 0x59, 0x59)
DELP_GREEN_PPT = PPTRGBColor(0x00, 0xA8, 0x6B)
DELP_AMBER_PPT = PPTRGBColor(0xFF, 0xA5, 0x00)
DELP_WHITE_PPT = PPTRGBColor(0xFF, 0xFF, 0xFF)

FONT_PRIMARY = "Calibri"
FONT_TITLE = "Calibri"

# Logo path resolution.
# This file is at <bundle_root>/scripts/builders/_shared.py.
# Looks for logo at <bundle_root>/assets/delp-logo.png (RGB) and
# delp-logo-transparent.png (RGBA).
SCRIPT_DIR = Path(__file__).resolve().parent          # scripts/builders/
BUNDLE_ROOT = SCRIPT_DIR.parent.parent                # bundle root
LOGO_PATH = BUNDLE_ROOT / "assets" / "delp-logo.png"


def logo_available() -> bool:
    return LOGO_PATH.exists()


# =========================================================================
# DATA MODEL
# =========================================================================

@dataclass
class ProjectData:
    # Identificacao
    slug: str = ""
    title: str = ""
    cliente_final: str = "Nao identificado"
    cliente_direto: str = "Nao identificado"
    operador_final: str = ""
    escopo_resumo: str = ""
    data_analise: str = ""
    versao_documento: str = "v0.3.0"
    classificacao: str = "CONFIDENCIAL - USO INTERNO DELP"
    analista_ptc: str = "<a preencher>"

    # Tipo
    proposal_type: str = "compra"
    proposal_type_confidence: float = 0.0
    proposal_type_signals: list = field(default_factory=list)
    product_type: str = "subsea"
    product_type_confidence: float = 0.0
    product_type_signals: list = field(default_factory=list)

    # Modo 1 (checklist)
    docs_total: int = 0
    docs_recebidos: int = 0
    docs_pendentes: int = 0
    docs_ilegiveis: int = 0
    docs_fisicos: int = 0
    docs_criticos: int = 0
    docs_importantes: int = 0
    docs_referencia: int = 0
    pages_total: Optional[int] = None
    size_total_kb: Optional[int] = None
    flag_lacuna_critica: bool = False
    lacunas_criticas: list = field(default_factory=list)
    matriz_3x3: list = field(default_factory=lambda: [[0, 0, 0], [0, 0, 0], [0, 0, 0]])

    # Modo 2 (consolidado dos 5 outputs)
    masterplan_items_total: int = 0
    masterplan_confirmados: int = 0
    masterplan_premissas: int = 0
    masterplan_nao_identificados: int = 0
    masterplan_secoes: dict = field(default_factory=dict)  # secao -> {confirmados, premissas, nao_ident, flags}

    flags_bloqueantes: int = 0
    flags_relevantes: int = 0
    flags_observacoes: int = 0
    flags_consolidados: list = field(default_factory=list)  # [{flag_id, item_ref, tipo, severidade, label, acao, from_agent}]

    cgf_conflitos: list = field(default_factory=list)
    prioridade_1_items: list = field(default_factory=list)

    redteam_recommendation: str = ""
    redteam_patches: int = 0
    redteam_contradicoes: int = 0

    # v0.5.0 — modo2_detalhes (rich data from state.modo2.json, antes ignorada)
    modo2_agents: dict = field(default_factory=dict)
    # ↑ {agent_key: {total, confirmado, premissa, nao_identificado, bloqueantes, relevantes, observacoes,
    #                confidence_media, red_heuristics_fired, hh_ton_band_qualitative,
    #                section_labels, secoes_cobertas}}
    modo2_secao_11: dict = field(default_factory=dict)
    # ↑ {11_1_premissas_adotadas, 11_2_dados_indefinidos, ..., 11_6_revisoes_tecnicas_posteriores}
    modo2_lacunas_modo1_status: list = field(default_factory=list)
    # ↑ [{lacuna_id, label, status_pos_modo2, razao, followup_flag}]
    modo2_redteam_patches_detalhados: list = field(default_factory=list)
    # ↑ [{patch_id, tipo, alvo, descricao, aplicar_em}]
    modo2_redteam_summary: dict = field(default_factory=dict)
    # ↑ {items_auditados, alucinacoes, premissas_frouxas, contradicoes, nao_identificados_orfaos,
    #    paranoia_ratio, limite_paranoia, red_lines_preservadas, veredito}
    modo2_modo3_input_recommendations: list = field(default_factory=list)
    modo2_cost_total_tokens: int = 0
    modo2_cost_duration_minutes: int = 0

    # v0.5.2 — items detalhados (70 items: 21 tech + 13 commercial + 36 subsea + 6 flagger §11)
    masterplan_items: list = field(default_factory=list)

    # Modo 3 (vd002)
    medias_dim: dict = field(default_factory=lambda: {"d1": 0.0, "d2": 0.0, "d3": 0.0, "d4": 0.0, "d5": 0.0, "d6": 0.0})
    categorias_vd002: list = field(default_factory=list)  # 21 categorias com nome + 6 scores + comment
    categorias_atencao_critica: list = field(default_factory=list)  # score < 5

    contingencia_metodo: str = ""
    contingencia_valor_brl: float = 0.0
    contingencia_percentual: float = 0.0
    contingencia_breakdown: list = field(default_factory=list)  # [{categoria_id, label, impacto_brl}]
    custo_direto_estimado_brl: float = 0.0

    alertas_p1: list = field(default_factory=list)  # [{tipo, label, ref, acao}]
    alertas_p2: list = field(default_factory=list)
    alertas_p3: list = field(default_factory=list)

    recomendacao_geral: str = "atencao"
    recomendacao_justificativa: str = ""
    proximos_passos: list = field(default_factory=list)


# ============================================================
# RED HEURISTICS catalogo (v0.5.0 — exibir descricao curta na UI)
# Fonte: prompts modo2-*-specialist.md e modo2-commercial-log.md
# ============================================================

RED_HEURISTICS_CATALOG = {
    # Tech-Engineer (TECH-RH-*)
    "TECH-RH-001": "Cliente final ausente ou ambíguo no documento-mãe",
    "TECH-RH-002": "Norma técnica obsoleta (revisão > 2 versões atrás)",
    "TECH-RH-003": "Divergência COMPANY entre Modo 1 e SoW/QC Plan oficial",
    "TECH-RH-004": "Escopo §2 sem exclusões explícitas (risco scope creep)",
    "TECH-RH-005": "Normas duplicadas em rev incompatíveis (ex: N-133 vs GS EP)",
    # Commercial-Log (COM-RH-*)
    "COM-RH-001": "INCOTERM sem versão (2010 vs 2020 muda obrigações)",
    "COM-RH-002": "Garantia > 18 meses (CGF DELP padrão 12m)",
    "COM-RH-003": "Responsabilidade cumulativa > 10% (KB-04 §10.4 limite)",
    "COM-RH-004": "Multa > 0.5%/sem ou cap > 10% (CGF padrão)",
    "COM-RH-005": "Pagamento à vista sem adiantamento (fluxo de caixa)",
    "COM-RH-006": "Performance Bond sem cap ou > 10%",
    # Subsea-Specialist (SUB-RH-*)
    "SUB-RH-001": "Material em sour service sem MR0175 explícito",
    "SUB-RH-002": "WPQR/WPS quantidade não declarada explicitamente",
    "SUB-RH-003": "Lead time material crítico > 12 semanas sem fonte alternativa",
    "SUB-RH-004": "PWHT em material que dispensa (verificar SPS)",
    "SUB-RH-005": "DFT pintura sem valor numérico",
    "SUB-RH-006": "AVL Petrobras/COMPANY não fornecida",
    "SUB-RH-007": "Phased Array UT não previsto (subsea típico exige)",
    "SUB-RH-008": "Coupons WPQR insuficientes (mínimo 4 por procedimento)",
    "SUB-RH-009": "Data Book final N-2301 sem HH estimado",
    "SUB-RH-010": "HH/ton fora da banda (200-300 subsea analogy)",
    # Vasos-Specialist (VAS-RH-*) — futuro
    "VAS-RH-001": "Categoria ASME VIII sem cálculo memorial",
    "VAS-RH-002": "PWHT obrigatório sem forno calibrado declarado",
    # Estruturas-Specialist (EST-RH-*) — futuro
    "EST-RH-001": "AWS D1.1 sem declarar passe/material",
    "EST-RH-002": "Galvanização sem espessura declarada",
}


def heuristic_explain(rh_id: str) -> str:
    """Retorna descricao curta da red heuristic ou o id se nao catalogada."""
    return RED_HEURISTICS_CATALOG.get(rh_id, f"({rh_id} sem descricao catalogada)")


# =========================================================================
# FORMATTERS
# =========================================================================

def format_signal_line(s) -> str:
    """Class J fix: formata signal dict como string human-readable.
    Aceita dict (estruturado) ou string (legacy)."""
    if isinstance(s, str):
        return s[:300]
    if not isinstance(s, dict):
        return str(s)[:300]
    sig = str(s.get("signal", "") or "")
    peso = s.get("peso", "")
    source = s.get("source", {}) or {}
    doc = str(source.get("doc", "") or "")
    page = source.get("page")
    parts = [sig]
    if peso != "" and peso is not None:
        parts.append(f"(peso {peso})")
    if doc:
        loc = f"fonte: {doc}"
        if page is not None and page != "":
            loc += f" p.{page}"
        parts.append(f"— {loc}")
    return " ".join(parts)[:300]


def fmt_brl(value: float) -> str:
    try:
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ —"


def fmt_pct(value: float, decimals: int = 2) -> str:
    try:
        return f"{value:.{decimals}f}%".replace(".", ",")
    except Exception:
        return "—%"


# =========================================================================
# DATA LOADER (parseia outputs Modo 1+2+3 do projeto)
# =========================================================================

def parse_frontmatter(md_text: str) -> tuple[dict, str]:
    """Extrai YAML frontmatter de um markdown. Retorna (frontmatter_dict, body)."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", md_text, re.DOTALL)
    if not m:
        return {}, md_text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except Exception as e:
        print(f"[WARN] Frontmatter inválido: {e}")
        fm = {}
    return fm, m.group(2)


def read_md_safe(path: Path) -> tuple[dict, str]:
    if not path.exists():
        print(f"[WARN] Arquivo nao encontrado: {path}")
        return {}, ""
    try:
        txt = path.read_text(encoding="utf-8")
        return parse_frontmatter(txt)
    except Exception as e:
        print(f"[ERROR] Falha lendo {path}: {e}")
        return {}, ""


def read_json_safe(path: Path) -> dict:
    """Le um arquivo .json/.yaml/.yml que pode estar em formato YAML multi-documento
    (frontmatter + body YAML). Merge todos os documentos em um dict."""
    if not path.exists():
        print(f"[WARN] JSON nao encontrado: {path}")
        return {}
    try:
        txt = path.read_text(encoding="utf-8")
        # Tenta primeiro como JSON puro
        try:
            return json.loads(txt)
        except json.JSONDecodeError:
            pass
        # Fallback: YAML stream (multi-document, separados por ---)
        merged = {}
        try:
            for doc in yaml.safe_load_all(txt):
                if isinstance(doc, dict):
                    merged.update(doc)
        except Exception as e:
            print(f"[ERROR] Falha parseando {path} como YAML stream: {e}")
        return merged
    except Exception as e:
        print(f"[ERROR] Falha lendo {path}: {e}")
        return {}


def load_project(project_dir: Path) -> ProjectData:
    """v0.4.0 — Carrega outputs Modo 1+2+3 lendo state.json como single-source-of-truth.

    Tolerancia v0.1/v0.2: campos v0.2-only (categorias array, matriz_3x3, section_id) tem
    fallback com WARN explicito. Anti-silent-failure aborta se proposal_type_confidence==0.0
    OU items_total==0 com bloqueantes presentes.
    """
    pd = ProjectData()
    pd.slug = project_dir.name
    pd.data_analise = datetime.now().strftime("%Y-%m-%d")

    analises = project_dir / "analises"
    modo1 = analises / "modo1"
    modo2 = analises / "modo2"
    modo3 = analises / "modo3"

    # --- PRIMARY: ler 3 state.json (single-source-of-truth) ---
    state_modo1 = read_json_safe(modo1 / "state.json") or {}
    state_modo2 = read_json_safe(modo2 / "state.json") or {}
    state_modo3 = read_json_safe(modo3 / "state.json") or {}

    if not state_modo1 or not state_modo2 or not state_modo3:
        print("[ABORT] state.json ausente em pelo menos um Modo. Confirme que pipeline Modo 1+2+3 rodou completo.")
        sys.exit(2)

    schema_v1 = state_modo1.get("schema", "state.modo1.v0.1")
    schema_v2 = state_modo2.get("schema", "state.modo2.v0.1")
    schema_v3 = state_modo3.get("schema", "state.modo3.v0.1")
    print(f"[INFO] Schemas detectados: {schema_v1} | {schema_v2} | {schema_v3}")

    # --- Anti-silent-failure gates ---
    abort_reasons = []
    if float(state_modo1.get("proposal_type_confidence", 0.0) or 0.0) == 0.0:
        abort_reasons.append("state.modo1.proposal_type_confidence == 0.0 (contract violation)")
    items_total_m2 = int(state_modo2.get("items_total", 0) or 0)
    if items_total_m2 == 0 and (state_modo2.get("bloqueantes_top4") or state_modo2.get("items_breakdown")):
        abort_reasons.append("state.modo2.items_total == 0 mas bloqueantes/breakdown presentes (contract violation)")
    elif 0 < items_total_m2 < 50:
        print(f"[WARN] items_total={items_total_m2} (esperado >= 50 para compra subsea tipica)")

    if abort_reasons:
        print("[ABORT] anti-silent-failure violations:")
        for r in abort_reasons:
            print(f"  - {r}")
        sys.exit(2)

    # ============================================================
    # MODO 1 — proposal type + documentos + client_final + epc
    # ============================================================
    pd.proposal_type = str(state_modo1.get("proposal_type", "compra"))
    pd.proposal_type_confidence = float(state_modo1.get("proposal_type_confidence", 0.0) or 0.0)
    pd.product_type = str(state_modo1.get("product_type", "subsea"))
    pd.product_type_confidence = float(state_modo1.get("product_type_confidence", 0.0) or 0.0)

    # Class A fix: client_final + epc do state.json (campos presentes em v0.1)
    cf = state_modo1.get("client_final", {}) or {}
    epc = state_modo1.get("epc", {}) or {}
    pd.cliente_final = str(cf.get("nome", "Nao identificado") or "Nao identificado")
    pd.cliente_direto = str(epc.get("nome", pd.cliente_final) or pd.cliente_final)
    if cf.get("campo"):
        pd.operador_final = f"{cf.get('nome', '')} - {cf.get('campo', '')}".strip(" -")
    else:
        pd.operador_final = pd.cliente_final

    docs = state_modo1.get("documentos", {}) or {}
    pd.docs_total = int(docs.get("total", 0) or 0)
    pd.docs_recebidos = int(docs.get("recebidos", 0) or 0)
    pd.docs_pendentes = int(docs.get("pendentes", 0) or 0)
    pd.docs_ilegiveis = int(docs.get("ilegiveis", 0) or 0)
    pd.docs_criticos = int(docs.get("criticos", 0) or 0)
    pd.docs_importantes = int(docs.get("importantes", 0) or 0)
    pd.docs_referencia = int(docs.get("referencia", 0) or 0)
    pd.docs_fisicos = pd.docs_recebidos + pd.docs_ilegiveis
    pd.pages_total = docs.get("pages_total")
    pd.size_total_kb = docs.get("size_total_kb")

    # Class C fix: matriz_3x3 estruturada (v0.2) ou aproximacao proporcional (v0.1)
    mtx = docs.get("matriz_3x3")
    if mtx and isinstance(mtx, dict) and "recebidos" in mtx:
        rec, pen, ile = mtx["recebidos"], mtx["pendentes"], mtx["ilegiveis"]
        pd.matriz_3x3 = [
            [int(rec.get("criticos", 0) or 0), int(rec.get("importantes", 0) or 0), int(rec.get("referencia", 0) or 0)],
            [int(pen.get("criticos", 0) or 0), int(pen.get("importantes", 0) or 0), int(pen.get("referencia", 0) or 0)],
            [int(ile.get("criticos", 0) or 0), int(ile.get("importantes", 0) or 0), int(ile.get("referencia", 0) or 0)],
        ]
    else:
        # v0.1 fallback: derivar proporcionalmente
        t = max(1, pd.docs_total)
        def ratio(status_count, tipo_count):
            return int(round(status_count * tipo_count / t))
        pd.matriz_3x3 = [
            [ratio(pd.docs_recebidos, pd.docs_criticos), ratio(pd.docs_recebidos, pd.docs_importantes), ratio(pd.docs_recebidos, pd.docs_referencia)],
            [ratio(pd.docs_pendentes, pd.docs_criticos), ratio(pd.docs_pendentes, pd.docs_importantes), ratio(pd.docs_pendentes, pd.docs_referencia)],
            [ratio(pd.docs_ilegiveis, pd.docs_criticos), ratio(pd.docs_ilegiveis, pd.docs_importantes), ratio(pd.docs_ilegiveis, pd.docs_referencia)],
        ]
        if pd.docs_total > 0:
            print("[WARN] state.modo1.documentos.matriz_3x3 ausente (schema v0.1) - usando aproximacao proporcional. Re-rodar Modo 1 v0.2.0 para cross-tab exata.")

    # Class B fix: lacunas_criticas array direto de state.json
    pd.lacunas_criticas = list(state_modo1.get("lacunas_criticas", []) or [])
    pd.flag_lacuna_critica = any(l.get("criticidade") == "critico" for l in pd.lacunas_criticas)

    # tipo-detectado.json (signals)
    tipo = read_json_safe(modo1 / "tipo-detectado.json")
    if tipo:
        pd.proposal_type_signals = list(tipo.get("signals_proposal", tipo.get("proposal_type_signals", [])) or [])
        pd.product_type_signals = list(tipo.get("signals_product", tipo.get("product_type_signals", [])) or [])

    pd.title = pd.cliente_final if pd.cliente_final != "Nao identificado" else pd.slug
    pd.escopo_resumo = pd.slug.replace("P-", "").replace("-", " ").title()

    # ============================================================
    # MODO 2 — items + flags + bloqueantes + cgf_conflitos + redteam
    # ============================================================
    pd.masterplan_items_total = items_total_m2
    items_cons = state_modo2.get("items_consolidados", {}) or {}
    pd.masterplan_confirmados = int(items_cons.get("confirmado", 0) or 0)
    pd.masterplan_premissas = int(items_cons.get("premissa", 0) or 0)
    pd.masterplan_nao_identificados = int(items_cons.get("nao_identificado", 0) or 0)

    # Class F fix: flags_finais_pos_redteam (single source canonico)
    flags = state_modo2.get("flags_finais_pos_redteam", {}) or {}
    pd.flags_bloqueantes = int(flags.get("bloqueantes", 0) or 0)
    pd.flags_relevantes = int(flags.get("relevantes", 0) or 0)
    pd.flags_observacoes = int(flags.get("observacoes", 0) or 0)

    # Class N: distribuicao por secao via items_breakdown (Contract B2)
    # NAO dividir bloqueantes entre secoes (sem section_id, attribution e ambigua)
    for s in range(1, 12):
        pd.masterplan_secoes[s] = {"confirmados": 0, "premissas": 0, "nao_identificados": 0, "flags_b": 0, "flags_r": 0}
    items_bd = state_modo2.get("items_breakdown", {}) or {}
    section_map = {
        "tech_engineer": [1, 2, 3],
        "commercial_log": [9, 10],
        "subsea_specialist": [4, 5, 6, 7, 8],
        "vasos_specialist": [4, 5, 6, 7, 8],
        "estruturas_specialist": [4, 5, 6, 7, 8],
    }
    for agent_key, ag_counters in items_bd.items():
        if agent_key not in section_map:
            continue
        secs = section_map[agent_key]
        n = max(1, len(secs))
        for s in secs:
            pd.masterplan_secoes[s]["confirmados"] += int(ag_counters.get("confirmado", 0) or 0) // n
            pd.masterplan_secoes[s]["premissas"] += int(ag_counters.get("premissa", 0) or 0) // n
            pd.masterplan_secoes[s]["nao_identificados"] += int(ag_counters.get("nao_identificado", 0) or 0) // n

    # Class E + G fix: bloqueantes_top4 do state.json
    bloqueantes_top4 = state_modo2.get("bloqueantes_top4", []) or []

    # Class N (v0.2): attribution real via section_id se disponivel
    for b in bloqueantes_top4:
        sid = b.get("section_id")
        if isinstance(sid, int) and 1 <= sid <= 11:
            pd.masterplan_secoes[sid]["flags_b"] += 1

    # Class E fix: cgf_conflitos derivados de bloqueantes_top4 (CGF/GTC/STC/Cl.X keywords)
    cgf_keywords = ["CGF", "GTC", "STC", "Cl.7.6", "Cl.11.1", "Cl.10.4", "Cl.9", "Cl.12.2", "Art.4.1"]
    pd.cgf_conflitos = []
    for b in bloqueantes_top4:
        label = str(b.get("label", "") or "")
        if any(k in label for k in cgf_keywords):
            pd.cgf_conflitos.append({
                "flag_id": str(b.get("flag_id", "")),
                "label": label,
                "severidade": "ALTA",
                "proposed_action": str(b.get("proposed_action", "")),
                "section": str(b.get("section_id", "") or ""),
            })

    # Class F+G fix: flags_consolidados (lista completa pra tabela Flags do XLSX)
    # v0.5.1: TENTAR ler todas as 3 categorias (BLOQ+REL+OBS) do body markdown
    # de riscos-flagger.md. Fallback se ausente: só bloqueantes_top4.
    pd.flags_consolidados = []
    _fm_flagger, _body_flagger = read_md_safe(modo2 / "riscos-flagger.md")
    if _body_flagger:
        all_flags = parse_riscos_flagger_all_flags(_body_flagger)
        if all_flags:
            pd.flags_consolidados = all_flags
            print(f"[INFO] Flags consolidados via riscos-flagger.md body: "
                  f"{sum(1 for f in all_flags if f['tipo']=='bloqueante')}B + "
                  f"{sum(1 for f in all_flags if f['tipo']=='relevante')}R + "
                  f"{sum(1 for f in all_flags if f['tipo']=='observacao')}O = {len(all_flags)} total")

    # Fallback se parse falhou: só BLOQUEANTES do state.json
    if not pd.flags_consolidados:
        for b in bloqueantes_top4:
            pd.flags_consolidados.append({
                "flag_id": str(b.get("flag_id", "")),
                "label": str(b.get("label", "")),
                "severidade": "bloqueante",
                "tipo": "bloqueante",
                "prioridade": int(b.get("prioridade", 1) or 1),
                "source_agent": str(b.get("source_agent", "")),
                "source_item_id": "",
                "flag_reason": str(b.get("impacto_potencial", "")),
                "proposed_action": str(b.get("proposed_action", "")),
                "red_heuristic": "",
            })
        print(f"[WARN] riscos-flagger.md body nao parseado — usando apenas bloqueantes_top4 ({len(pd.flags_consolidados)} BLOQUEANTES)")

    pd.prioridade_1_items = [str(b.get("flag_id", "")) for b in bloqueantes_top4]

    # Redteam summary
    rt_summary = state_modo2.get("redteam_summary", {}) or {}
    pd.redteam_patches = len(state_modo2.get("redteam_patches", []) or [])
    pd.redteam_contradicoes = int(rt_summary.get("contradicoes", 0) or 0)
    pd.redteam_recommendation = str(rt_summary.get("veredito", "") or "")

    # v0.5.0 — modo2_detalhes (rich data antes ignorada)
    AGENT_SECTION_MAP = {
        "tech_engineer": {"label": "Tech-Engineer", "secoes": [1, 2, 3], "secoes_label": "§1+§2+§3 Identificacao+Escopo+Normas"},
        "commercial_log": {"label": "Commercial-Log", "secoes": [9, 10], "secoes_label": "§9+§10 Logistica+Comercial"},
        "subsea_specialist": {"label": "Subsea-Specialist", "secoes": [4, 5, 6, 7, 8], "secoes_label": "§4-§8 Materiais/Soldagem/END/Pintura/Documentacao"},
        "vasos_specialist": {"label": "Vasos-Specialist", "secoes": [4, 5, 6, 7, 8], "secoes_label": "§4-§8 (vasos)"},
        "estruturas_specialist": {"label": "Estruturas-Specialist", "secoes": [4, 5, 6, 7, 8], "secoes_label": "§4-§8 (estruturas)"},
    }
    pd.modo2_agents = {}
    for agent_key, agent_counters in items_bd.items():
        if agent_key not in AGENT_SECTION_MAP:
            continue
        meta = AGENT_SECTION_MAP[agent_key]
        pd.modo2_agents[agent_key] = {
            "label": meta["label"],
            "secoes": meta["secoes"],
            "secoes_label": meta["secoes_label"],
            "total": int(agent_counters.get("total", 0) or 0),
            "confirmado": int(agent_counters.get("confirmado", 0) or 0),
            "premissa": int(agent_counters.get("premissa", 0) or 0),
            "nao_identificado": int(agent_counters.get("nao_identificado", 0) or 0),
            "bloqueantes": int(agent_counters.get("bloqueantes", 0) or 0),
            "relevantes": int(agent_counters.get("relevantes", 0) or 0),
            "observacoes": int(agent_counters.get("observacoes", 0) or 0),
            "confidence_media": float(agent_counters.get("confidence_media", 0) or 0),
            "red_heuristics_fired": list(agent_counters.get("red_heuristics_fired", []) or []),
            "hh_ton_band_qualitative": str(agent_counters.get("hh_ton_band_qualitative", "") or ""),
            "hh_ton_dentro_banda": bool(agent_counters.get("hh_ton_dentro_banda", False)),
            "cgf_conflitos": int(agent_counters.get("cgf_conflitos", 0) or 0),
        }

    # secao_11 narrativas (6 questoes MASTERPLAN §11)
    pd.modo2_secao_11 = dict(state_modo2.get("secao_11_riscos", {}) or {})

    # Lacunas Modo 1 status pos-Modo 2 (como Modo 2 reduziu/resolveu cada lacuna)
    pd.modo2_lacunas_modo1_status = list(state_modo2.get("lacunas_modo1_status", []) or [])

    # Redteam patches detalhados (objetos completos, nao so contagem)
    pd.modo2_redteam_patches_detalhados = list(state_modo2.get("redteam_patches", []) or [])

    # Redteam summary completo
    pd.modo2_redteam_summary = {
        "items_auditados": int(rt_summary.get("items_auditados", 0) or 0),
        "alucinacoes": int(rt_summary.get("alucinacoes", 0) or 0),
        "premissas_frouxas": int(rt_summary.get("premissas_frouxas", 0) or 0),
        "contradicoes": int(rt_summary.get("contradicoes", 0) or 0),
        "nao_identificados_orfaos": int(rt_summary.get("nao_identificados_orfaos", 0) or 0),
        "paranoia_ratio": float(rt_summary.get("paranoia_ratio", 0) or 0),
        "limite_paranoia": float(rt_summary.get("limite_paranoia", 0.15) or 0.15),
        "red_lines_preservadas": int(rt_summary.get("red_lines_preservadas", 0) or 0),
        "veredito": str(rt_summary.get("veredito", "") or ""),
    }

    pd.modo2_modo3_input_recommendations = list(state_modo2.get("modo3_input_recommendations", []) or [])
    pd.modo2_cost_total_tokens = int(state_modo2.get("cost_total_modo2_tokens", 0) or 0)
    pd.modo2_cost_duration_minutes = int(state_modo2.get("cost_total_modo2_duration_minutes_wallclock_estimate", 0) or 0)

    # v0.5.2 — Items detalhados de cada agente Modo 2 (parseados do body markdown)
    pd.masterplan_items = []
    agent_file_map = [
        ("tech-engineer.md", "tech_engineer"),
        ("commercial-log.md", "commercial_log"),
        ("subsea-specialist.md", "subsea_specialist"),
        ("vasos-specialist.md", "vasos_specialist"),
        ("estruturas-specialist.md", "estruturas_specialist"),
        ("riscos-flagger.md", "riscos_flagger"),
    ]
    for arq, agent_key in agent_file_map:
        path = modo2 / arq
        if not path.exists():
            continue
        _fm, body_agent = read_md_safe(path)
        if not body_agent:
            continue
        parsed = parse_modo2_agent_items(body_agent, agent_key)
        if parsed:
            pd.masterplan_items.extend(parsed)
    if pd.masterplan_items:
        print(f"[INFO] Items MASTERPLAN parseados: {len(pd.masterplan_items)} total "
              f"({sum(1 for i in pd.masterplan_items if i.get('agent_key')=='tech_engineer')} tech + "
              f"{sum(1 for i in pd.masterplan_items if i.get('agent_key')=='commercial_log')} commercial + "
              f"{sum(1 for i in pd.masterplan_items if i.get('agent_key')=='subsea_specialist')} subsea + "
              f"{sum(1 for i in pd.masterplan_items if i.get('agent_key')=='riscos_flagger')} flagger §11)")
    else:
        print(f"[WARN] Nenhum item MASTERPLAN parseado dos arquivos modo2/*.md")

    # ============================================================
    # MODO 3 — recomendacao + vd002 categorias + contingencia + alertas
    # ============================================================
    pd.recomendacao_geral = str(state_modo3.get("recomendacao_geral", "atencao") or "atencao")
    # Class K fix: rationale completo (parágrafo narrativo)
    pd.recomendacao_justificativa = str(state_modo3.get("recomendacao_rationale", "") or "")

    vd002 = state_modo3.get("vd002_completo", {}) or {}

    # medias_por_dimensao (v0.1 long keys OR v0.2 short keys; fallback)
    medias = vd002.get("medias_por_dimensao", {}) or {}
    def get_dim_value(*keys):
        for k in keys:
            if k in medias and medias[k] is not None:
                try:
                    return float(medias[k])
                except (TypeError, ValueError):
                    pass
        return 0.0
    pd.medias_dim["d1"] = get_dim_value("d1", "d1_clareza", "d1_clareza_media")
    pd.medias_dim["d2"] = get_dim_value("d2", "d2_completude", "d2_completude_media")
    pd.medias_dim["d3"] = get_dim_value("d3", "d3_consistencia", "d3_consistencia_media")
    pd.medias_dim["d4"] = get_dim_value("d4", "d4_risco", "d4_risco_invertido", "d4_risco_media")
    pd.medias_dim["d5"] = get_dim_value("d5", "d5_premissa", "d5_premissa_invertido", "d5_premissa_media")
    # d6: numeric ou distribuicao
    d6_dist = medias.get("d6_impacto_distribuicao") or medias.get("d6_distribuicao")
    if isinstance(d6_dist, dict):
        alto = int(d6_dist.get("alto", 0) or 0)
        medio = int(d6_dist.get("medio", 0) or 0)
        baixo = int(d6_dist.get("baixo", 0) or 0)
        total = alto + medio + baixo
        pd.medias_dim["d6"] = ((alto * 8) + (medio * 5) + (baixo * 2)) / total if total > 0 else 0.0
    else:
        pd.medias_dim["d6"] = get_dim_value("d6_numeric", "d6")

    # Class D fix: categorias array obrigatorio (v0.2) ou fallback preview Modo 2 (9 linhas)
    cats = vd002.get("categorias")
    if isinstance(cats, list) and len(cats) > 0:
        pd.categorias_vd002 = []
        for c in cats:
            d1 = float(c.get("d1", 0) or 0)
            d2 = float(c.get("d2", 0) or 0)
            d3 = float(c.get("d3", 0) or 0)
            d4 = float(c.get("d4", 0) or 0)
            d5 = float(c.get("d5", 0) or 0)
            d6_label = str(c.get("d6_label", c.get("d6_impacto", "medio")) or "medio")
            d6_numeric = int(c.get("d6_numeric", {"baixo": 2, "medio": 5, "alto": 8}.get(d6_label, 5)) or 5)
            score_medio = (d1 + d2 + d3 + (10 - d4) + (10 - d5)) / 5
            pd.categorias_vd002.append({
                "id": int(c.get("id", 0) or 0),
                "nome": str(c.get("nome", "") or ""),
                "d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5,
                "d6_numeric": d6_numeric, "d6_label": d6_label,
                "nota": str(c.get("nota", "") or ""),
                "score_medio": round(score_medio, 2),
            })
        if len(pd.categorias_vd002) < 21:
            print(f"[WARN] state.modo3.vd002_completo.categorias tem {len(pd.categorias_vd002)} entradas (esperado 21). Re-rodar Modo 3 v0.2.0 para array completo.")
    else:
        # v0.1 fallback: lift de state_modo2.vd002_preview_score.categorias (9 linhas)
        preview = (state_modo2.get("vd002_preview_score", {}) or {}).get("categorias", []) or []
        pd.categorias_vd002 = []
        for c in preview:
            d1 = float(c.get("d1_clareza", c.get("d1", 0)) or 0)
            d2 = float(c.get("d2_completude", c.get("d2", 0)) or 0)
            d3 = float(c.get("d3_consistencia", c.get("d3", 0)) or 0)
            d4 = float(c.get("d4_risco", c.get("d4", 0)) or 0)
            d5 = float(c.get("d5_premissa", c.get("d5", 0)) or 0)
            d6_label = str(c.get("d6_impacto", c.get("d6_label", "medio")) or "medio")
            d6_numeric = {"baixo": 2, "medio": 5, "alto": 8}.get(d6_label, 5)
            score_medio = (d1 + d2 + d3 + (10 - d4) + (10 - d5)) / 5
            pd.categorias_vd002.append({
                "id": int(c.get("id", 0) or 0),
                "nome": str(c.get("nome", "") or ""),
                "d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5,
                "d6_numeric": d6_numeric, "d6_label": d6_label,
                "nota": str(c.get("nota", "") or ""),
                "score_medio": round(score_medio, 2),
            })
        if pd.categorias_vd002:
            print(f"[WARN] state.modo3.vd002_completo.categorias ausente (schema v0.1) - usando preview Modo 2 ({len(pd.categorias_vd002)}/21 categorias). Re-rodar Modo 3 v0.2.0 para 21 completas.")
        else:
            print("[WARN] Nenhuma categoria VD-002 disponivel em state.json. VD-002 tabela ficara vazia.")

    # v0.4.0 — top 5 piores categorias por score_medio (fórmula invertida).
    # Com D4/D5 invertidos a média típica fica 7-9; valores < 7 já indicam atenção.
    # Apresentar top 5 worst (independente do absoluto) garante que sempre há algo a destacar
    # ao analista sem trigger de threshold rígido.
    sorted_cats = sorted(pd.categorias_vd002, key=lambda c: c.get("score_medio", 10))
    pd.categorias_atencao_critica = [c for c in sorted_cats[:5] if c.get("score_medio", 10) < 8.5]

    # Contingencia (state.json com flat top-level keys nao aplicavel aqui — state.json mantem nested)
    cont = state_modo3.get("contingencia", {}) or {}
    pd.contingencia_metodo = str(cont.get("metodo", "") or "")
    pd.contingencia_percentual = float(cont.get("percentual_calibrado", 0) or 0)
    valor_brl = cont.get("valor_brl")
    pd.contingencia_valor_brl = float(valor_brl) if (valor_brl is not None and valor_brl != "") else 0.0

    # Class P fix: contingencia breakdown do state.json
    pd.contingencia_breakdown = []
    for b in (cont.get("breakdown_principais_impactos_pct", []) or []):
        pd.contingencia_breakdown.append({
            "flag_id": str(b.get("flag_id", "")),
            "categoria": str(b.get("categoria", "")),
            "impacto_pct": float(b.get("impacto_pct_worst", 0) or 0),
            "descricao": str(b.get("descricao", "")),
        })

    # Class H fix: alertas do state.json (P1_top, P2_top, P3_top arrays separados)
    alertas = state_modo3.get("alertas_reuniao_fechamento_etapa13", {}) or {}
    pd.alertas_p1 = list(alertas.get("P1_top", []) or [])
    pd.alertas_p2 = list(alertas.get("P2_top", []) or [])
    pd.alertas_p3 = list(alertas.get("P3_top", []) or [])

    # Class I fix: proximos_passos formatados (nao YAML raw)
    next_steps = state_modo3.get("next_steps", {}) or {}
    pd.proximos_passos = []
    if next_steps:
        variantes = next_steps.get("modo4_variantes", {}) or {}
        if variantes.get("modo4_full_office"):
            pd.proximos_passos.append(f"Modo 4 full: {variantes['modo4_full_office']}")
        if next_steps.get("reuniao_fechamento_etapa13"):
            pd.proximos_passos.append(f"Reuniao Fechamento (Etapa 13 IT-964): {next_steps['reuniao_fechamento_etapa13']}")
        if next_steps.get("diretoria_etapa18"):
            pd.proximos_passos.append(f"Diretoria (Etapa 18): {next_steps['diretoria_etapa18']}")

    # Custo direto estimado (heuristica)
    if pd.contingencia_valor_brl and pd.contingencia_percentual:
        pd.custo_direto_estimado_brl = pd.contingencia_valor_brl / (pd.contingencia_percentual / 100.0)

    return pd

def parse_modo2_agent_items(body: str, agent_key: str) -> list[dict]:
    """v0.5.2 — Parser unificado de items dos agentes Modo 2.

    Estrutura: todos os 4 agentes (tech, commercial, subsea, riscos-flagger §11)
    usam ```yaml ... ``` fenced blocks.
    - tech-engineer + subsea-specialist: 1 bloco com lista `items:`
    - commercial-log: 13 blocos individuais (cada um com `id:` no topo)
    - riscos-flagger: 1 bloco com lista `items_secao_11:`

    Retorna lista unificada de dicts. Cada item enriquecido com:
      `agent_key` (qual agente produziu), `section_id` (numero da §, derivado do id),
      `item_num` (numero do item dentro da §).
    """
    if not body:
        return []

    items: list[dict] = []

    # Padrão 1: ```yaml fenced blocks``` (tech-engineer, commercial-log, subsea v0.2, riscos-flagger)
    for m in re.finditer(r"```yaml\s*\n(.*?)\n```", body, re.DOTALL):
        block = m.group(1)
        try:
            data = yaml.safe_load(block)
        except yaml.YAMLError as e:
            print(f"[WARN] YAML parse falhou em bloco fenced do {agent_key}: {e}")
            continue
        if not isinstance(data, dict):
            continue
        for list_key in ("items", "items_secao_11"):
            if list_key in data and isinstance(data[list_key], list):
                for item in data[list_key]:
                    if isinstance(item, dict) and "id" in item:
                        items.append(item)
                break
        else:
            if "id" in data:
                items.append(data)

    # Padrão 2: `^items:` ou `^items_secao_11:` sem fence (subsea-specialist v0.1)
    # Busca: linha começando com `items:` ou `items_secao_11:` em coluna 0,
    # consome até proxima `^## `, `^# `, OU `^---` (horizontal rule markdown).
    if not items:
        for raw_key in ("items", "items_secao_11"):
            pattern = rf"^{raw_key}:\s*\n"
            m = re.search(pattern, body, re.MULTILINE)
            if not m:
                continue
            start = m.start()
            rest = body[m.end():]
            # End ao chegar em proxima secao ou hr markdown `---` em coluna 0
            end_match = re.search(r"^#{1,3}\s|^---\s*$", rest, re.MULTILINE)
            block = body[start: m.end() + end_match.start()] if end_match else body[start:]
            # Usa safe_load_all para handle multi-doc, pega primeiro doc com a chave
            try:
                docs = list(yaml.safe_load_all(block))
            except yaml.YAMLError as e:
                print(f"[WARN] YAML parse falhou em bloco no-fence do {agent_key}: {e}")
                continue
            for data in docs:
                if isinstance(data, dict) and raw_key in data and isinstance(data[raw_key], list):
                    for item in data[raw_key]:
                        if isinstance(item, dict) and "id" in item:
                            items.append(item)
                    break
            if items:
                break

    # Enriquecer cada item com agent_key + section_id + item_num
    enriched = []
    for item in items:
        item_id = str(item.get("id", "") or "")
        # padrao: m2.<agent>.<section>.<n>  ex: m2.tech.1.1, m2.commercial.9.3, m2.flagger.11.4
        parts = item_id.split(".")
        section_id = 0
        item_num = 0
        if len(parts) >= 4:
            try:
                section_id = int(parts[2])
                item_num = int(parts[3])
            except ValueError:
                pass

        enriched_item = dict(item)
        enriched_item["agent_key"] = agent_key
        enriched_item["section_id"] = section_id
        enriched_item["item_num"] = item_num
        enriched.append(enriched_item)

    return enriched


def parse_riscos_flagger_all_flags(body: str) -> list[dict]:
    """v0.5.1 — Parser dedicado das 3 tabelas markdown de riscos-flagger.md:
    `### 🔴 BLOQUEANTES`, `### 🟡 RELEVANTES`, `### 🔵 OBSERVAÇÕES`.

    Retorna lista unificada com TODAS as flags (~31 no SAIPEM piloto).
    Cada item: {flag_id, label, severidade, prioridade, source_agent, source_item_id,
                flag_reason, proposed_action, red_heuristic, tipo}.

    Formato das tabelas (BLOQ + REL = 9 cols; OBS = 8 cols, sem red_heuristic):
    | flag_id | label | severidade | prioridade | source_agent_list | source_item_id(s) |
    | flag_reason | proposed_action | [red_heuristic_triggered] |
    """
    if not body:
        return []

    flags: list[dict] = []

    # Cada seção tem um marker visual diferente; busca pelo nome + emoji
    section_specs = [
        ("BLOQUEANTES", "bloqueante", r"###[^\n]*BLOQUEANTE"),
        ("RELEVANTES", "relevante", r"###[^\n]*RELEVANTE"),
        ("OBSERVAÇÕES", "observacao", r"###[^\n]*OBSERVA[ÇC][AÃ]O|###[^\n]*OBSERVA[ÇC][OÕ]ES"),
    ]

    for severidade_label, tipo, header_pattern in section_specs:
        section_match = re.search(header_pattern, body, re.MULTILINE | re.IGNORECASE)
        if not section_match:
            continue
        start = section_match.end()
        # Acha o proximo `### ` ou `## ` para delimitar
        rest = body[start:]
        end_match = re.search(r"^#{2,3}\s", rest, re.MULTILINE)
        section = rest[: end_match.start()] if end_match else rest

        for line in section.splitlines():
            stripped = line.strip()
            if not (stripped.startswith("| FLAG-") or stripped.startswith("|FLAG-")):
                continue
            # Split by |, drop first/last empty cells from leading/trailing |
            cols = [c.strip() for c in stripped.split("|")]
            cols = [c for c in cols if c]  # drop empty cells from start/end
            if len(cols) < 7:
                continue

            flag_id = cols[0]
            label = cols[1]
            # cols[2] = "🔴 BLOQUEANTE" (severidade visual) — already encoded in our `severidade_label`
            prioridade_str = cols[3] if len(cols) > 3 else ""
            prioridade_match = re.search(r"\d+", prioridade_str)
            prioridade = int(prioridade_match.group()) if prioridade_match else 0

            source_agent = cols[4] if len(cols) > 4 else ""
            source_item = cols[5] if len(cols) > 5 else ""
            flag_reason = cols[6] if len(cols) > 6 else ""
            proposed_action = cols[7] if len(cols) > 7 else ""
            red_heuristic = cols[8] if len(cols) > 8 else ""

            flags.append({
                "flag_id": flag_id,
                "label": label,
                "severidade": severidade_label,
                "tipo": tipo,
                "prioridade": prioridade,
                "source_agent": source_agent,
                "source_item_id": source_item,
                "flag_reason": flag_reason,
                "proposed_action": proposed_action,
                "red_heuristic": red_heuristic if red_heuristic != "—" else "",
            })

    return flags


# ---------------------------------------------------------------------------
# Vendor inliner for HTMLBuilder (Group 3 / v0.6.0)
# ---------------------------------------------------------------------------


class VendorAssetsMissing(RuntimeError):
    """Raised when vendor dir or required asset is absent."""


class VendorSHAError(RuntimeError):
    """Raised when an asset's SHA-256 does not match its MANIFEST entry."""


class VendorInliner:
    """Inlines Chart.js + Mermaid + D3 + Inter fonts into HTML.

    Validates each asset's SHA-256 against the MANIFEST before reading.
    Run `python scripts/fetch-vendor-assets.py` to populate the vendor dir.
    """

    def __init__(self, vendor_dir: Path):
        self.vendor_dir = vendor_dir
        manifest_path = vendor_dir / "MANIFEST.json"
        if not manifest_path.exists():
            raise VendorAssetsMissing(
                f"MANIFEST.json nao encontrado em {manifest_path}. "
                f"Rode: python scripts/fetch-vendor-assets.py"
            )
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.manifest_timestamp = self.manifest["generated_at"]

    def _target_for(self, asset_name: str) -> Path:
        if asset_name.startswith("inter-"):
            return self.vendor_dir / "fonts" / asset_name
        return self.vendor_dir / asset_name

    def _read_validated(self, asset_name: str, meta: dict) -> bytes:
        target = self._target_for(asset_name)
        if not target.exists():
            raise VendorAssetsMissing(
                f"{asset_name} ausente em {target}. Rode fetch-vendor-assets.py."
            )
        data = target.read_bytes()
        actual_sha = hashlib.sha256(data).hexdigest()
        expected_sha = meta.get("sha256")
        if not expected_sha:
            raise VendorSHAError(
                f"{asset_name} sem SHA no MANIFEST (sha256 is null/empty). "
                f"Build-time inlining exige SHA pinned. "
                f"Rode: python scripts/fetch-vendor-assets.py --update-manifest"
            )
        if actual_sha != expected_sha:
            raise VendorSHAError(
                f"{asset_name} SHA mismatch.\n"
                f"  expected: {expected_sha}\n  actual:   {actual_sha}"
            )
        return data

    def inline_all(self) -> str:
        """Retorna bloco HTML combinado: <style>@font-face...</style> + <script>JS</script>."""
        parts = []
        font_css_pieces = []

        for asset_name, meta in self.manifest["assets"].items():
            if not asset_name.startswith("inter-"):
                continue
            weight = asset_name.replace("inter-", "").replace(".woff2", "")
            data = self._read_validated(asset_name, meta)
            b64 = base64.b64encode(data).decode("ascii")
            font_css_pieces.append(
                f"@font-face{{font-family:'Inter';font-weight:{weight};"
                f"font-style:normal;font-display:swap;"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}"
            )
        if font_css_pieces:
            parts.append("<style>" + "".join(font_css_pieces) + "</style>")

        for asset_name, meta in self.manifest["assets"].items():
            if not asset_name.endswith(".js"):
                continue
            data = self._read_validated(asset_name, meta)
            js_text = data.decode("utf-8")
            parts.append(f"<script>/* {asset_name} v{meta['version']} */{js_text}</script>")

        return "\n".join(parts)
