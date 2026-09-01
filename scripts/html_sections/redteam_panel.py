# scripts/html_sections/redteam_panel.py
"""§4.5 Red-team audit panel — veredito + 6 KPIs + gauge paranoia + patches.

Lê duas fontes em `ProjectData`:
- `modo2_redteam_summary` (dict): items_auditados, alucinacoes,
   premissas_frouxas, contradicoes, nao_identificados_orfaos,
   paranoia_ratio, limite_paranoia, red_lines_preservadas, veredito.
- `modo2_redteam_patches_detalhados` (list[dict]): cada patch tem
   patch_id, tipo, alvo, descricao, aplicar_em (este último opcional).

Skip-aware: se `proposal_type == 'estimativa'`, retorna `skip=True` —
o gate adversarial é pulado para esse tipo (CLAUDE.md §6.4). O template
renderiza um placeholder explicativo em vez do dashboard completo.

Gauge convention (consumida pelo SVG no partial):
    angle = ratio * π  (0.0 = ponteiro à esquerda em 180°, 1.0 = direita em 0°)

Veredito map (case-insensitive, .upper() antes de lookup):
    SAUDAVEL    -> verde escuro (#2d6a4f)
    COMPROMETIDO-> vermelho DELP (#C00000)
    default     -> cinza neutro (#888)
"""
from __future__ import annotations

import math

from builders._shared import ProjectData


VEREDITO_COLORS: dict[str, str] = {
    "SAUDAVEL": "#2d6a4f",       # verde
    "COMPROMETIDO": "#C00000",   # DELP red
}
VEREDITO_DEFAULT_COLOR = "#888"

# Limiares de paranoia (consistentes com limite_paranoia padrão 0.15
# declarado no schema state.modo2). < 0.05 saudável, 0.05-0.15 amber, > 0.15 red.
PARANOIA_GREEN_MAX = 0.05
PARANOIA_AMBER_MAX = 0.15

PARANOIA_BAND_COLORS = {
    "green": "#2d6a4f",
    "amber": "#f59e0b",
    "red": "#C00000",
}


def _clamp01(value) -> float:
    """Clamp em [0,1] tolerando None/strings/NaN."""
    try:
        v = float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0
    if v != v:  # NaN
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _paranoia_band(ratio: float) -> str:
    """Retorna 'green' / 'amber' / 'red' baseado nos limiares fixos."""
    if ratio < PARANOIA_GREEN_MAX:
        return "green"
    if ratio < PARANOIA_AMBER_MAX:
        return "amber"
    return "red"


def _normalize_veredito(raw: str) -> str:
    """Normaliza 'saudavel'/'SAUDAVEL'/'Saudável' -> 'SAUDAVEL'."""
    if not raw:
        return ""
    s = str(raw).strip().upper()
    # Remove acentos básicos
    s = (s.replace("Á", "A").replace("É", "E").replace("Í", "I")
           .replace("Ó", "O").replace("Ú", "U").replace("Ç", "C"))
    return s


def _build_kpis(summary: dict) -> list[dict]:
    """6 KPI cards na ordem canônica."""
    def _int(key: str) -> int:
        try:
            return int(summary.get(key, 0) or 0)
        except (TypeError, ValueError):
            return 0

    paranoia_ratio = _clamp01(summary.get("paranoia_ratio", 0.0))
    return [
        {"label": "items auditados", "value": _int("items_auditados"),
         "kind": "count"},
        {"label": "alucinações", "value": _int("alucinacoes"),
         "kind": "count", "severity": "red"},
        {"label": "premissas frouxas", "value": _int("premissas_frouxas"),
         "kind": "count", "severity": "amber"},
        {"label": "contradições", "value": _int("contradicoes"),
         "kind": "count", "severity": "red"},
        {"label": "paranoia ratio", "value": f"{paranoia_ratio:.3f}",
         "kind": "ratio"},
        {"label": "red lines preservadas", "value": _int("red_lines_preservadas"),
         "kind": "count", "severity": "ok"},
    ]


def _build_patches(raw_patches: list) -> list[dict]:
    """Normaliza cada patch para o template — campos opcionais ganham default."""
    out: list[dict] = []
    for p in raw_patches or []:
        if not isinstance(p, dict):
            continue
        out.append({
            "patch_id": str(p.get("patch_id", "") or ""),
            "tipo": str(p.get("tipo", "") or ""),
            "alvo": str(p.get("alvo", "") or ""),
            "descricao": str(p.get("descricao", "") or "")[:600],
            "aplicar_em": str(p.get("aplicar_em", "") or "") or "—",
        })
    return out


