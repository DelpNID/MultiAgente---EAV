# scripts/html_sections/masterplan_overview.py
"""§4 MASTERPLAN overview — KPIs + agents analysis table + heatmap 11x4.

Componentes do contexto retornado:
- `kpis` (6): items_total + 3 estados (confirmados/premissas/nao_identificados) +
              2 flags (bloqueantes/relevantes).
- `agents_table` (até 5 linhas): cada agente Modo 2 (tech/commercial/subsea/...)
              com items, confidence_media, count de red_heuristics_fired.
- `heatmap`: grid fixo de 11 seções × 4 estados.
    * Estados rastreados: CONFIRMADO, PREMISSA, NAO_IDENTIFICADO, BLOQUEANTE.
      Os 3 primeiros são `state`; BLOQUEANTE é `flag=bloqueante` (eixo paralelo).
    * Single-source-of-truth: itera `masterplan_items` (vs. `masterplan_secoes`
      que usa divisão inteira e pode subnotar). Garantia: a soma da coluna
      CONFIRMADO == masterplan_confirmados (módulo itens sem section_id).
    * `max_count >= 1` sempre, para evitar div-by-zero no Jinja ao calcular
      opacidade das cells.

Cada cell da heatmap deve receber `onclick="window.__eav_filter.set(...)"` no
template — o template é quem renderiza o `<rect>` SVG. Aqui só preparamos os
dados.
"""
from __future__ import annotations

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
    "redteam": "Red-Team",
}

# Ordem fixa dos estados no eixo X da heatmap (esquerda → direita)
HEATMAP_STATES = ("CONFIRMADO", "PREMISSA", "NAO_IDENTIFICADO", "BLOQUEANTE")


def _build_heatmap(items: list) -> dict:
    """Agrega itens em grid 11 secoes × 4 estados.

    Cada item é contado em UMA coluna de estado (CONFIRMADO/PREMISSA/NAO_IDENT)
    e, ADICIONALMENTE, contado em BLOQUEANTE se `flag=='bloqueante'` (eixo
    paralelo — bloqueio é ortogonal ao estado).
    """
    grid: dict[int, dict[str, int]] = {
        s: {st: 0 for st in HEATMAP_STATES} for s in range(1, 12)
    }
    max_count = 0
    for item in items or []:
        if not isinstance(item, dict):
            continue
        try:
            sid = int(item.get("section_id", 0) or 0)
        except (TypeError, ValueError):
            sid = 0
        if not (1 <= sid <= 11):
            continue
        state = str(item.get("state", "") or "").upper().strip()
        if state in ("CONFIRMADO", "PREMISSA", "NAO_IDENTIFICADO"):
            grid[sid][state] += 1
            if grid[sid][state] > max_count:
                max_count = grid[sid][state]
        flag = str(item.get("flag", "") or "").lower().strip()
        if flag == "bloqueante":
            grid[sid]["BLOQUEANTE"] += 1
            if grid[sid]["BLOQUEANTE"] > max_count:
                max_count = grid[sid]["BLOQUEANTE"]

    sections = []
    for s in range(1, 12):
        sections.append({
            "section_id": s,
            "label": SECTION_LABELS.get(s, f"§{s}"),
            "counts": dict(grid[s]),
        })
    return {
        "sections": sections,
        "states": list(HEATMAP_STATES),
        # Always >= 1 to prevent div-by-zero in opacity calc no template
        "max_count": max(1, max_count),
    }


def _build_agents_table(modo2_agents: dict) -> list[dict]:
    """Converte dict {agent_key: {...}} em lista ordenada com a forma que o template consome.

    `red_heuristics_fired` no ProjectData é uma LISTA — o template precisa do
    count (int), então fazemos a redução aqui.
    """
    order = ["tech_engineer", "commercial_log", "subsea_specialist",
             "vasos_specialist", "estruturas_specialist", "riscos_flagger"]
    rows: list[dict] = []
    seen = set()

    def _emit(agent_key: str, agent_data: dict):
        rh = agent_data.get("red_heuristics_fired", []) or []
        rh_count = len(rh) if isinstance(rh, (list, tuple)) else (int(rh) if isinstance(rh, (int, float)) else 0)
        conf = agent_data.get("confidence_media", 0.0) or 0.0
        try:
            conf = float(conf)
        except (TypeError, ValueError):
            conf = 0.0
        rows.append({
            "agent_key": agent_key,
            "label": agent_data.get("label", AGENT_LABELS.get(agent_key, agent_key)),
            "items": int(agent_data.get("total", 0) or 0),
            "confidence_media": conf,
            "red_heuristics_fired": rh_count,
            "bloqueantes": int(agent_data.get("bloqueantes", 0) or 0),
        })

    for k in order:
        if k in (modo2_agents or {}):
            _emit(k, modo2_agents[k] or {})
            seen.add(k)
    # Agentes não listados na ordem canônica (defensivo)
    for k, v in (modo2_agents or {}).items():
        if k not in seen:
            _emit(k, v or {})
    return rows


def render_context(data: ProjectData) -> dict:
    """Retorna o context dict para `partials/masterplan_overview.html.j2`. Pura."""
    items = list(getattr(data, "masterplan_items", []) or [])
    # Usa len(items) — single-source-of-truth com a heatmap (que itera items).
    # state.json items_total pode divergir (ex: SAIPEM tem items_total=70 mas
    # masterplan_items=76 porque o parser inclui os 6 itens §11 do flagger).
    total = len(items) if items else int(getattr(data, "masterplan_items_total", 0) or 0)
    confirmados = int(getattr(data, "masterplan_confirmados", 0) or 0)
    premissas = int(getattr(data, "masterplan_premissas", 0) or 0)
    nao_id = int(getattr(data, "masterplan_nao_identificados", 0) or 0)
    bloq = int(getattr(data, "flags_bloqueantes", 0) or 0)
    relev = int(getattr(data, "flags_relevantes", 0) or 0)

    return {
        "kpis": [
            {"label": "items total", "value": total, "of": None},
            {"label": "confirmados", "value": confirmados, "of": total, "cor": "#2d6a4f"},
            {"label": "premissas", "value": premissas, "of": total, "cor": "#d97706"},
            {"label": "não identificados", "value": nao_id, "of": total, "cor": "#dc2626"},
            {"label": "flags BLOQUEANTES", "value": bloq, "of": None, "cor": "#C00000"},
            {"label": "flags RELEVANTES", "value": relev, "of": None, "cor": "#d97706"},
        ],
        "agents_table": _build_agents_table(getattr(data, "modo2_agents", {}) or {}),
        "heatmap": _build_heatmap(items),
    }


def required_assets() -> set[str]:
    return set()
