# scripts/html_sections/agents_diagram.py
"""§4.2 Agents diagram — Mermaid flowchart LR + per-agent KPI panel.

Renders the 5-agent Modo 2 pipeline as a left-to-right Mermaid flowchart:

    state.modo1 ┐
                ├─► tech-engineer       ─┐
                ├─► commercial-log      ─┼─► riscos-flagger ─► redteam ─► state.modo2
                └─► <product>-specialist ┘

The 3 specialists run in parallel (per CLAUDE.md §3 "paralelismo do Modo 2");
flagger consolidates; redteam audits adversarially; then state.modo2.json is
emitted.

Data sources (per _shared.load_project):
    - `data.modo2_agents` — only holds the 3 specialists (underscored keys
       like `tech_engineer`, `commercial_log`, `subsea_specialist` /
       `vasos_specialist` / `estruturas_specialist`). KPIs: total,
       confidence_media, red_heuristics_fired (list), bloqueantes.
    - `data.flags_bloqueantes/relevantes/observacoes` — flagger KPIs.
    - `data.modo2_redteam_summary` + `data.redteam_patches` — redteam KPIs.

Key naming: external agent identifiers use hyphens (`tech-engineer`,
`riscos-flagger`) per CLAUDE.md vocabulary; internal data keys use
underscores. We translate at the boundary so the rendered diagram and
buttons display canonical hyphenated keys.

Mermaid 10.9.0 syntax: `flowchart LR` (not legacy `graph LR`). Unicode
labels (Portuguese accents) work out of the box. Node IDs must be
alphanumeric/underscore — never hyphens — so we sanitise here.

The diagram itself is read-only; clicking on the agent badges BELOW the
diagram triggers `window.__eav_show_agent(key)` which paints the
"Detalhes do agente" panel with that agent's KPIs. We skip wiring click
handlers into the SVG itself because Mermaid 10 generates IDs that vary
across renders, and intercepting them reliably across browsers is more
brittle than a dedicated button row.
"""
from __future__ import annotations

from builders._shared import ProjectData


# Display order (left-to-right in the flowchart). The 3 specialists are
# parallel; flagger and redteam are sequential downstream.
PARALLEL_KEYS = ("tech-engineer", "commercial-log")  # plus the product specialist
SEQUENTIAL_KEYS = ("riscos-flagger", "redteam")

# Maps hyphenated public keys -> underscored modo2_agents keys, plus the
# fallback product specialist resolution.
SPECIALIST_KEY_BY_PRODUCT = {
    "subsea": ("subsea-specialist", "subsea_specialist", "Subsea-Specialist"),
    "vasos": ("vasos-specialist", "vasos_specialist", "Vasos-Specialist"),
    "estruturas": ("estruturas-specialist", "estruturas_specialist", "Estruturas-Specialist"),
}


def _node_id(public_key: str) -> str:
    """Sanitises a hyphenated agent key into a Mermaid-safe node id.

    Mermaid 10 allows alphanumerics and underscores in node IDs; hyphens
    confuse the parser when used in edges (`tech-engineer --> x` parses
    `tech` minus `engineer`). We swap `-` → `_` everywhere consistently.
    """
    return public_key.replace("-", "_")


def _resolve_specialist(data: ProjectData) -> tuple[str, str, str]:
    """Returns (public_key, internal_key, default_label) for the product specialist.

    Defaults to subsea when product_type is unknown (matches DELP piloto
    today: ~95% of RFQs are subsea).
    """
    product_type = (getattr(data, "product_type", "subsea") or "subsea").lower()
    return SPECIALIST_KEY_BY_PRODUCT.get(
        product_type, SPECIALIST_KEY_BY_PRODUCT["subsea"]
    )


def _build_specialist_entry(public_key: str, internal_key: str,
                            default_label: str, modo2_agents: dict) -> dict:
    """Builds one of the 3 parallel specialist entries from modo2_agents.

    Falls back to zeros if the agent didn't run (e.g. estimativa mode skips
    a specialist) — keeps the diagram structure stable for analyst review.
    """
    meta = modo2_agents.get(internal_key, {}) or {}
    return {
        "key": public_key,
        "label": str(meta.get("label", default_label) or default_label),
        "total": int(meta.get("total", 0) or 0),
        "confidence_media": float(meta.get("confidence_media", 0.0) or 0.0),
        "red_heuristics_fired": list(meta.get("red_heuristics_fired", []) or []),
        "bloqueantes": int(meta.get("bloqueantes", 0) or 0),
    }


