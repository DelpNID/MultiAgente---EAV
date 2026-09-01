# scripts/html_sections/alertas.py
"""§7 Alertas P1/P2/P3 — 3-column layout (vermelho/laranja/azul).

Source of truth: `data.alertas_p1`, `alertas_p2`, `alertas_p3`. Each list
contains pre-formatted strings produced by Modo 3 (e.g.
"P1-001 — FLAG-B-001 cliente final ambíguo"). We don't re-parse — just
pass strings through to the template.

Cores por prioridade:
    - P1 vermelho DELP (#C00000): bloqueante / pre-fechamento gate
    - P2 âmbar (#d97706): relevante / preparar mitigação
    - P3 azul info (#1d4ed8): observação / registrar no RTC

Contrato com o template (partials/alertas.html.j2):
    - p1, p2, p3      dict   each: {items, count, cor, label, descricao}
    - empty_state     bool   True iff all 3 lists empty
    - total           int    sum of all 3 counts
"""
from __future__ import annotations

from builders._shared import ProjectData


PRIORIDADE_META = {
    "p1": {
        "label": "P1 — Bloqueante",
        "cor": "#C00000",
        "descricao": "Pré-fechamento gate. Resolver antes da Reunião de Fechamento.",
    },
    "p2": {
        "label": "P2 — Relevante",
        "cor": "#d97706",
        "descricao": "Preparar mitigação. Comunicar à Diretoria se aplicável.",
    },
    "p3": {
        "label": "P3 — Observação",
        "cor": "#1d4ed8",
        "descricao": "Registrar no RTC. Sem urgência operacional.",
    },
}


def _normalize_items(raw_items) -> list[str]:
    """Coerces each alert into a string. Items already come formatted."""
    if not raw_items:
        return []
    out: list[str] = []
    for it in raw_items:
        if isinstance(it, str):
            out.append(it.strip())
        elif isinstance(it, dict):
            # Defensive: legacy dict shape {tipo,label,ref,acao}
            parts = [
                str(it.get("ref", "") or ""),
                str(it.get("label", "") or ""),
                str(it.get("acao", "") or ""),
            ]
            out.append(" · ".join(p for p in parts if p))
        else:
            out.append(str(it))
    return out


def render_context(data: ProjectData) -> dict:
    """Build context for `partials/alertas.html.j2`. Pure function — no I/O."""
    p1_items = _normalize_items(getattr(data, "alertas_p1", []) or [])
    p2_items = _normalize_items(getattr(data, "alertas_p2", []) or [])
    p3_items = _normalize_items(getattr(data, "alertas_p3", []) or [])

    cols = {
        "p1": {**PRIORIDADE_META["p1"], "items": p1_items, "count": len(p1_items)},
        "p2": {**PRIORIDADE_META["p2"], "items": p2_items, "count": len(p2_items)},
        "p3": {**PRIORIDADE_META["p3"], "items": p3_items, "count": len(p3_items)},
    }
    total = len(p1_items) + len(p2_items) + len(p3_items)

    return {
        "p1": cols["p1"],
        "p2": cols["p2"],
        "p3": cols["p3"],
        "empty_state": total == 0,
        "total": total,
    }


def required_assets() -> set[str]:
    """No vendor JS — pure HTML/CSS."""
    return set()
