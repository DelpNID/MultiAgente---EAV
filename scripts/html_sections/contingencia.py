# scripts/html_sections/contingencia.py
"""§6 Contingência — KPI cards + Chart.js waterfall + breakdown table.

Source of truth: `data.contingencia_valor_brl`, `_percentual`, `_breakdown`.

Waterfall design decision (advisor reviewed):
    ProjectData's `contingencia_breakdown` items carry `impacto_pct` (per-flag
    percentage contribution) but **no per-item BRL**. The valor_brl is a
    project-level total that may be 0.0 when PFP (Planilha Financeira do
    Projeto) is still pending — exactly the SAIPEM case. To stay honest to
    the data:

      - The chart plots **impacto_pct** (% units), labelled categories
        from the breakdown, with a final "Total %" bar accumulating the sum.
      - A "pending_pfp" flag fires when valor_brl == 0; the partial shows
        a warning banner above the chart but still renders the chart so the
        analyst sees the relative impact breakdown.

Contrato com o template (partials/contingencia.html.j2):
    - kpis            list[dict] (3)   valor BRL fmt + percentual + count
    - pending_pfp     bool             True when valor_brl is None/0 (banner)
    - chart_data      dict             Chart.js {labels, datasets} (tojson)
    - breakdown_rows  list[dict]       categoria + impacto_pct + descricao
    - metodo          str              data.contingencia_metodo (display)
"""
from __future__ import annotations

from builders._shared import ProjectData, fmt_brl


def _build_chart_data(breakdown: list[dict]) -> dict:
    """Chart.js bar chart over breakdown categorias + accumulated 'Total'."""
    labels: list[str] = []
    values: list[float] = []
    for b in breakdown:
        cat = str(b.get("categoria", "") or "—")
        try:
            pct = float(b.get("impacto_pct", 0) or 0)
        except (TypeError, ValueError):
            pct = 0.0
        labels.append(cat)
        values.append(round(pct, 2))
    # Append total accumulator bar
    if values:
        labels.append("Total")
        values.append(round(sum(values), 2))

    return {
        "labels": labels,
        "datasets": [
            {
                "label": "Impacto (%)",
                "data": values,
                "backgroundColor": [
                    # Categorias em vermelho DELP; total em darker tone
                    *(["#C00000"] * (len(values) - 1)),
                    "#7a0000",
                ] if values else [],
                "borderColor": "#7a0000",
                "borderWidth": 1,
            }
        ],
    }


def _build_breakdown_rows(breakdown: list[dict]) -> list[dict]:
    """Per-flag row for the table below the chart."""
    rows: list[dict] = []
    for b in breakdown:
        try:
            pct = float(b.get("impacto_pct", 0) or 0)
        except (TypeError, ValueError):
            pct = 0.0
        rows.append({
            "flag_id": str(b.get("flag_id", "") or ""),
            "categoria": str(b.get("categoria", "") or "—"),
            "impacto_pct": round(pct, 2),
            "descricao": str(b.get("descricao", "") or ""),
        })
    return rows


def render_context(data: ProjectData) -> dict:
    """Build context for `partials/contingencia.html.j2`. Pure function — no I/O."""
    try:
        valor_brl = float(getattr(data, "contingencia_valor_brl", 0.0) or 0.0)
    except (TypeError, ValueError):
        valor_brl = 0.0
    try:
        percentual = float(getattr(data, "contingencia_percentual", 0.0) or 0.0)
    except (TypeError, ValueError):
        percentual = 0.0
    breakdown = list(getattr(data, "contingencia_breakdown", []) or [])
    metodo = str(getattr(data, "contingencia_metodo", "") or "")

    pending_pfp = valor_brl <= 0.0

    valor_fmt = fmt_brl(valor_brl) if not pending_pfp else "R$ —"

    return {
        "kpis": [
            {"label": "Valor BRL", "value": valor_fmt, "severity": "neutral"},
            {"label": "Percentual", "value": f"{percentual:.1f}%", "severity": "neutral"},
            {"label": "Categorias impactadas", "value": len(breakdown), "severity": "neutral"},
        ],
        "pending_pfp": pending_pfp,
        "chart_data": _build_chart_data(breakdown),
        "breakdown_rows": _build_breakdown_rows(breakdown),
        "metodo": metodo,
        "valor_brl_fmt": valor_fmt,
        "percentual_fmt": f"{percentual:.1f}%",
    }


def required_assets() -> set[str]:
    """Chart.js already inlined via VendorInliner."""
    return set()