def _build_flagger_entry(data: ProjectData) -> dict:
    """Synthesises riscos-flagger KPIs from data.flags_* counters.

    Flagger doesn't produce items — it produces flags across 3 severity
    bands. We surface the total flag count as `total` and flags_bloqueantes
    as `bloqueantes` (the latter is what the analyst escalates first).
    confidence_media has no analogue at the flagger stage, so it's 0.0 +
    we surface red_heuristics_fired as empty (flagger consumes them from
    upstream agents, doesn't fire its own).
    """
    bloq = int(getattr(data, "flags_bloqueantes", 0) or 0)
    rel = int(getattr(data, "flags_relevantes", 0) or 0)
    obs = int(getattr(data, "flags_observacoes", 0) or 0)
    return {
        "key": "riscos-flagger",
        "label": "Riscos-Flagger",
        "total": bloq + rel + obs,
        "confidence_media": 0.0,
        "red_heuristics_fired": [],
        "bloqueantes": bloq,
    }


def _build_redteam_entry(data: ProjectData) -> dict:
    """Synthesises redteam KPIs from modo2_redteam_summary + redteam_patches.

    Redteam audits items adversarially:
        - `items_auditados` is its "total" (everything it reviewed)
        - `alucinacoes` + `contradicoes` map to "bloqueantes" (hard problems
          it flagged that demand patching)
        - `paranoia_ratio` is included separately on the panel (not in the 4
          core KPIs, but rendered in the "Detalhes" section via the source
          dict — the template can decide whether to surface it).
    """
    summary = dict(getattr(data, "modo2_redteam_summary", {}) or {})
    auditados = int(summary.get("items_auditados", 0) or 0)
    aluc = int(summary.get("alucinacoes", 0) or 0)
    contrad = int(summary.get("contradicoes", 0) or 0)
    return {
        "key": "redteam",
        "label": "Red-Team",
        "total": auditados,
        "confidence_media": 0.0,
        "red_heuristics_fired": [],
        "bloqueantes": aluc + contrad,
    }


def _build_mermaid(agents: list[dict]) -> str:
    """Generates the Mermaid flowchart LR source from the 5-agent list.

    Layout:
        M1[state.modo1.json]
        M1 --> <each specialist>
        <each specialist> --> riscos_flagger
        riscos_flagger --> redteam
        redteam --> M2[state.modo2.json]

    Each specialist node label embeds the item count: `tech-engineer<br/>(21 items)`.
    """
    by_key = {a["key"]: a for a in agents}

    # The 3 parallel specialists (in display order). The product specialist
    # was added last in build order, but conceptually it sits beside the
    # other two — we keep them all in the first stage.
    parallel = [a for a in agents if a["key"] not in SEQUENTIAL_KEYS]
    flagger = by_key.get("riscos-flagger")
    redteam = by_key.get("redteam")

    lines: list[str] = ["flowchart LR"]
    lines.append("    M1[state.modo1.json]")
    for a in parallel:
        nid = _node_id(a["key"])
        lines.append(f"    {nid}[{a['label']}<br/>({a['total']} items)]")
    if flagger:
        nid = _node_id(flagger["key"])
        lines.append(f"    {nid}[{flagger['label']}<br/>({flagger['total']} flags)]")
    if redteam:
        nid = _node_id(redteam["key"])
        lines.append(f"    {nid}[{redteam['label']}<br/>({redteam['total']} auditados)]")
    lines.append("    M2[state.modo2.json]")

    # Edges: M1 -> each specialist
    for a in parallel:
        lines.append(f"    M1 --> {_node_id(a['key'])}")
    # Each specialist -> flagger
    if flagger:
        flagger_id = _node_id(flagger["key"])
        for a in parallel:
            lines.append(f"    {_node_id(a['key'])} --> {flagger_id}")
    # Flagger -> redteam -> M2
    if flagger and redteam:
        lines.append(f"    {_node_id(flagger['key'])} --> {_node_id(redteam['key'])}")
    if redteam:
        lines.append(f"    {_node_id(redteam['key'])} --> M2")

    return "\n".join(lines)


def render_context(data: ProjectData) -> dict:
    """Builds the context for `partials/agents_diagram.html.j2`. Pure — no I/O."""
    modo2_agents = dict(getattr(data, "modo2_agents", {}) or {})

    # 3 parallel specialists: tech-engineer + commercial-log + <product>-specialist.
    tech = _build_specialist_entry(
        "tech-engineer", "tech_engineer", "Tech-Engineer", modo2_agents
    )
    commercial = _build_specialist_entry(
        "commercial-log", "commercial_log", "Commercial-Log", modo2_agents
    )
    spec_public, spec_internal, spec_label = _resolve_specialist(data)
    specialist = _build_specialist_entry(
        spec_public, spec_internal, spec_label, modo2_agents
    )

    flagger = _build_flagger_entry(data)
    redteam = _build_redteam_entry(data)

    agents_list = [tech, commercial, specialist, flagger, redteam]
    mermaid_src = _build_mermaid(agents_list)

    return {
        "agents": agents_list,
        "mermaid_src": mermaid_src,
    }


def required_assets() -> set[str]:
    """Mermaid vendor is already inlined globally via VendorInliner."""
    return {"mermaid.min.js"}
