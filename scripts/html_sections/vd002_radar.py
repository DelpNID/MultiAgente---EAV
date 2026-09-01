# scripts/html_sections/vd002_radar.py
"""§5 VD-002 — Radar Chart.js 6 dimensoes + dim averages table + worst categorias.

Source of truth: `data.medias_dim` (dict d1..d6). Modo 3 already averages
over the full 21 categorias even when only a 9-row Modo 2 preview is
available, so we never recompute from `categorias_vd002` (which can be
sparse). The preview badge fires when len(categorias_vd002) < 21.

Inversao D4/D5:
    `medias_dim["d4"]` (risco) e `medias_dim["d5"]` (premissa) sao armazenados
    RAW — quanto menor, melhor (menos risco / menos premissa assumida).
    Para o radar Chart.js, onde "outward = better" e desejavel, plotamos
    `10 - mean` para D4 e D5. Mantemos os valores raw na tabela ao lado
    para que o analista veja o original sem ambiguidade.

Contrato com o template (partials/vd002_radar.html.j2):
    - dim_labels        list[str] (6)    rotulos legiveis "D1 Clareza" etc
    - dim_means         list[float] (6)  raw d1..d6 (para tabela)
    - dim_means_for_radar list[float](6) D4/D5 invertidos, clamp [0,10]
    - dim_rows          list[dict] (6)   per-dim row: id, label, mean, is_inverted
    - radar_data        dict             Chart.js {labels, datasets} (tojson-ready)
    - top_categorias    list[dict]       worst-scoring categorias preview (max 5)
    - is_preview        bool             True se < 21 categorias disponiveis
    - categorias_count  int              len(categorias_vd002)
    - recomendacao      str              passa-through de data.recomendacao_geral
"""
from __future__ import annotations

from builders._shared import ProjectData


# Ordem fixa D1..D6. Labels alinhados com prompts/modo3-vd002-evaluator.md.
# D4/D5 sao invertidos (lower raw = better) — marcamos no `is_inverted` para
# o template renderizar o marker "↓ invertido" ao lado.
DIM_DEFINITIONS: list[tuple[str, str, bool]] = [
    ("d1", "D1 Clareza", False),
    ("d2", "D2 Completude", False),
    ("d3", "D3 Consistência", False),
    ("d4", "D4 Risco", True),
    ("d5", "D5 Premissa", True),
    ("d6", "D6 Impacto", False),
]


def _clamp(value: float, lo: float = 0.0, hi: float = 10.0) -> float:
    """Clamp a float into [lo, hi]. Tambem aterra NaN/Inf em 0.

    Chart.js silently ignora NaN/Inf — pior, `json.dumps` emite o literal
    `NaN` que quebra parsers strict. Aterramos antes de chegar ao tojson.
    """
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    # NaN check (NaN != NaN)
    if v != v:
        return 0.0
    if v == float("inf") or v == float("-inf"):
        return 0.0
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def _build_top_categorias(data: ProjectData, limit: int = 5) -> list[dict]:
    """Lista as worst categorias (menor score_medio primeiro) para a tabela preview.

    Prioriza `data.categorias_atencao_critica` (ja filtrada por load_project:
    top 5 worst se score_medio < 8.5). Se vazia (cenario "tudo saudavel"),
    fallback para ordenacao direta de categorias_vd002.
    """
    atencao = list(getattr(data, "categorias_atencao_critica", []) or [])
    if atencao:
        return atencao[:limit]
    all_cats = list(getattr(data, "categorias_vd002", []) or [])
    if not all_cats:
        return []
    sorted_cats = sorted(all_cats, key=lambda c: c.get("score_medio", 10))
    return sorted_cats[:limit]


def _build_dim_rows(means: dict) -> list[dict]:
    """Per-dimension table rows. Mean = raw (table mostra origem); is_inverted
    sinaliza ao template adicionar legenda "↓ menor = melhor"."""
    rows: list[dict] = []
    for dim_id, label, is_inv in DIM_DEFINITIONS:
        raw = _clamp(means.get(dim_id, 0.0) or 0.0)
        rows.append({
            "id": dim_id,
            "label": label,
            "mean": round(raw, 2),
            "is_inverted": is_inv,
        })
    return rows


def render_context(data: ProjectData) -> dict:
    """Constroi context para `partials/vd002_radar.html.j2`. Funcao pura — sem I/O."""
    means = dict(getattr(data, "medias_dim", {}) or {})
    dim_labels = [label for _, label, _ in DIM_DEFINITIONS]
    dim_means = [_clamp(means.get(dim_id, 0.0) or 0.0) for dim_id, _, _ in DIM_DEFINITIONS]
    # Inverte D4 e D5 ("outward = better" semantics no radar)
    dim_means_for_radar: list[float] = []
    for (dim_id, _, is_inv), raw in zip(DIM_DEFINITIONS, dim_means):
        v = (10.0 - raw) if is_inv else raw
        dim_means_for_radar.append(round(_clamp(v), 2))

    categorias_count = len(list(getattr(data, "categorias_vd002", []) or []))

    # Chart.js radar dataset. Cor DELP red com fill semitransparente.
    radar_data = {
        "labels": dim_labels,
        "datasets": [
            {
                "label": "Média (D4/D5 invertidos)",
                "data": [round(v, 2) for v in dim_means_for_radar],
                "backgroundColor": "rgba(192, 0, 0, 0.20)",
                "borderColor": "#C00000",
                "borderWidth": 2,
                "pointBackgroundColor": "#C00000",
                "pointBorderColor": "#fff",
                "pointHoverBackgroundColor": "#fff",
                "pointHoverBorderColor": "#C00000",
                "pointRadius": 4,
            }
        ],
    }

    return {
        "dim_labels": dim_labels,
        "dim_means": [round(v, 2) for v in dim_means],
        "dim_means_for_radar": [round(v, 2) for v in dim_means_for_radar],
        "dim_rows": _build_dim_rows(means),
        "radar_data": radar_data,
        "top_categorias": _build_top_categorias(data),
        "is_preview": categorias_count < 21,
        "categorias_count": categorias_count,
        "recomendacao": getattr(data, "recomendacao_geral", "") or "",
    }


def required_assets() -> set[str]:
    """Chart.js inlined no <head> via VendorInliner — nao precisamos declarar aqui."""
    return set()
