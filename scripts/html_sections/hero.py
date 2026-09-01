# scripts/html_sections/hero.py
"""§1 Hero — recomendação destacada + 6 KPIs principais + timeline 4 modos."""
from __future__ import annotations

from builders._shared import ProjectData

# Mapeia o `recomendacao_geral` (state.modo3.json) para (label visivel, cor hex)
# Valores canonicos vindos do pipeline: "atencao", "atencao_alta", "saudavel",
# "critico". Default conservador: ATENÇÃO em vermelho DELP.
RECOMENDACAO_MAP: dict[str, tuple[str, str]] = {
    "atencao":      ("ATENÇÃO",       "#C00000"),
    "atencao_alta": ("ATENÇÃO ALTA",  "#7a0000"),
    "saudavel":     ("SAUDÁVEL",      "#2d6a4f"),
    "critico":      ("CRÍTICO",       "#7a0000"),
}


def _timeline_4_modos(data: ProjectData) -> list[dict]:
    """Agrega stats por Modo (1..4) se disponiveis em ProjectData; fallback zeros.

    v0.6.0 nao tem ainda campos modo<N>_stats no dataclass (Group 13 vai trazer
    cost/wall-clock detalhados de cada modo). Por enquanto preenche o esqueleto
    e mostra "—" no partial quando wall_clock_s == 0.
    """
    timeline = []
    for modo_n in (1, 2, 3, 4):
        stats = (
            getattr(data, f"modo{modo_n}_stats", None)
            or getattr(data, f"modo{modo_n}_cost", None)
            or {}
        )
        if not isinstance(stats, dict):
            stats = {}
        timeline.append({
            "modo": modo_n,
            "label": f"Modo {modo_n}",
            "wall_clock_s": stats.get("wall_clock_seconds", 0),
            "input_tokens": stats.get("input_tokens", 0),
            "output_tokens": stats.get("output_tokens", 0),
            "agents_count": stats.get("agents_count", 0),
        })
    return timeline


def render_context(data: ProjectData) -> dict:
    """Retorna o context dict para `partials/hero.html.j2`. Funcao pura — sem I/O.

    Mapeamento de campos `ProjectData` -> shape do hero:
      - data.recomendacao_geral -> recomendacao + recomendacao_label/_cor (via RECOMENDACAO_MAP)
      - data.masterplan_confirmados / _premissas / _nao_identificados / _items_total -> KPIs items
      - data.flags_bloqueantes / _relevantes -> KPIs flags
      - data.contingencia_percentual -> KPI contingencia (formatada como "{n:.1f}%")
    """
    key = (data.recomendacao_geral or "atencao").lower()
    label, color = RECOMENDACAO_MAP.get(key, ("ATENÇÃO", "#C00000"))
    contingencia_pct = float(getattr(data, "contingencia_percentual", 0.0) or 0.0)
    items_total = int(getattr(data, "masterplan_items_total", 0) or 0)

    return {
        "recomendacao": data.recomendacao_geral,
        "recomendacao_label": label,
        "recomendacao_cor": color,
        "recomendacao_justificativa": getattr(data, "recomendacao_justificativa", "") or "",
        "kpis": [
            {"label": "items confirmados", "value": data.masterplan_confirmados, "of": items_total},
            {"label": "items premissa", "value": data.masterplan_premissas, "of": items_total},
            {"label": "não identificados", "value": data.masterplan_nao_identificados, "of": items_total},
            {"label": "flags BLOQUEANTES", "value": data.flags_bloqueantes, "of": None},
            {"label": "flags RELEVANTES", "value": data.flags_relevantes, "of": None},
            {"label": "contingência %", "value": f"{contingencia_pct:.1f}%", "of": None},
        ],
        "timeline": _timeline_4_modos(data),
    }


def required_assets() -> set[str]:
    """Declara dependencias de vendor assets (vazio aqui; futuro v0.7 fara
    selective inlining baseado nessa declaracao por secao)."""
    return set()