def _build_skip_context(razao: str) -> dict:
    """Shape mínima quando o gate é pulado (estimativa)."""
    return {
        "skip": True,
        "razao": razao,
        "veredito": "",
        "veredito_cor": VEREDITO_DEFAULT_COLOR,
        "paranoia_ratio": 0.0,
        "paranoia_pct": 0,
        "paranoia_band": "green",
        "paranoia_color": PARANOIA_BAND_COLORS["green"],
        "paranoia_needle_angle": 0.0,
        "limite_paranoia": 0.15,
        "kpis": [],
        "patches": [],
        "tipos_disponiveis": [],
    }


def render_context(data: ProjectData) -> dict:
    """Contexto para `partials/redteam_panel.html.j2`. Pura — sem I/O."""
    proposal_type = str(getattr(data, "proposal_type", "") or "").lower().strip()
    if proposal_type == "estimativa":
        return _build_skip_context(
            "Proposta tipo estimativa pula o gate adversarial red-team "
            "(CLAUDE.md §6.4). Sem dados de auditoria para exibir."
        )

    summary = dict(getattr(data, "modo2_redteam_summary", {}) or {})
    patches_raw = list(getattr(data, "modo2_redteam_patches_detalhados", []) or [])

    veredito = _normalize_veredito(summary.get("veredito", ""))
    veredito_cor = VEREDITO_COLORS.get(veredito, VEREDITO_DEFAULT_COLOR)

    paranoia_ratio = _clamp01(summary.get("paranoia_ratio", 0.0))
    band = _paranoia_band(paranoia_ratio)
    # Angle em radianos: 0.0 -> 180° (π), 1.0 -> 0°. No partial usamos isso pra
    # rotacionar a needle no semicírculo de 180° -> 0° = π * (1 - ratio).
    # Aqui retornamos só `paranoia_ratio` e o partial calcula o ângulo no SVG
    # (mantém Python livre de geometria).
    try:
        limite_paranoia = float(summary.get("limite_paranoia", 0.15) or 0.15)
    except (TypeError, ValueError):
        limite_paranoia = 0.15

    kpis = _build_kpis(summary)
    patches = _build_patches(patches_raw)
    # Tipos únicos pra dropdown de filtro (ordem estável)
    tipos_seen: list[str] = []
    seen_set: set[str] = set()
    for p in patches:
        t = p["tipo"]
        if t and t not in seen_set:
            seen_set.add(t)
            tipos_seen.append(t)

    # Pre-computa geometria do gauge SVG (semicírculo) para o template não
    # precisar de math.cos/sin. Viewbox 200x120, centro em (100, 100), raio 80.
    # Ângulo θ varia de π (esquerda, ratio=0) a 0 (direita, ratio=1).
    # Em SVG y cresce pra baixo, então y = cy - r*sin(θ).
    needle_angle = math.pi * (1.0 - paranoia_ratio)
    needle_r = 72.0
    cx, cy = 100.0, 100.0
    needle_x = cx + needle_r * math.cos(needle_angle)
    needle_y = cy - needle_r * math.sin(needle_angle)
    # Threshold tick (limite_paranoia) na arcada — converte para fração e ângulo
    limite_frac = max(0.0, min(1.0, limite_paranoia))
    limite_angle = math.pi * (1.0 - limite_frac)
    tick_inner = 70.0
    tick_outer = 86.0
    limite_tick = {
        "x1": cx + tick_inner * math.cos(limite_angle),
        "y1": cy - tick_inner * math.sin(limite_angle),
        "x2": cx + tick_outer * math.cos(limite_angle),
        "y2": cy - tick_outer * math.sin(limite_angle),
    }

    return {
        "skip": False,
        "razao": "",
        "veredito": veredito or "—",
        "veredito_raw": str(summary.get("veredito", "") or ""),
        "veredito_cor": veredito_cor,
        "paranoia_ratio": paranoia_ratio,
        "paranoia_pct": round(paranoia_ratio * 100, 2),
        "paranoia_band": band,
        "paranoia_color": PARANOIA_BAND_COLORS[band],
        # Geometria gauge SVG pre-computada (centro fixo 100,100; viewBox 200x120).
        "gauge": {
            "cx": cx,
            "cy": cy,
            "needle_x": round(needle_x, 2),
            "needle_y": round(needle_y, 2),
            "limite_tick_x1": round(limite_tick["x1"], 2),
            "limite_tick_y1": round(limite_tick["y1"], 2),
            "limite_tick_x2": round(limite_tick["x2"], 2),
            "limite_tick_y2": round(limite_tick["y2"], 2),
        },
        "limite_paranoia": limite_paranoia,
        "kpis": kpis,
        "patches": patches,
        "tipos_disponiveis": tipos_seen,
        "total_patches": len(patches),
    }


def required_assets() -> set[str]:
    """SVG + CSS inline; sem libs externas."""
    return set()
