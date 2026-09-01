# scripts/html_sections/items_explorer.py
"""§4.1 Items explorer — tabela de 70+ items + filtros + cross-filter bus.

Contrato com o template:
- `items`: lista de dicts achatados (uma `<tr>` por item; detalhes em `<tr class='detail' hidden>`).
- `filter_options`: opções canônicas para os controles do sidebar
  (sections/agents/states/flags). Os values são canonical-form (matches data-attrs).
- `total_items`: `len(items)` — NÃO usar `masterplan_items_total`
  (podem divergir se o parser pega itens §11 do flagger).

Normalização canônica (alinha com cross-filter event bus):
- state: CONFIRMADO | PREMISSA | NAO_IDENTIFICADO (uppercase, full names)
- flag:  bloqueante | relevante | observacao | nenhuma (lowercase, full names)
- agent_key: snake_case (tech_engineer, commercial_log, ...)

Os data-attrs renderizados no template usam EXATAMENTE estes valores. A bus
JS (`window.__eav_filter.set({states: ['NAO_IDENTIFICADO']})`) emite os
mesmos valores, garantindo match estrito em `applyFilters()`.

Sobre `data_text`:
A coluna de busca textual ("search input filters by ID or label substring")
precisa de uma forma lowercase, sem aspas duplas, com whitespace colapsado —
em `data-text` no `<tr>`. Construímos aqui em Python (vs JS) para evitar
custo de runtime e permitir testes unitários.
"""
from __future__ import annotations

import re

from builders._shared import ProjectData


SECTION_LABELS = {
    1: "§1 Identificação",
    2: "§2 Escopo",
    3: "§3 Normas",
    4: "§4 Materiais",
    5: "§5 Soldagem",
    6: "§6 END",
    7: "§7 Pintura",
    8: "§8 Documentação",
    9: "§9 Logística",
    10: "§10 Comercial",
    11: "§11 Riscos e Premissas",
}

AGENT_LABELS = {
    "tech_engineer": "Tech-Engineer",
    "commercial_log": "Commercial-Log",
    "subsea_specialist": "Subsea-Specialist",
    "vasos_specialist": "Vasos-Specialist",
    "estruturas_specialist": "Estruturas-Specialist",
    "riscos_flagger": "Riscos-Flagger",
}

# Canonical enums (alinha com o cross-filter event bus)
CANONICAL_STATES = ("CONFIRMADO", "PREMISSA", "NAO_IDENTIFICADO")
CANONICAL_FLAGS = ("bloqueante", "relevante", "observacao", "nenhuma")

MAX_VALUE_SHORT = 180

_WHITESPACE_RE = re.compile(r"\s+")


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def _normalize_state(value) -> str:
    """state canonical: full uppercase. Defensive normalization to handle abbreviated input."""
    s = str(value or "").upper().strip()
    if s.startswith("NAO_IDENT") or s.startswith("NAO IDENT"):
        return "NAO_IDENTIFICADO"
    if s in CANONICAL_STATES:
        return s
    # Default for unknown / empty
    return s if s else ""


def _normalize_flag(value) -> str:
    """flag canonical: lowercase. None/empty -> 'nenhuma' (matches a filter option)."""
    if value is None:
        return "nenhuma"
    f = str(value).lower().strip()
    if not f or f == "none":
        return "nenhuma"
    return f


def _normalize_source(source) -> str:
    """Aplaina source (dict {doc,section,excerpt} ou string) em uma linha humana."""
    if not source:
        return ""
    if isinstance(source, str):
        return source[:280]
    if isinstance(source, dict):
        parts = []
        doc = str(source.get("doc", "") or "")
        sec = str(source.get("section", "") or "")
        if doc:
            # encurta paths longos para o trailing basename
            doc_short = doc.rsplit("/", 1)[-1] if "/" in doc else doc
            parts.append(doc_short)
        if sec:
            parts.append(sec)
        return " — ".join(parts)[:280]
    return str(source)[:280]


def _build_data_text(item: dict) -> str:
    """Forma normalizada para busca textual: lowercase, whitespace colapsado, sem aspas duplas.

    Combina id + label + value (snippet) para fazer match com o search input.
    """
    pieces = [
        str(item.get("id", "") or ""),
        str(item.get("label", "") or ""),
        str(item.get("value", "") or "")[:300],
    ]
    raw = " ".join(p for p in pieces if p).lower()
    # Remove caracteres que quebrariam atributos / hashing
    raw = raw.replace('"', "").replace("\n", " ").replace("\r", " ")
    raw = _WHITESPACE_RE.sub(" ", raw).strip()
    return raw


def _build_item(item: dict) -> dict:
    """Normaliza um item do ProjectData.masterplan_items para o template."""
    try:
        sid = int(item.get("section_id", 0) or 0)
    except (TypeError, ValueError):
        sid = 0
    item_id = str(item.get("id", "") or "")
    label = str(item.get("label", "") or "")
    value_full = str(item.get("value", "") or "")
    state = _normalize_state(item.get("state"))
    flag = _normalize_flag(item.get("flag"))
    agent_key = str(item.get("agent_key", "") or "")
    try:
        conf = float(item.get("confidence", 0.0) or 0.0)
    except (TypeError, ValueError):
        conf = 0.0

    return {
        "id": item_id,
        "section_id": sid,
        "section_label": SECTION_LABELS.get(sid, f"§{sid}" if sid else "—"),
        "agent": agent_key,
        "agent_label": AGENT_LABELS.get(agent_key, agent_key),
        "state": state,
        "flag": flag,
        "confidence": round(conf, 3),
        "confidence_pct": int(round(conf * 100)),
        "label": label,
        "value_short": _truncate(value_full.replace("\n", " "), MAX_VALUE_SHORT),
        "value_full": value_full,
        "source": _normalize_source(item.get("source")),
        "flag_reason": str(item.get("flag_reason", "") or "")[:600],
        "proposed_action": str(item.get("proposed_action", "") or "")[:600],
        "red_heuristic": str(item.get("red_heuristic_triggered", "") or ""),
        "data_text": _build_data_text(item),
    }


def _build_filter_options(items: list[dict]) -> dict:
    """Filtros do sidebar. Sections + agents derivados dos items presentes;
    states/flags são enums canônicos fixos.
    """
    section_ids_present = sorted({i["section_id"] for i in items if i["section_id"]})
    # Sections sempre 11 (mesmo se algumas vazias — usuário pode querer filtrar pra "ver nada")
    sections = [(s, SECTION_LABELS.get(s, f"§{s}")) for s in range(1, 12)]

    agent_keys_present = sorted({i["agent"] for i in items if i["agent"]})
    agents = [(k, AGENT_LABELS.get(k, k)) for k in agent_keys_present]

    return {
        "sections": sections,
        "sections_present": section_ids_present,
        "agents": agents,
        "states": list(CANONICAL_STATES),
        "flags": list(CANONICAL_FLAGS),
    }


def render_context(data: ProjectData) -> dict:
    raw_items = list(getattr(data, "masterplan_items", []) or [])
    items = [_build_item(it) for it in raw_items if isinstance(it, dict)]
    # Sort estável: §, item_num, id
    items.sort(key=lambda i: (i["section_id"] or 99, i["id"]))
    return {
        "items": items,
        "filter_options": _build_filter_options(items),
        "total_items": len(items),
    }


def required_assets() -> set[str]:
    """Inline JS bus is hand-rolled; no external deps."""
    return set()
