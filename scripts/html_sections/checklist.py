# scripts/html_sections/checklist.py
"""§3 Checklist documental — KPIs de docs + matriz 3x3 + lacunas criticas.

Componentes:
- 4 KPI cards no topo (total / recebidos / pendentes / ilegiveis)
- Cross-tab 3x3 (status x criticidade) se ha dados; caso contrario flag has_data=False
- Lista de lacunas criticas (cada uma com tipo_documento + proposed_action + criticidade)
"""
from __future__ import annotations

from builders._shared import ProjectData


# Labels para os eixos da matriz 3x3.
# matriz_3x3 eh list[list[int]] com rows=[recebidos, pendentes, ilegiveis] e
# cols=[criticos, importantes, referencia] (ver _shared.load_project).
MATRIZ_ROW_LABELS = ["Recebidos", "Pendentes", "Ilegíveis"]
MATRIZ_COL_LABELS = ["Críticos", "Importantes", "Referência"]


def _build_matriz(matriz_3x3: list) -> dict:
    """Normaliza matriz_3x3 (list[list[int]]) em dict consumivel pelo template.

    Retorna {'has_data': bool, 'col_labels': [...], 'rows': [{status_label, values}...]}.
    has_data eh False quando todos os valores sao 0 (sinaliza ao template para
    omitir a tabela e mostrar apenas as 4 KPI cards)."""
    rows: list[dict] = []
    total_sum = 0
    if isinstance(matriz_3x3, list) and len(matriz_3x3) == 3:
        for idx, row in enumerate(matriz_3x3):
            try:
                values = [int(v or 0) for v in (row or [])][:3]
            except (TypeError, ValueError):
                values = [0, 0, 0]
            # Pad em caso de row mais curta (defensivo)
            while len(values) < 3:
                values.append(0)
            total_sum += sum(values)
            rows.append({
                "status_label": MATRIZ_ROW_LABELS[idx],
                "cells": values,
            })
    else:
        for label in MATRIZ_ROW_LABELS:
            rows.append({"status_label": label, "cells": [0, 0, 0]})

    return {
        "has_data": total_sum > 0,
        "col_labels": MATRIZ_COL_LABELS,
        "rows": rows,
    }


def _build_lacunas(lacunas_criticas: list) -> list[dict]:
    """Normaliza lacunas (dict com tipo_documento/proposed_action/criticidade/status).

    Mantem so chaves seguras para template; trunca proposed_action a 500 chars
    pra evitar layout quebrado em casos pathologicos."""
    normalized: list[dict] = []
    for lac in lacunas_criticas or []:
        if not isinstance(lac, dict):
            continue
        normalized.append({
            "id": str(lac.get("id", "") or ""),
            "tipo_documento": str(lac.get("tipo_documento", "") or ""),
            "criticidade": str(lac.get("criticidade", "") or ""),
            "status": str(lac.get("status", "") or ""),
            "proposed_action": str(lac.get("proposed_action", "") or "")[:500],
            "referencia_kb": str(lac.get("referencia_kb", "") or ""),
        })
    return normalized


def render_context(data: ProjectData) -> dict:
    """Retorna o context dict para `partials/checklist.html.j2`. Funcao pura."""
    total = int(getattr(data, "docs_total", 0) or 0)
    recebidos = int(getattr(data, "docs_recebidos", 0) or 0)
    pendentes = int(getattr(data, "docs_pendentes", 0) or 0)
    ilegiveis = int(getattr(data, "docs_ilegiveis", 0) or 0)

    return {
        "kpis": [
            {"label": "documentos total", "value": total},
            {"label": "recebidos", "value": recebidos},
            {"label": "pendentes", "value": pendentes},
            {"label": "ilegíveis", "value": ilegiveis},
        ],
        "matriz": _build_matriz(getattr(data, "matriz_3x3", []) or []),
        "lacunas": _build_lacunas(getattr(data, "lacunas_criticas", []) or []),
        "flag_lacuna_critica": bool(getattr(data, "flag_lacuna_critica", False)),
    }


def required_assets() -> set[str]:
    """Sem vendor assets para esta secao (HTML/CSS puro)."""
    return set()
