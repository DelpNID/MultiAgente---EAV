# tests/test_html_sections.py
"""Unit tests for html_sections/*.py render_context() functions.

These are pure functions: data -> dict, no I/O. Fast tests that lock the
output shape used by Jinja templates.

Note on field names: the spec plan used names like `project_slug`,
`items_total`, `items_confirmados`. The real ProjectData dataclass uses
`slug`, `masterplan_items_total`, `masterplan_confirmados`, etc. The
test assertions on the dict output (counts, labels, colors) are
independent of the input field names, so they stay verbatim.
"""
from __future__ import annotations

from builders._shared import ProjectData
from html_sections import (
    hero, tipo, checklist, masterplan_overview, items_explorer, vd002_radar,
    agents_diagram, lacunas_m1_m2, riscos_secao11, redteam_panel,
    contingencia, alertas, recomendacao, audit_trail,
    resumo_executivo,  # NOVO v0.7.0
    ficha_tecnica,     # NOVO v0.7.0
)


def _data_with(**overrides) -> ProjectData:
    """Build a minimal ProjectData for unit tests.

    All ProjectData fields have defaults, so the bare constructor never
    raises. We override only the handful of fields the hero cares about.
    """
    defaults = dict(
        slug="P-test",
        recomendacao_geral="atencao",
        recomendacao_justificativa="Justificativa de teste",
        masterplan_items_total=76,
        masterplan_confirmados=57,
        masterplan_premissas=14,
        masterplan_nao_identificados=5,
        flags_bloqueantes=4,
        flags_relevantes=13,
        contingencia_valor_brl=1_200_000.0,
        contingencia_percentual=15.0,
    )
    defaults.update(overrides)
    return ProjectData(**defaults)


def test_hero_atencao_paints_red():
    ctx = hero.render_context(_data_with(recomendacao_geral="atencao"))
    assert ctx["recomendacao"] == "atencao"
    assert ctx["recomendacao_cor"].lower() == "#c00000"
    assert "ATENÇ" in ctx["recomendacao_label"].upper()


def test_hero_saudavel_paints_green():
    ctx = hero.render_context(_data_with(recomendacao_geral="saudavel"))
    cor = ctx["recomendacao_cor"].lower()
    assert cor.startswith("#") and cor != "#c00000"
    assert "SAUD" in ctx["recomendacao_label"].upper()


def test_hero_has_6_kpis():
    ctx = hero.render_context(_data_with())
    assert len(ctx["kpis"]) == 6
    confirmados_kpi = next((k for k in ctx["kpis"] if "confirmad" in k["label"].lower()), None)
    assert confirmados_kpi is not None
    assert confirmados_kpi["value"] == 57
    assert confirmados_kpi["of"] == 76


def test_hero_kpi_contingencia_percentage_formatted():
    ctx = hero.render_context(_data_with(contingencia_percentual=15.0))
    kpi_pct = next((k for k in ctx["kpis"] if "conting" in k["label"].lower()), None)
    assert kpi_pct is not None
    # Could be "15.0%" or "15%"; just assert "%" present
    assert "%" in str(kpi_pct["value"])


def test_hero_timeline_has_4_modos():
    ctx = hero.render_context(_data_with())
    assert "timeline" in ctx
    assert len(ctx["timeline"]) == 4
    assert [t["modo"] for t in ctx["timeline"]] == [1, 2, 3, 4]


# =========================================================================
# §2 — Tipo de proposta (proposal_type + product_type)
# =========================================================================

def test_tipo_basic_shape():
    ctx = tipo.render_context(_data_with(
        proposal_type="compra",
        proposal_type_confidence=0.85,
        product_type="subsea",
        product_type_confidence=0.89,
    ))
    # Two cards: proposta + produto
    assert "proposta" in ctx
    assert "produto" in ctx
    assert ctx["proposta"]["tipo"] == "compra"
    assert ctx["produto"]["tipo"] == "subsea"


def test_tipo_confidence_formatted_as_percent():
    ctx = tipo.render_context(_data_with(
        proposal_type="compra",
        proposal_type_confidence=0.85,
        product_type="subsea",
        product_type_confidence=0.89,
    ))
    # Confidence stored as 0-1 float -> rendered as "85%" or "85.0%"
    assert "%" in str(ctx["proposta"]["confidence"])
    assert "85" in str(ctx["proposta"]["confidence"])
    assert "%" in str(ctx["produto"]["confidence"])
    assert "89" in str(ctx["produto"]["confidence"])


def test_tipo_signals_truncated_and_human_readable():
    # 10 signals (SAIPEM has ~11) — should be truncated to <= 5
    many_signals = [
        {"signal": f"sinal numero {i}", "peso": 0.1, "source": {"doc": "x.pdf", "page": 1}}
        for i in range(10)
    ]
    ctx = tipo.render_context(_data_with(
        proposal_type="compra",
        proposal_type_confidence=0.85,
        proposal_type_signals=many_signals,
        product_type="subsea",
        product_type_confidence=0.89,
        product_type_signals=many_signals,
    ))
    assert len(ctx["proposta"]["sinais"]) <= 5
    assert len(ctx["produto"]["sinais"]) <= 5
    # Signals must be strings (already formatted via format_signal_line)
    assert all(isinstance(s, str) for s in ctx["proposta"]["sinais"])
    assert "sinal numero" in ctx["proposta"]["sinais"][0]


def test_tipo_accepts_legacy_string_signals():
    # Tolerate legacy schema where signals are plain strings
    ctx = tipo.render_context(_data_with(
        proposal_type="compra",
        proposal_type_confidence=0.85,
        proposal_type_signals=["sinal legado um", "sinal legado dois"],
        product_type="subsea",
        product_type_confidence=0.89,
        product_type_signals=[],
    ))
    assert ctx["proposta"]["sinais"] == ["sinal legado um", "sinal legado dois"]
    assert ctx["produto"]["sinais"] == []


# =========================================================================
# §3 — Checklist documental (docs + matriz 3x3 + lacunas críticas)
# =========================================================================

def test_checklist_kpis_basic():
    ctx = checklist.render_context(_data_with(
        docs_total=93,
        docs_recebidos=83,
        docs_pendentes=2,
        docs_ilegiveis=8,
    ))
    # 4 KPI cards: total, recebidos, pendentes, ilegiveis
    assert len(ctx["kpis"]) == 4
    labels = {k["label"].lower() for k in ctx["kpis"]}
    assert any("total" in l for l in labels)
    assert any("receb" in l for l in labels)
    assert any("pend" in l for l in labels)
    assert any("ileg" in l for l in labels)
    # Values
    by_label = {k["label"].lower(): k["value"] for k in ctx["kpis"]}
    total_key = next(l for l in by_label if "total" in l)
    assert by_label[total_key] == 93


def test_checklist_matriz_3x3_present():
    ctx = checklist.render_context(_data_with(
        docs_total=93,
        docs_recebidos=83,
        docs_pendentes=2,
        docs_ilegiveis=8,
        matriz_3x3=[[60, 15, 8], [2, 0, 0], [5, 2, 1]],
    ))
    assert "matriz" in ctx
    # Matriz with headers + 3 rows of data
    assert ctx["matriz"]["has_data"] is True
    assert len(ctx["matriz"]["rows"]) == 3
    # First row corresponds to recebidos: [criticos, importantes, referencia]
    assert ctx["matriz"]["rows"][0]["status_label"].lower().startswith("receb")
    assert ctx["matriz"]["rows"][0]["cells"] == [60, 15, 8]


def test_checklist_matriz_all_zero_marks_no_data():
    ctx = checklist.render_context(_data_with(
        docs_total=0,
        docs_recebidos=0,
        docs_pendentes=0,
        docs_ilegiveis=0,
        matriz_3x3=[[0, 0, 0], [0, 0, 0], [0, 0, 0]],
    ))
    # All zeros -> has_data False (UI shows the 4 KPI cards alone)
    assert ctx["matriz"]["has_data"] is False


def test_checklist_lacunas_list():
    lacunas = [
        {"id": "lacuna-1", "tipo_documento": "Datasheet X65 PSL", "criticidade": "critico",
         "proposed_action": "Solicitar via Clarification Matrix", "status": "pendente"},
        {"id": "lacuna-2", "tipo_documento": "AVL Petrobras", "criticidade": "critico",
         "proposed_action": "Solicitar AVL", "status": "pendente"},
    ]
    ctx = checklist.render_context(_data_with(
        docs_total=93,
        docs_recebidos=83,
        docs_pendentes=2,
        docs_ilegiveis=8,
        lacunas_criticas=lacunas,
    ))
    assert len(ctx["lacunas"]) == 2
    assert ctx["lacunas"][0]["tipo_documento"] == "Datasheet X65 PSL"
    assert "Solicitar" in ctx["lacunas"][0]["proposed_action"]


# =========================================================================
# §4 — MASTERPLAN overview (KPIs + agents table + heatmap 11x4)
# =========================================================================

def _items_fixture() -> list[dict]:
    """Pequena lista de items realista pra testar agregação.

    Mistura sections 1, 4, 9 + estados + flags. Verifica que o render_context
    agrupa corretamente por (section_id, state) na heatmap.
    """
    return [
        # §1 — 2 CONFIRMADO + 1 PREMISSA + 1 NAO_IDENT, 1 BLOQ
        {"id": "m2.tech.1.1", "section_id": 1, "agent_key": "tech_engineer",
         "state": "CONFIRMADO", "confidence": 0.95, "flag": "bloqueante",
         "label": "Cliente final", "value": "TotalEnergies", "source": {"doc": "x", "section": "§2.1"},
         "flag_reason": "ambíguo", "proposed_action": "Clarification"},
        {"id": "m2.tech.1.2", "section_id": 1, "agent_key": "tech_engineer",
         "state": "CONFIRMADO", "confidence": 0.92, "flag": None,
         "label": "EPC", "value": "Saipem+Aker"},
        {"id": "m2.tech.1.3", "section_id": 1, "agent_key": "tech_engineer",
         "state": "PREMISSA", "confidence": 0.7, "flag": "relevante",
         "label": "Fase", "value": "FEED"},
        {"id": "m2.tech.1.4", "section_id": 1, "agent_key": "tech_engineer",
         "state": "NAO_IDENTIFICADO", "confidence": 0.0, "flag": None,
         "label": "Endereço", "value": ""},
        # §4 — 1 CONFIRMADO, 1 PREMISSA
        {"id": "m2.subsea.4.1", "section_id": 4, "agent_key": "subsea_specialist",
         "state": "CONFIRMADO", "confidence": 0.9, "flag": "observacao",
         "label": "X65", "value": "X65 PSL2 sour"},
        {"id": "m2.subsea.4.2", "section_id": 4, "agent_key": "subsea_specialist",
         "state": "PREMISSA", "confidence": 0.75, "flag": None,
         "label": "Cladding", "value": "Inconel 625"},
        # §9 — 1 NAO_IDENT
        {"id": "m2.commercial.9.1", "section_id": 9, "agent_key": "commercial_log",
         "state": "NAO_IDENTIFICADO", "confidence": 0.0, "flag": "bloqueante",
         "label": "INCOTERM", "value": "—"},
    ]


def test_masterplan_overview_basic_shape():
    items = _items_fixture()
    data = _data_with(
        masterplan_items_total=70,
        masterplan_confirmados=57,
        masterplan_premissas=8,
        masterplan_nao_identificados=5,
        flags_bloqueantes=4,
        flags_relevantes=14,
        masterplan_items=items,
        modo2_agents={
            "tech_engineer": {"label": "Tech-Engineer", "total": 21,
                              "confidence_media": 0.946, "red_heuristics_fired": ["TECH-RH-003"]},
            "commercial_log": {"label": "Commercial-Log", "total": 13,
                               "confidence_media": 0.85, "red_heuristics_fired": []},
            "subsea_specialist": {"label": "Subsea-Specialist", "total": 36,
                                  "confidence_media": 0.90,
                                  "red_heuristics_fired": ["SUB-RH-002", "SUB-RH-003"]},
        },
    )
    ctx = masterplan_overview.render_context(data)
    # 6 KPIs (4 estados + 2 flags)
    assert "kpis" in ctx and len(ctx["kpis"]) == 6
    by_label = {k["label"].lower(): k["value"] for k in ctx["kpis"]}
    # All 4 estados present
    assert any("total" in l for l in by_label)
    assert any("confirmad" in l for l in by_label)
    assert any("premissa" in l for l in by_label)
    assert any("ident" in l for l in by_label)
    # 2 flag KPIs
    assert any("bloque" in l for l in by_label)
    assert any("relevant" in l for l in by_label)


def test_masterplan_overview_agents_table():
    items = _items_fixture()
    data = _data_with(
        masterplan_items=items,
        modo2_agents={
            "tech_engineer": {"label": "Tech-Engineer", "total": 21,
                              "confidence_media": 0.946,
                              "red_heuristics_fired": ["TECH-RH-003"]},
            "subsea_specialist": {"label": "Subsea-Specialist", "total": 36,
                                  "confidence_media": 0.90,
                                  "red_heuristics_fired": ["SUB-RH-002", "SUB-RH-003"]},
        },
    )
    ctx = masterplan_overview.render_context(data)
    agents = ctx["agents_table"]
    # One row per modo2_agents entry
    assert len(agents) == 2
    by_agent = {a["agent_key"]: a for a in agents}
    assert by_agent["tech_engineer"]["items"] == 21
    assert abs(by_agent["tech_engineer"]["confidence_media"] - 0.946) < 1e-6
    # red_heuristics_fired must be a COUNT (int), not a list
    assert isinstance(by_agent["tech_engineer"]["red_heuristics_fired"], int)
    assert by_agent["tech_engineer"]["red_heuristics_fired"] == 1
    assert by_agent["subsea_specialist"]["red_heuristics_fired"] == 2


def test_masterplan_overview_heatmap_grid_complete():
    """Heatmap is 11 sections × 4 states, regardless of data sparsity."""
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = masterplan_overview.render_context(data)
    hm = ctx["heatmap"]
    assert "sections" in hm
    assert len(hm["sections"]) == 11, "Heatmap must have 11 rows (§1..§11)"
    section_ids = [s["section_id"] for s in hm["sections"]]
    assert section_ids == list(range(1, 12))
    # Each row has counts for all 4 states
    for row in hm["sections"]:
        for state in ("CONFIRMADO", "PREMISSA", "NAO_IDENTIFICADO", "BLOQUEANTE"):
            assert state in row["counts"], f"Missing {state} in section {row['section_id']}"


def test_masterplan_overview_heatmap_aggregates_correctly():
    """Items in §1 sum into the right buckets."""
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = masterplan_overview.render_context(data)
    s1 = next(s for s in ctx["heatmap"]["sections"] if s["section_id"] == 1)
    # §1 fixture: 2 CONFIRMADO + 1 PREMISSA + 1 NAO_IDENT + 1 BLOQ
    assert s1["counts"]["CONFIRMADO"] == 2
    assert s1["counts"]["PREMISSA"] == 1
    assert s1["counts"]["NAO_IDENTIFICADO"] == 1
    assert s1["counts"]["BLOQUEANTE"] == 1
    # §4: 1 CONFIRMADO + 1 PREMISSA, no flags
    s4 = next(s for s in ctx["heatmap"]["sections"] if s["section_id"] == 4)
    assert s4["counts"]["CONFIRMADO"] == 1
    assert s4["counts"]["PREMISSA"] == 1
    assert s4["counts"]["BLOQUEANTE"] == 0
    # §9: 1 NAO_IDENT + 1 BLOQ
    s9 = next(s for s in ctx["heatmap"]["sections"] if s["section_id"] == 9)
    assert s9["counts"]["NAO_IDENTIFICADO"] == 1
    assert s9["counts"]["BLOQUEANTE"] == 1
    # Empty section §3 stays at zero
    s3 = next(s for s in ctx["heatmap"]["sections"] if s["section_id"] == 3)
    assert all(c == 0 for c in s3["counts"].values())


def test_masterplan_overview_heatmap_max_count_nonzero():
    """max_count must be >= 1 even when grid is fully empty (avoid div-by-zero in template)."""
    data = _data_with(masterplan_items=[])
    ctx = masterplan_overview.render_context(data)
    assert ctx["heatmap"]["max_count"] >= 1


def test_masterplan_overview_heatmap_section_labels_present():
    """Each section row has a human-readable label like '§5 Soldagem'."""
    data = _data_with(masterplan_items=_items_fixture())
    ctx = masterplan_overview.render_context(data)
    for row in ctx["heatmap"]["sections"]:
        assert "label" in row and row["label"]
        assert "§" in row["label"]


# =========================================================================
# §4.1 — Items explorer (76 row table + sidebar filters + cross-filter bus)
# =========================================================================

def test_items_explorer_basic_shape():
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    assert "items" in ctx
    assert "filter_options" in ctx
    assert "total_items" in ctx
    # total_items derives from len(items), NOT from masterplan_items_total
    assert ctx["total_items"] == len(items)


def test_items_explorer_items_have_required_keys():
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    sample = ctx["items"][0]
    # Required keys for data-attrs + display
    required = {"id", "section_id", "agent", "state", "value_short", "value_full",
                "confidence", "flag", "source", "proposed_action", "label", "data_text"}
    assert required.issubset(sample.keys()), f"missing: {required - sample.keys()}"


def test_items_explorer_flag_normalized_to_nenhuma_when_missing():
    """Items without flag get the literal 'nenhuma' (matches filter option)."""
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    no_flag = [i for i in ctx["items"] if i["flag"] == "nenhuma"]
    # Fixture: 2 items have flag=None (m2.tech.1.2 and m2.subsea.4.2)
    assert len(no_flag) >= 2


def test_items_explorer_filter_options_canonical():
    """Filter options use canonical full values, matching data-attrs the bus emits."""
    items = _items_fixture()
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    opts = ctx["filter_options"]
    # States: full uppercase
    state_values = [s if isinstance(s, str) else s[0] for s in opts["states"]]
    assert "CONFIRMADO" in state_values
    assert "PREMISSA" in state_values
    assert "NAO_IDENTIFICADO" in state_values
    # Flags: lowercase + nenhuma
    flag_values = [f if isinstance(f, str) else f[0] for f in opts["flags"]]
    assert "bloqueante" in flag_values
    assert "relevante" in flag_values
    assert "observacao" in flag_values
    assert "nenhuma" in flag_values
    # Sections: 11 entries (always all sections, even if some empty)
    assert len(opts["sections"]) == 11


def test_items_explorer_value_short_truncated():
    """value_short caps at 180 chars, with ellipsis if truncated."""
    long_text = "x" * 500
    items = [{
        "id": "m2.tech.1.1", "section_id": 1, "agent_key": "tech_engineer",
        "state": "CONFIRMADO", "confidence": 0.9, "flag": None,
        "label": "test", "value": long_text,
    }]
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    assert len(ctx["items"][0]["value_short"]) <= 183  # 180 + ellipsis
    # Full preserved
    assert len(ctx["items"][0]["value_full"]) == 500


def test_items_explorer_data_text_lowercased_for_search():
    items = [{
        "id": "m2.tech.1.1", "section_id": 1, "agent_key": "tech_engineer",
        "state": "CONFIRMADO", "confidence": 0.9, "flag": None,
        "label": "Cliente FINAL", "value": "TotalEnergies",
    }]
    data = _data_with(masterplan_items=items)
    ctx = items_explorer.render_context(data)
    # data_text used for case-insensitive search; lower + label + value combined
    dt = ctx["items"][0]["data_text"]
    assert "cliente final" in dt
    assert "totalenergies" in dt
    # Should not contain double quotes (would break attr value)
    assert '"' not in dt


# =========================================================================
# §5 — VD-002 radar (6 dimensoes × Chart.js radar + dim table + worst cats)
# =========================================================================

def _vd002_data_with(**overrides) -> ProjectData:
    """ProjectData fixture for VD-002 tests.

    medias_dim is the canonical source of truth (Modo 3 averages over all
    21 categorias). D4 and D5 are stored RAW (lower = better); the radar
    must invert them so "outward = better".
    """
    defaults_medias = {"d1": 9.31, "d2": 8.50, "d3": 8.05,
                       "d4": 2.14, "d5": 1.21, "d6": 5.86}
    defaults_medias.update(overrides.pop("medias_dim", {}))
    defaults_cats = [
        {"id": 1, "nome": "Projeto", "d1": 9.4, "d2": 10.0, "d3": 6.0,
         "d4": 5.0, "d5": 0.0, "d6_numeric": 8, "d6_label": "alto",
         "nota": "FLAG-B-001 central", "score_medio": 8.08},
        {"id": 2, "nome": "Cliente", "d1": 9.0, "d2": 9.5, "d3": 6.7,
         "d4": 4.0, "d5": 0.0, "d6_numeric": 5, "d6_label": "medio",
         "nota": "", "score_medio": 7.94},
        {"id": 3, "nome": "ETs", "d1": 9.6, "d2": 8.9, "d3": 8.0,
         "d4": 2.0, "d5": 0.0, "d6_numeric": 5, "d6_label": "medio",
         "nota": "", "score_medio": 9.10},
    ]
    cats_override = overrides.pop("categorias_vd002", None)
    cats = cats_override if cats_override is not None else defaults_cats
    atencao_override = overrides.pop("categorias_atencao_critica", None)
    if atencao_override is None:
        # Mimic _shared.load_project: top 5 worst by score_medio, filtered < 8.5
        sorted_c = sorted(cats, key=lambda c: c.get("score_medio", 10))
        atencao = [c for c in sorted_c[:5] if c.get("score_medio", 10) < 8.5]
    else:
        atencao = atencao_override
    return _data_with(
        medias_dim=defaults_medias,
        categorias_vd002=cats,
        categorias_atencao_critica=atencao,
        **overrides,
    )


def test_vd002_radar_dim_labels_six_axes():
    """Radar must expose exactly 6 axis labels (D1..D6)."""
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "dim_labels" in ctx
    assert len(ctx["dim_labels"]) == 6
    # Each label references the dimension number (D1..D6)
    joined = " ".join(ctx["dim_labels"]).upper()
    for n in (1, 2, 3, 4, 5, 6):
        assert f"D{n}" in joined, f"missing D{n} label"


def test_vd002_radar_dim_means_raw():
    """dim_means must hold the 6 raw averages, unchanged from medias_dim."""
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "dim_means" in ctx
    assert len(ctx["dim_means"]) == 6
    # Raw: d1=9.31, d2=8.50, d3=8.05, d4=2.14, d5=1.21, d6=5.86
    assert abs(ctx["dim_means"][0] - 9.31) < 1e-6
    assert abs(ctx["dim_means"][3] - 2.14) < 1e-6
    assert abs(ctx["dim_means"][4] - 1.21) < 1e-6


def test_vd002_radar_d4_d5_inverted_for_radar():
    """dim_means_for_radar must invert D4 and D5 (outward = better)."""
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "dim_means_for_radar" in ctx
    assert len(ctx["dim_means_for_radar"]) == 6
    # D1, D2, D3, D6 unchanged
    assert abs(ctx["dim_means_for_radar"][0] - 9.31) < 1e-6
    assert abs(ctx["dim_means_for_radar"][1] - 8.50) < 1e-6
    assert abs(ctx["dim_means_for_radar"][2] - 8.05) < 1e-6
    assert abs(ctx["dim_means_for_radar"][5] - 5.86) < 1e-6
    # D4 inverted: 10 - 2.14 = 7.86
    assert abs(ctx["dim_means_for_radar"][3] - (10 - 2.14)) < 1e-6
    # D5 inverted: 10 - 1.21 = 8.79
    assert abs(ctx["dim_means_for_radar"][4] - (10 - 1.21)) < 1e-6


def test_vd002_radar_inverted_values_clamped_to_0_10():
    """If a raw d4/d5 is out of band (e.g. > 10), the inverted value clamps to [0, 10]."""
    ctx = vd002_radar.render_context(_vd002_data_with(
        medias_dim={"d4": 12.0, "d5": -1.0}
    ))
    # 10 - 12 = -2 -> clamp to 0; 10 - (-1) = 11 -> clamp to 10
    assert 0.0 <= ctx["dim_means_for_radar"][3] <= 10.0
    assert 0.0 <= ctx["dim_means_for_radar"][4] <= 10.0


def test_vd002_radar_data_shape_for_chartjs():
    """radar_data must be a JSON-serialisable Chart.js dataset structure."""
    import json
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "radar_data" in ctx
    rd = ctx["radar_data"]
    assert isinstance(rd, dict)
    assert "labels" in rd
    assert "datasets" in rd
    assert len(rd["labels"]) == 6
    assert isinstance(rd["datasets"], list) and len(rd["datasets"]) == 1
    ds = rd["datasets"][0]
    assert "data" in ds and len(ds["data"]) == 6
    # Roundtrip: must be JSON-serialisable (no NaN/Inf)
    s = json.dumps(rd, allow_nan=False)
    assert "NaN" not in s and "Infinity" not in s


def test_vd002_radar_top_categorias_present():
    """top_categorias must list the worst-scoring categorias for the preview table."""
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "top_categorias" in ctx
    # Sorted ascending by score_medio (worst first)
    scores = [c.get("score_medio", 10) for c in ctx["top_categorias"]]
    assert scores == sorted(scores), "top_categorias must be ascending by score_medio"


def test_vd002_radar_preview_banner_when_under_21():
    """When categorias_vd002 has < 21 entries, render flag for preview warning."""
    ctx = vd002_radar.render_context(_vd002_data_with())  # fixture has 3 entries
    assert "is_preview" in ctx
    assert ctx["is_preview"] is True
    assert ctx.get("categorias_count") == 3


def test_vd002_radar_full_no_banner_when_21():
    """When categorias_vd002 has 21 entries, no preview banner."""
    cats = []
    for i in range(1, 22):
        cats.append({"id": i, "nome": f"Categoria {i}", "d1": 8.0, "d2": 8.0,
                     "d3": 8.0, "d4": 2.0, "d5": 1.0, "d6_numeric": 5,
                     "d6_label": "medio", "nota": "", "score_medio": 8.4})
    ctx = vd002_radar.render_context(_vd002_data_with(
        categorias_vd002=cats,
        # Force the atencao list to mirror what load_project would build
        categorias_atencao_critica=cats[:5],
    ))
    assert ctx["is_preview"] is False
    assert ctx["categorias_count"] == 21


def test_vd002_radar_dim_rows_for_table():
    """dim_rows must give a per-dimension table-ready list with label + raw mean."""
    ctx = vd002_radar.render_context(_vd002_data_with())
    assert "dim_rows" in ctx
    assert len(ctx["dim_rows"]) == 6
    sample = ctx["dim_rows"][0]
    # Each row has at least: id, label, mean (raw), is_inverted (for D4/D5)
    assert "id" in sample
    assert "label" in sample
    assert "mean" in sample
    # D4 and D5 flagged as inverted
    d4_row = next(r for r in ctx["dim_rows"] if r["id"].lower() == "d4")
    d5_row = next(r for r in ctx["dim_rows"] if r["id"].lower() == "d5")
    assert d4_row["is_inverted"] is True
    assert d5_row["is_inverted"] is True
    # D1 is not inverted
    d1_row = next(r for r in ctx["dim_rows"] if r["id"].lower() == "d1")
    assert d1_row["is_inverted"] is False


def test_vd002_radar_recomendacao_passes_through():
    """recomendacao_geral should be exposed for the section's mini-summary."""
    ctx = vd002_radar.render_context(_vd002_data_with(recomendacao_geral="atencao"))
    assert ctx.get("recomendacao") == "atencao"


def test_vd002_radar_empty_data_no_crash():
    """No categorias and zero medias must produce a valid (empty-friendly) context."""
    data = _data_with(
        medias_dim={"d1": 0.0, "d2": 0.0, "d3": 0.0, "d4": 0.0, "d5": 0.0, "d6": 0.0},
        categorias_vd002=[],
        categorias_atencao_critica=[],
    )
    ctx = vd002_radar.render_context(data)
    assert len(ctx["dim_means"]) == 6
    assert len(ctx["dim_means_for_radar"]) == 6
    assert ctx["top_categorias"] == []
    # All zero, inverted D4/D5 = 10 — radar_data still valid JSON
    import json
    json.dumps(ctx["radar_data"], allow_nan=False)


# =========================================================================
# §4.2 — Agents diagram (Mermaid flowchart LR + per-agent KPI panel)
# =========================================================================

def _agents_data_with(**overrides) -> ProjectData:
    """ProjectData fixture for agents_diagram tests.

    Real `modo2_agents` (per _shared.py) uses underscore keys and only holds
    the 3 specialists (tech/commercial/<product>). flagger + redteam KPIs come
    from `flags_*` and `modo2_redteam_summary`.
    """
    defaults_agents = {
        "tech_engineer": {
            "label": "Tech-Engineer",
            "total": 21,
            "confirmado": 18,
            "premissa": 2,
            "nao_identificado": 1,
            "bloqueantes": 1,
            "relevantes": 3,
            "observacoes": 0,
            "confidence_media": 0.946,
            "red_heuristics_fired": ["TECH-RH-003"],
        },
        "commercial_log": {
            "label": "Commercial-Log",
            "total": 13,
            "confirmado": 7,
            "premissa": 4,
            "nao_identificado": 2,
            "bloqueantes": 2,
            "relevantes": 5,
            "observacoes": 1,
            "confidence_media": 0.85,
            "red_heuristics_fired": ["COM-RH-001", "COM-RH-003"],
        },
        "subsea_specialist": {
            "label": "Subsea-Specialist",
            "total": 36,
            "confirmado": 28,
            "premissa": 5,
            "nao_identificado": 3,
            "bloqueantes": 1,
            "relevantes": 5,
            "observacoes": 2,
            "confidence_media": 0.90,
            "red_heuristics_fired": ["SUB-RH-002", "SUB-RH-003"],
        },
    }
    defaults_agents.update(overrides.pop("modo2_agents", {}))
    defaults_redteam = {
        "items_auditados": 70,
        "alucinacoes": 1,
        "premissas_frouxas": 2,
        "contradicoes": 0,
        "nao_identificados_orfaos": 0,
        "paranoia_ratio": 0.04,
        "limite_paranoia": 0.15,
        "red_lines_preservadas": 12,
        "veredito": "OK",
    }
    defaults_redteam.update(overrides.pop("modo2_redteam_summary", {}))
    return _data_with(
        product_type=overrides.pop("product_type", "subsea"),
        modo2_agents=defaults_agents,
        modo2_redteam_summary=defaults_redteam,
        flags_bloqueantes=overrides.pop("flags_bloqueantes", 4),
        flags_relevantes=overrides.pop("flags_relevantes", 13),
        flags_observacoes=overrides.pop("flags_observacoes", 14),
        redteam_patches=overrides.pop("redteam_patches", 3),
        **overrides,
    )


def test_agents_diagram_has_5_agents():
    """The 5-agent Modo 2 layout: 3 specialists (parallel) + flagger + redteam."""
    ctx = agents_diagram.render_context(_agents_data_with())
    assert "agents" in ctx
    assert len(ctx["agents"]) == 5
    keys = [a["key"] for a in ctx["agents"]]
    assert keys == [
        "tech-engineer", "commercial-log", "subsea-specialist",
        "riscos-flagger", "redteam",
    ]


def test_agents_diagram_mermaid_syntax_valid():
    """Mermaid source: starts with `flowchart LR`, contains all 5 nodes."""
    ctx = agents_diagram.render_context(_agents_data_with())
    src = ctx["mermaid_src"]
    assert "flowchart LR" in src
    # Each agent's underlying node id (sanitised) appears
    for node_id in ("tech_engineer", "commercial_log", "subsea_specialist",
                    "riscos_flagger", "redteam"):
        assert node_id in src, f"missing node id {node_id} in mermaid src"
    # Entry + exit nodes
    assert "state.modo1" in src
    assert "state.modo2" in src
    # Parallel structure: M1 -> each specialist
    assert "M1 --> tech_engineer" in src
    assert "M1 --> commercial_log" in src
    assert "M1 --> subsea_specialist" in src
    # Specialists -> flagger
    assert "tech_engineer --> riscos_flagger" in src
    # Flagger -> redteam -> M2
    assert "riscos_flagger --> redteam" in src
    assert "redteam --> M2" in src


def test_agents_diagram_kpis_per_agent():
    """Each agent dict exposes the 4 KPIs used by the side panel."""
    ctx = agents_diagram.render_context(_agents_data_with())
    required_keys = {"key", "label", "total", "confidence_media",
                     "red_heuristics_fired", "bloqueantes"}
    for a in ctx["agents"]:
        assert required_keys.issubset(a.keys()), \
            f"agent {a.get('key')} missing keys: {required_keys - a.keys()}"
        # types
        assert isinstance(a["total"], int)
        assert isinstance(a["confidence_media"], (int, float))
        assert isinstance(a["red_heuristics_fired"], list)
        assert isinstance(a["bloqueantes"], int)


def test_agents_diagram_specialists_pull_from_modo2_agents():
    """Specialists' KPIs come from modo2_agents (underscored keys)."""
    ctx = agents_diagram.render_context(_agents_data_with())
    by_key = {a["key"]: a for a in ctx["agents"]}
    tech = by_key["tech-engineer"]
    assert tech["total"] == 21
    assert abs(tech["confidence_media"] - 0.946) < 1e-6
    assert tech["red_heuristics_fired"] == ["TECH-RH-003"]
    assert tech["bloqueantes"] == 1
    com = by_key["commercial-log"]
    assert com["total"] == 13
    assert com["bloqueantes"] == 2
    sub = by_key["subsea-specialist"]
    assert sub["total"] == 36
    assert sub["red_heuristics_fired"] == ["SUB-RH-002", "SUB-RH-003"]


def test_agents_diagram_flagger_synthesised_from_flags():
    """riscos-flagger KPIs are synthesised from data.flags_* counters."""
    ctx = agents_diagram.render_context(_agents_data_with(
        flags_bloqueantes=4, flags_relevantes=13, flags_observacoes=14,
    ))
    by_key = {a["key"]: a for a in ctx["agents"]}
    flagger = by_key["riscos-flagger"]
    # total = sum of all 3 severity bands
    assert flagger["total"] == 4 + 13 + 14
    assert flagger["bloqueantes"] == 4


def test_agents_diagram_redteam_synthesised_from_summary():
    """redteam KPIs come from modo2_redteam_summary + redteam_patches."""
    ctx = agents_diagram.render_context(_agents_data_with(
        modo2_redteam_summary={"items_auditados": 70, "paranoia_ratio": 0.04,
                                "veredito": "OK"},
        redteam_patches=3,
    ))
    by_key = {a["key"]: a for a in ctx["agents"]}
    redteam = by_key["redteam"]
    # total = items_auditados
    assert redteam["total"] == 70
    # bloqueantes for redteam mapped to contradicoes/alucinacoes (0 in this fixture)
    assert isinstance(redteam["bloqueantes"], int)


def test_agents_diagram_picks_product_specialist():
    """For product_type=vasos, the diagram uses vasos_specialist (not subsea)."""
    ctx = agents_diagram.render_context(_agents_data_with(
        product_type="vasos",
        modo2_agents={
            "tech_engineer": {"label": "Tech-Engineer", "total": 10,
                              "confidence_media": 0.9, "bloqueantes": 0,
                              "red_heuristics_fired": []},
            "commercial_log": {"label": "Commercial-Log", "total": 8,
                               "confidence_media": 0.8, "bloqueantes": 0,
                               "red_heuristics_fired": []},
            "vasos_specialist": {"label": "Vasos-Specialist", "total": 25,
                                 "confidence_media": 0.88, "bloqueantes": 1,
                                 "red_heuristics_fired": ["VAS-RH-001"]},
        },
    ))
    keys = [a["key"] for a in ctx["agents"]]
    # Specialist slot now reads "vasos-specialist" instead of "subsea-specialist"
    assert "vasos-specialist" in keys
    assert "subsea-specialist" not in keys
    # mermaid_src reflects the swap
    assert "vasos_specialist" in ctx["mermaid_src"]


def test_agents_diagram_total_renders_in_mermaid_label():
    """Mermaid node labels embed the per-agent item count."""
    ctx = agents_diagram.render_context(_agents_data_with())
    src = ctx["mermaid_src"]
    # tech_engineer has 21 items
    assert "21 items" in src or "21 item" in src
    # commercial 13 items
    assert "13" in src


# =========================================================================
# §4.4 — Sankey lacunas Modo 1 -> status pos-Modo 2
# =========================================================================

def _sankey_data_with(**overrides) -> ProjectData:
    """ProjectData fixture for sankey tests with realistic SAIPEM-like values."""
    defaults_lacunas = [
        {"id": "lacuna-1",
         "tipo_documento": "Datasheet X65 PSL",
         "criticidade": "critico",
         "status": "pendente",
         "proposed_action": "Solicitar via Clarification Matrix"},
        {"id": "lacuna-2",
         "tipo_documento": "AVL Petrobras",
         "criticidade": "critico",
         "status": "pendente",
         "proposed_action": "Solicitar AVL"},
    ]
    defaults_status = [
        {"lacuna_id": "lacuna-1",
         "label": "Datasheet X65 PSL",
         "status_pos_modo2": "impacto_reduzido",
         "razao": "Subsea-specialist confirmou via Responsibilities Matrix R47-R48",
         "followup_flag": "FLAG-R-006"},
        {"lacuna_id": "lacuna-2",
         "label": "AVL Petrobras",
         "status_pos_modo2": "impacto_reduzido",
         "razao": "SAIPEM controla AVL para materiais free-issue",
         "followup_flag": "FLAG-R-006 unificada"},
    ]
    lacs = overrides.pop("lacunas_criticas", defaults_lacunas)
    statuses = overrides.pop("modo2_lacunas_modo1_status", defaults_status)
    return _data_with(
        lacunas_criticas=lacs,
        modo2_lacunas_modo1_status=statuses,
        **overrides,
    )


def test_sankey_basic_shape():
    """Returns nodes (N lacunas + 3 status sinks) and links (one per lacuna)."""
    data = _sankey_data_with()
    ctx = lacunas_m1_m2.render_context(data)
    assert ctx["disabled"] is False
    # 2 lacunas + 3 status nodes
    assert len(ctx["nodes"]) == 2 + 3
    # One link per lacuna with mapped status
    assert len(ctx["links"]) == 2
    # status_counts canonical keys
    assert set(ctx["status_counts"].keys()) == {
        "RESOLVIDA", "IMPACTO_REDUZIDO", "AINDA_CRITICO",
    }
    # sankey_data must be tojson-friendly (no NaN/Inf, plain dict)
    import json
    json.dumps(ctx["sankey_data"], allow_nan=False)
    assert "nodes" in ctx["sankey_data"]
    assert "links" in ctx["sankey_data"]


def test_sankey_handles_empty_lacunas():
    """No lacunas (or no status mapping) -> disabled=True with razao."""
    # No lacunas at all
    data1 = _data_with(lacunas_criticas=[], modo2_lacunas_modo1_status=[])
    ctx1 = lacunas_m1_m2.render_context(data1)
    assert ctx1["disabled"] is True
    assert ctx1.get("razao")  # non-empty explanation

    # Lacunas present but no Modo 2 status mapping (Modo 2 v0.1 fallback)
    data2 = _sankey_data_with(modo2_lacunas_modo1_status=[])
    ctx2 = lacunas_m1_m2.render_context(data2)
    assert ctx2["disabled"] is True
    assert ctx2.get("razao")


def test_sankey_status_distribution():
    """status_counts buckets each lacuna into the canonical 3 outcomes."""
    statuses = [
        {"lacuna_id": "lacuna-1", "label": "Datasheet X65",
         "status_pos_modo2": "resolvida", "razao": "ok"},
        {"lacuna_id": "lacuna-2", "label": "AVL",
         "status_pos_modo2": "impacto_reduzido", "razao": "ok"},
        {"lacuna_id": "lacuna-3", "label": "ITP",
         "status_pos_modo2": "ainda_critico", "razao": "ok"},
        {"lacuna_id": "lacuna-4", "label": "DT-extra",
         "status_pos_modo2": "IMPACTO REDUZIDO", "razao": "ok"},
    ]
    lacs = [
        {"id": f"lacuna-{i}", "tipo_documento": f"doc-{i}",
         "criticidade": "critico", "status": "pendente",
         "proposed_action": "x"}
        for i in (1, 2, 3, 4)
    ]
    data = _sankey_data_with(
        lacunas_criticas=lacs,
        modo2_lacunas_modo1_status=statuses,
    )
    ctx = lacunas_m1_m2.render_context(data)
    assert ctx["status_counts"]["RESOLVIDA"] == 1
    # both "impacto_reduzido" and "IMPACTO REDUZIDO" normalize to canonical
    assert ctx["status_counts"]["IMPACTO_REDUZIDO"] == 2
    assert ctx["status_counts"]["AINDA_CRITICO"] == 1
    # 4 links total, 4 lacuna nodes + 3 status nodes = 7 nodes
    assert len(ctx["links"]) == 4
    assert len(ctx["nodes"]) == 7


# =========================================================================
# §4.3 — Riscos §11 consolidados (6 narrativas MASTERPLAN §11)
# =========================================================================

def _secao11_fixture() -> dict:
    """Realistic SAIPEM-like §11 narrative dict (flat: key -> string)."""
    return {
        "11_1_premissas_adotadas": "8 PREMISSAs explícitas (0 tech + 2 commercial + 6 subsea); 5 com confidence < 0.85 (frouxas — vetores de scope creep).",
        "11_2_dados_indefinidos": "5 NAO_IDENTIFICADOs (1 commercial + 4 subsea). Lacuna-1 e Lacuna-2 do Modo 1 reduzidas pelo Modo 2.",
        "11_3_cronograma_realista": "PARCIAL — realista se TotalEnergies/Saipem só. TIGHT (+8-12 sem) se Petrobras impuser N-series concorrente.",
        "11_4_risco_alteracao_escopo": "ALTO — 5 premissas frouxas + 3 conflitos internos (TP §3 vs SoW §5.2/§6.4). Impacto 5-12% contract value.",
        "11_5_contingencia": "Orçamento não declara contingência explícita. Recomendar 5% (teto banda KB-03 §13) para Modo 3 dado 4 BLOQ + 13 REL.",
        "11_6_revisoes_tecnicas_posteriores": "PARCIAL — VOR mecanismo existe; GTC Cl.12.2 firm/fixed conflita com CGF DELP Cl.7.6 (BLOQUEANTE FLAG-B-002).",
    }


def test_secao11_basic_shape():
    """Returns 6 narratives, each with titulo + nivel + narrativa + nivel_cor."""
    data = _data_with(modo2_secao_11=_secao11_fixture())
    ctx = riscos_secao11.render_context(data)
    assert ctx["disabled"] is False
    assert len(ctx["narrativas"]) == 6
    for n in ctx["narrativas"]:
        assert "titulo" in n and n["titulo"]
        assert "nivel" in n and n["nivel"]
        assert "narrativa" in n and n["narrativa"]
        assert "nivel_cor" in n and n["nivel_cor"].startswith("#")
        assert "§11" in n["titulo"]


def test_secao11_nivel_color_map():
    """nivel CRITICO/ALTO/PARCIAL map to canonical colors."""
    data = _data_with(modo2_secao_11={
        "11_1_x": "CRITICO — escalada urgente",
        "11_2_y": "ALTO — risco material",
        "11_3_z": "PARCIAL — cronograma a confirmar",
        "11_4_w": "Texto genérico sem nivel",
        "11_5_a": "ALTO — outro alto",
        "11_6_b": "CRITICO — bloqueio total",
    })
    ctx = riscos_secao11.render_context(data)
    by_nivel: dict[str, list[str]] = {}
    for n in ctx["narrativas"]:
        by_nivel.setdefault(n["nivel"], []).append(n["nivel_cor"].lower())
    # CRITICO -> #C00000 (DELP red); ALTO -> orange; PARCIAL -> yellow
    assert "#c00000" in by_nivel.get("CRITICO", [])
    # ALTO color (orange tint, e.g. #f59e0b)
    alto_cor = by_nivel.get("ALTO", [None])[0]
    assert alto_cor and alto_cor != "#c00000"
    # PARCIAL color present
    parcial_cor = by_nivel.get("PARCIAL", [None])[0]
    assert parcial_cor and parcial_cor != "#c00000"


def test_secao11_handles_empty():
    """Empty / missing secao_11 -> disabled placeholder, not hidden."""
    data1 = _data_with(modo2_secao_11={})
    ctx1 = riscos_secao11.render_context(data1)
    assert ctx1["disabled"] is True
    assert ctx1.get("razao")  # non-empty explanation
    assert ctx1["narrativas"] == []

    # No field at all
    data2 = _data_with()
    ctx2 = riscos_secao11.render_context(data2)
    assert ctx2["disabled"] is True


def test_secao11_titulo_derived_from_key():
    """Titulos are derived from the key (e.g. '11_4_risco_alteracao_escopo' -> '§11.4 ...')."""
    data = _data_with(modo2_secao_11={
        "11_4_risco_alteracao_escopo": "ALTO — texto",
    })
    ctx = riscos_secao11.render_context(data)
    assert len(ctx["narrativas"]) == 1
    assert ctx["narrativas"][0]["titulo"].startswith("§11.4")


# =========================================================================
# §4.5 — Red-team audit panel
# =========================================================================

def _redteam_fixture() -> ProjectData:
    """Realistic SAIPEM-like ProjectData for redteam_panel tests."""
    return _data_with(
        proposal_type="compra",
        modo2_redteam_summary={
            "items_auditados": 99,
            "alucinacoes": 2,
            "premissas_frouxas": 1,
            "contradicoes": 3,
            "nao_identificados_orfaos": 0,
            "paranoia_ratio": 0.0286,
            "limite_paranoia": 0.15,
            "red_lines_preservadas": 4,
            "veredito": "saudavel",
        },
        modo2_redteam_patches_detalhados=[
            {"patch_id": "P-001", "tipo": "downgrade_specificity",
             "alvo": "m2.commercial.9.3", "descricao": "Remover valor inventado",
             "aplicar_em": "modo3_consolidacao"},
            {"patch_id": "P-002", "tipo": "typo_correction",
             "alvo": "subsea preamble", "descricao": "Corrigir norma"},
            {"patch_id": "P-003", "tipo": "flag_renumber",
             "alvo": "flagger", "descricao": "Dual-use renumber"},
            {"patch_id": "P-004", "tipo": "flag_add",
             "alvo": "flagger", "descricao": "Adicionar FLAG-O-013"},
            {"patch_id": "P-005", "tipo": "label_consistency",
             "alvo": "FLAG-R-007", "descricao": "Atualizar label"},
        ],
    )


def test_redteam_basic_shape():
    """Returns veredito, kpis (6), patches list, paranoia gauge data."""
    ctx = redteam_panel.render_context(_redteam_fixture())
    assert ctx.get("skip") is False or "skip" not in ctx
    assert "veredito" in ctx
    assert ctx["veredito"].upper() == "SAUDAVEL"
    assert "veredito_cor" in ctx and ctx["veredito_cor"].startswith("#")
    # 6 KPI cards: items_auditados, alucinacoes, premissas_frouxas,
    #             contradicoes, paranoia_ratio, red_lines_preservadas
    assert "kpis" in ctx and len(ctx["kpis"]) == 6
    by_label = {k["label"].lower(): k["value"] for k in ctx["kpis"]}
    assert any("audit" in l for l in by_label)
    assert any("alucin" in l for l in by_label)
    assert any("paranoia" in l for l in by_label)
    # 5 patches, each with required keys
    assert "patches" in ctx and len(ctx["patches"]) == 5
    sample = ctx["patches"][0]
    required = {"patch_id", "tipo", "alvo", "descricao", "aplicar_em"}
    assert required.issubset(sample.keys())
    # paranoia_ratio in [0,1]
    assert 0.0 <= ctx["paranoia_ratio"] <= 1.0


def test_redteam_skip_estimativa():
    """proposal_type=estimativa skips redteam gate -> placeholder context."""
    data = _data_with(
        proposal_type="estimativa",
        modo2_redteam_summary={},
        modo2_redteam_patches_detalhados=[],
    )
    ctx = redteam_panel.render_context(data)
    assert ctx.get("skip") is True
    assert ctx.get("razao")  # non-empty explanation


def test_redteam_paranoia_ratio_clamped():
    """Out-of-range paranoia_ratio clamps to [0, 1]."""
    data_hi = _data_with(
        proposal_type="compra",
        modo2_redteam_summary={"paranoia_ratio": 1.7, "veredito": "comprometido"},
    )
    ctx_hi = redteam_panel.render_context(data_hi)
    assert ctx_hi["paranoia_ratio"] == 1.0

    data_lo = _data_with(
        proposal_type="compra",
        modo2_redteam_summary={"paranoia_ratio": -0.3, "veredito": "saudavel"},
    )
    ctx_lo = redteam_panel.render_context(data_lo)
    assert ctx_lo["paranoia_ratio"] == 0.0


def test_redteam_veredito_color_map():
    """veredito maps SAUDAVEL=green, COMPROMETIDO=red regardless of input case."""
    data_ok = _data_with(
        proposal_type="compra",
        modo2_redteam_summary={"veredito": "saudavel", "paranoia_ratio": 0.04},
    )
    ctx_ok = redteam_panel.render_context(data_ok)
    assert ctx_ok["veredito_cor"].lower() != "#c00000"  # not red

    data_bad = _data_with(
        proposal_type="compra",
        modo2_redteam_summary={"veredito": "COMPROMETIDO", "paranoia_ratio": 0.5},
    )
    ctx_bad = redteam_panel.render_context(data_bad)
    assert ctx_bad["veredito_cor"].lower() == "#c00000"


def test_redteam_patches_tolerate_missing_aplicar_em():
    """Patches without aplicar_em don't crash, get a default."""
    data = _data_with(
        proposal_type="compra",
        modo2_redteam_summary={"veredito": "saudavel", "paranoia_ratio": 0.05},
        modo2_redteam_patches_detalhados=[
            {"patch_id": "P-X", "tipo": "typo_correction",
             "alvo": "node", "descricao": "fix"},
        ],
    )
    ctx = redteam_panel.render_context(data)
    assert len(ctx["patches"]) == 1
    assert "aplicar_em" in ctx["patches"][0]
    # Default should be non-empty placeholder
    assert ctx["patches"][0]["aplicar_em"]


# =========================================================================
# §6 — Contingência (waterfall Chart.js + breakdown table)
# =========================================================================

def _contingencia_fixture() -> ProjectData:
    """Realistic SAIPEM-like ProjectData for contingencia tests."""
    return _data_with(
        contingencia_valor_brl=1_200_000.0,
        contingencia_percentual=15.0,
        contingencia_metodo="soma_impactos_mais_3",
        contingencia_breakdown=[
            {"flag_id": "FLAG-B-002", "categoria": "11_Pagamento",
             "impacto_pct": 6.0, "descricao": "Inflação hedge"},
            {"flag_id": "FLAG-B-003", "categoria": "13_Multa",
             "impacto_pct": 5.0, "descricao": "LD cap exposure"},
            {"flag_id": "FLAG-B-001", "categoria": "2_Cliente",
             "impacto_pct": 3.0, "descricao": "Rework normativo"},
        ],
    )


def test_contingencia_basic_shape():
    """KPI cards + chart data + breakdown rows."""
    ctx = contingencia.render_context(_contingencia_fixture())
    # 3 KPI cards (valor, percentual, breakdown count)
    assert "kpis" in ctx and len(ctx["kpis"]) == 3
    by_label = {k["label"].lower(): k["value"] for k in ctx["kpis"]}
    assert any("valor" in l or "brl" in l for l in by_label)
    assert any("percent" in l or "%" in l for l in by_label)
    assert any("categoria" in l or "impact" in l or "breakdown" in l for l in by_label)
    # Chart data + breakdown rows
    assert "chart_data" in ctx
    assert "breakdown_rows" in ctx
    assert len(ctx["breakdown_rows"]) == 3
    # Pending PFP flag must exist (default False with non-zero value)
    assert "pending_pfp" in ctx
    assert ctx["pending_pfp"] is False


def test_contingencia_brl_formatted():
    """KPI for valor_brl must be formatted as BRL string (R$ 1.200.000,00)."""
    ctx = contingencia.render_context(_contingencia_fixture())
    valor_kpi = next((k for k in ctx["kpis"] if "valor" in k["label"].lower()
                      or "brl" in k["label"].lower()), None)
    assert valor_kpi is not None
    assert "R$" in str(valor_kpi["value"])
    # 1.200.000,00 format (Brazilian)
    assert "1.200.000" in str(valor_kpi["value"]) or "1200000" in str(valor_kpi["value"])
    # Percentual formatted
    pct_kpi = next((k for k in ctx["kpis"] if "percent" in k["label"].lower()
                    or "%" in k["label"].lower()), None)
    assert pct_kpi is not None
    assert "%" in str(pct_kpi["value"])


def test_contingencia_handles_zero():
    """contingencia_valor_brl=0 -> pending_pfp flag True (chart still renders from %)."""
    data = _data_with(
        contingencia_valor_brl=0.0,
        contingencia_percentual=5.0,
        contingencia_breakdown=[
            {"flag_id": "FLAG-B-001", "categoria": "2_Cliente",
             "impacto_pct": 3.0, "descricao": "Rework"},
        ],
    )
    ctx = contingencia.render_context(data)
    assert ctx["pending_pfp"] is True
    # Chart data still produced from impacto_pct (so the canvas renders)
    assert "chart_data" in ctx
    assert isinstance(ctx["chart_data"], dict)
    # tojson-safe (no NaN/Inf)
    import json
    json.dumps(ctx["chart_data"], allow_nan=False)


# =========================================================================
# §7 — Alertas P1/P2/P3 (3-column layout)
# =========================================================================

def test_alertas_basic_shape():
    """3 columns (P1/P2/P3) each with list of formatted alert strings."""
    data = _data_with(
        alertas_p1=["P1-001 — FLAG-B-001 cliente final ambíguo",
                    "P1-002 — FLAG-B-002 escalation"],
        alertas_p2=["P2-001 — Phased Array UT"],
        alertas_p3=["P3-001 — Cat 21 d3=4.0"],
    )
    ctx = alertas.render_context(data)
    # Three columns exposed
    assert "p1" in ctx and "p2" in ctx and "p3" in ctx
    # Each col has items + color + label
    for key in ("p1", "p2", "p3"):
        col = ctx[key]
        assert "items" in col
        assert "count" in col
        assert "cor" in col and col["cor"].startswith("#")
        assert "label" in col
    # P1 = red, P2 = orange-ish, P3 = blue-ish
    assert ctx["p1"]["cor"].lower() == "#c00000"
    assert ctx["p1"]["cor"].lower() != ctx["p2"]["cor"].lower()
    assert ctx["p2"]["cor"].lower() != ctx["p3"]["cor"].lower()


def test_alertas_counts_per_priority():
    """Each column's count reflects the list length; empty_state False if any non-empty."""
    data = _data_with(
        alertas_p1=["a", "b", "c"],
        alertas_p2=["x"],
        alertas_p3=[],
    )
    ctx = alertas.render_context(data)
    assert ctx["p1"]["count"] == 3
    assert ctx["p2"]["count"] == 1
    assert ctx["p3"]["count"] == 0
    assert ctx["empty_state"] is False
    # Items pass through as strings
    assert ctx["p1"]["items"] == ["a", "b", "c"]


def test_alertas_empty_state():
    """All 3 lists empty -> empty_state True."""
    data = _data_with(alertas_p1=[], alertas_p2=[], alertas_p3=[])
    ctx = alertas.render_context(data)
    assert ctx["empty_state"] is True
    assert ctx["p1"]["count"] == 0
    assert ctx["p2"]["count"] == 0
    assert ctx["p3"]["count"] == 0


# =========================================================================
# §8 — Recomendação narrativa + next_steps numerados
# =========================================================================

def test_recomendacao_basic_shape():
    """Heading + justificativa + next_steps list + assinatura placeholder."""
    data = _data_with(
        recomendacao_geral="atencao",
        recomendacao_justificativa="Override HITL: 4 BLOQ abertos. Parágrafo 1.\n\nParágrafo 2.",
        proximos_passos=[
            "Modo 4 full: gerar .docx/.xlsx/.pptx",
            "Reuniao Fechamento Etapa 13",
            "Diretoria Etapa 18 se aplicavel",
        ],
    )
    ctx = recomendacao.render_context(data)
    assert "heading" in ctx
    assert "heading_cor" in ctx and ctx["heading_cor"].startswith("#")
    assert "justificativa" in ctx
    # Justificativa exposed (template will paragraph-split or pass through)
    assert "Parágrafo" in ctx["justificativa"] or "Override" in ctx["justificativa"]
    # next_steps: list of dicts with idx + texto
    assert "next_steps" in ctx
    assert len(ctx["next_steps"]) == 3
    sample = ctx["next_steps"][0]
    assert "idx" in sample
    assert "texto" in sample
    # Assinatura placeholder
    assert "assinatura" in ctx


def test_recomendacao_color_by_recomendacao():
    """heading_cor maps from recomendacao_geral (atencao=red, saudavel=green, critico=dark-red)."""
    atc = recomendacao.render_context(_data_with(recomendacao_geral="atencao"))
    sau = recomendacao.render_context(_data_with(recomendacao_geral="saudavel"))
    cri = recomendacao.render_context(_data_with(recomendacao_geral="critico"))
    assert atc["heading_cor"].lower() == "#c00000"
    assert sau["heading_cor"].lower() != "#c00000"
    assert cri["heading_cor"].lower() != sau["heading_cor"].lower()
    # Headings (labels) differ
    assert "ATENÇ" in atc["heading"].upper()
    assert "SAUD" in sau["heading"].upper()
    assert "CRÍT" in cri["heading"].upper() or "CRIT" in cri["heading"].upper()


def test_recomendacao_next_steps_numerated():
    """next_steps come out as list of {idx (int, 1-based), texto (str)}."""
    data = _data_with(
        proximos_passos=["primeiro", "segundo", "terceiro", "quarto"],
    )
    ctx = recomendacao.render_context(data)
    assert len(ctx["next_steps"]) == 4
    # 1-based numbering
    indices = [s["idx"] for s in ctx["next_steps"]]
    assert indices == [1, 2, 3, 4]
    textos = [s["texto"] for s in ctx["next_steps"]]
    assert textos == ["primeiro", "segundo", "terceiro", "quarto"]


# =========================================================================
# §9 — Audit trail (timeline of audit-events.jsonl filtered by project_slug)
# =========================================================================
#
# Unlike all other html_sections, audit_trail.render_context() touches the
# filesystem (it walks outputs/audit/<YYYY-MM-DD>/audit-events.jsonl). To
# keep tests deterministic, every test below passes an explicit `audit_root`
# (a tmp_path) instead of relying on the default bundle resolution.

def _write_audit_line(jsonl_path, **fields):
    """Helper: append one JSON line to a jsonl file (creating parents)."""
    import json as _json
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(_json.dumps(fields) + "\n")


def test_audit_handles_no_events_dir(tmp_path):
    """Audit dir missing -> disabled context with razao, no crash."""
    data = _data_with(slug="P-test")
    # Point at a path that does NOT exist
    missing = tmp_path / "does-not-exist" / "audit"
    ctx = audit_trail.render_context(data, audit_root=missing)
    assert ctx["disabled"] is True
    assert ctx["events"] == []
    assert ctx["filtered_count"] == 0
    assert ctx.get("razao")  # non-empty explanation


def test_audit_filters_by_project_slug(tmp_path):
    """Only events whose project_slug matches data.slug appear."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-22" / "audit-events.jsonl"
    _write_audit_line(f, event_id="e1", ts="2026-05-22T10:00:00Z",
                      actor="agent:x@0.1", action="agent_run.start",
                      project_slug="P-test", payload_hash="aaa")
    _write_audit_line(f, event_id="e2", ts="2026-05-22T11:00:00Z",
                      actor="agent:y@0.1", action="agent_run.start",
                      project_slug="P-other", payload_hash="bbb")
    _write_audit_line(f, event_id="e3", ts="2026-05-22T12:00:00Z",
                      actor="human:analista", action="human.gate_decision",
                      project_slug="P-test", payload_hash="ccc")

    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    assert ctx["disabled"] is False
    assert ctx["filtered_count"] == 2
    event_ids = [e["event_id"] for e in ctx["events"]]
    assert "e1" in event_ids
    assert "e3" in event_ids
    assert "e2" not in event_ids


def test_audit_sorted_by_ts_desc(tmp_path):
    """Events come out newest first."""
    audit_root = tmp_path / "audit"
    f1 = audit_root / "2026-05-22" / "audit-events.jsonl"
    f2 = audit_root / "2026-05-23" / "audit-events.jsonl"
    _write_audit_line(f1, event_id="old", ts="2026-05-22T09:00:00Z",
                      actor="agent:a@0.1", action="agent_run.start",
                      project_slug="P-test")
    _write_audit_line(f2, event_id="mid", ts="2026-05-23T09:00:00Z",
                      actor="agent:a@0.1", action="agent_run.completion",
                      project_slug="P-test")
    _write_audit_line(f1, event_id="new", ts="2026-05-22T23:00:00Z",
                      actor="agent:a@0.1", action="agent_run.start",
                      project_slug="P-test")

    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    timestamps = [e["ts"] for e in ctx["events"]]
    assert timestamps == sorted(timestamps, reverse=True), \
        f"events not sorted desc by ts: {timestamps}"
    assert ctx["events"][0]["event_id"] == "mid"  # 2026-05-23 newest


def test_audit_action_color_map(tmp_path):
    """action -> color mapping: completion=green, error=red, human.gate=purple."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-24" / "audit-events.jsonl"
    _write_audit_line(f, event_id="c1", ts="2026-05-24T10:00:00Z",
                      actor="agent:x@0.1", action="agent_run.completion",
                      project_slug="P-test")
    _write_audit_line(f, event_id="c2", ts="2026-05-24T11:00:00Z",
                      actor="agent:x@0.1", action="agent_run.error",
                      project_slug="P-test")
    _write_audit_line(f, event_id="c3", ts="2026-05-24T12:00:00Z",
                      actor="human:analista", action="human.gate_decision",
                      project_slug="P-test")
    _write_audit_line(f, event_id="c4", ts="2026-05-24T13:00:00Z",
                      actor="agent:x@0.1", action="agent_run.start",
                      project_slug="P-test")

    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    by_id = {e["event_id"]: e for e in ctx["events"]}
    # completion -> green-ish (not red, not gray)
    completion_cor = by_id["c1"]["color"].lower()
    assert completion_cor != "#c00000"
    assert completion_cor != "#9ca3af"
    # error -> DELP red
    assert by_id["c2"]["color"].lower() == "#c00000"
    # human.gate_decision -> purple (not red, not green)
    gate_cor = by_id["c3"]["color"].lower()
    assert gate_cor != "#c00000"
    assert gate_cor != completion_cor
    # start -> some non-red color
    start_cor = by_id["c4"]["color"].lower()
    assert start_cor != "#c00000"


def test_audit_skips_malformed_jsonl_lines(tmp_path):
    """Malformed JSON lines and blanks are skipped, valid lines still parsed."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-24" / "audit-events.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(
        '{"event_id":"ok1","ts":"2026-05-24T10:00:00Z","actor":"agent:x@0.1","action":"agent_run.start","project_slug":"P-test"}\n'
        "this is not json\n"
        "\n"
        '{"event_id":"ok2","ts":"2026-05-24T11:00:00Z","actor":"agent:x@0.1","action":"agent_run.completion","project_slug":"P-test"}\n',
        encoding="utf-8",
    )
    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    assert ctx["filtered_count"] == 2
    ids = {e["event_id"] for e in ctx["events"]}
    assert ids == {"ok1", "ok2"}


def test_audit_limits_to_50_with_filtered_count(tmp_path):
    """When > 50 events for project, all events go to DOM (for toggle), but
    shown_count caps at 50. The template/JS controls actual visibility."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-24" / "audit-events.jsonl"
    for i in range(75):
        # ts increases with i so sort-desc puts the newest (i=74) at position 0
        _write_audit_line(
            f,
            event_id=f"e{i:03d}",
            ts=f"2026-05-24T{i // 60:02d}:{i % 60:02d}:00Z",
            actor="agent:x@0.1",
            action="agent_run.start",
            project_slug="P-test",
        )
    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    assert ctx["filtered_count"] == 75
    assert ctx["shown_count"] == 50
    # All 75 events are emitted into the DOM so the client-side "ver todos"
    # toggle works without a re-render.
    assert len(ctx["events"]) == 75
    # First event is the newest (e074)
    assert ctx["events"][0]["event_id"] == "e074"


def test_audit_payload_hash_truncated(tmp_path):
    """payload_hash_short truncates to 8 chars."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-24" / "audit-events.jsonl"
    _write_audit_line(f, event_id="e1", ts="2026-05-24T10:00:00Z",
                      actor="agent:x@0.1", action="agent_run.start",
                      project_slug="P-test",
                      payload_hash="0123456789abcdef0123456789abcdef")
    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    assert ctx["events"][0]["payload_hash_short"] == "01234567"


def test_audit_no_events_for_project_disables(tmp_path):
    """Dir exists, files exist, but no events match data.slug -> disabled."""
    audit_root = tmp_path / "audit"
    f = audit_root / "2026-05-24" / "audit-events.jsonl"
    _write_audit_line(f, event_id="e1", ts="2026-05-24T10:00:00Z",
                      actor="agent:x@0.1", action="agent_run.start",
                      project_slug="P-other")
    data = _data_with(slug="P-test")
    ctx = audit_trail.render_context(data, audit_root=audit_root)
    assert ctx["disabled"] is True
    assert ctx["events"] == []
    assert ctx["filtered_count"] == 0
    assert ctx.get("razao")


# ==========================================================================
# §0 Resumo Executivo (v0.7.0)
# ==========================================================================

def test_resumo_paragraph_synthesis_complete():
    """SAIPEM-like data: parágrafo cobre proposta+produto+cliente+operador+items+docs."""
    data = _data_with(
        proposal_type="compra", proposal_type_confidence=0.85,
        product_type="subsea", product_type_confidence=0.89,
        cliente_direto="Saipem", cliente_final="Petrobras",
        operador_final="Petrobras - Lapa SW (Bacia de Santos, pre-sal)",
        masterplan_items_total=76, masterplan_secoes={f"s{i}": [] for i in range(11)},
        docs_recebidos=83, docs_total=93,
    )
    ctx = resumo_executivo.render_context(data)
    p = ctx["paragrafo"]
    assert "compra" in p and "85%" in p
    assert "subsea" in p and "89%" in p
    assert "Saipem" in p
    assert "Petrobras" in p  # cliente final
    assert "Lapa SW" in p  # operador
    assert "76 itens" in p
    assert "83 de 93 documentos" in p


def test_resumo_paragraph_skip_cliente_final_when_same():
    """cliente_direto == cliente_final -> não menciona cliente_final no parágrafo."""
    data = _data_with(
        proposal_type="b2b", product_type="vasos",
        cliente_direto="Petrobras", cliente_final="Petrobras",
        docs_total=10,
    )
    p = resumo_executivo.render_context(data)["paragrafo"]
    # Só uma menção a Petrobras (cliente_direto), não duas
    assert p.count("Petrobras") == 1


def test_resumo_paragraph_degrades_when_modo2_missing():
    """masterplan_items_total == 0 -> última frase muda para 'análise ainda não concluída'."""
    data = _data_with(
        proposal_type="compra", product_type="subsea",
        cliente_direto="X", docs_total=50, docs_recebidos=40,
        masterplan_items_total=0, masterplan_secoes={},
    )
    p = resumo_executivo.render_context(data)["paragrafo"]
    assert "MASTERPLAN" not in p or "ainda nao concluida" in p
    assert "40 de 50" in p


def test_resumo_facts_returns_7_for_saipem_like():
    """SAIPEM-like data -> 7 fatos rich populados."""
    data = _data_with(
        proposal_type="compra", proposal_type_confidence=0.85,
        product_type="subsea", product_type_confidence=0.89,
        cliente_direto="Saipem", cliente_final="Petrobras",
        operador_final="Petrobras - Lapa SW (Bacia de Santos, pre-sal)",
        docs_recebidos=83, docs_total=93, docs_criticos=73,
        masterplan_items_total=76, alertas_p1=[1]*5,
        data_analise="2026-05-25",
    )
    fatos = resumo_executivo.render_context(data)["fatos"]
    assert len(fatos) == 7
    labels = [f["label"] for f in fatos]
    assert "Cliente direto" in labels
    assert "Cliente final" in labels
    assert "Operador / local" in labels
    assert "Proposta" in labels
    assert "Produto" in labels
    assert "Documentacao" in labels
    assert "Analise" in labels


def test_resumo_facts_skips_duplicate_cliente():
    """cliente_direto == cliente_final -> fato 'Cliente final' não aparece."""
    data = _data_with(
        cliente_direto="Petrobras", cliente_final="Petrobras",
        proposal_type="b2b", product_type="vasos",
        docs_total=5, masterplan_items_total=10,
    )
    fatos = resumo_executivo.render_context(data)["fatos"]
    labels = [f["label"] for f in fatos]
    assert "Cliente final" not in labels


def test_resumo_facts_skips_zero_docs():
    """docs_total == 0 -> fato 'Documentacao' omitido."""
    data = _data_with(
        cliente_direto="X", proposal_type="compra", product_type="subsea",
        docs_total=0, masterplan_items_total=0,
    )
    fatos = resumo_executivo.render_context(data)["fatos"]
    labels = [f["label"] for f in fatos]
    assert "Documentacao" not in labels


def test_resumo_placeholder_when_data_insufficient():
    """Sem cliente, sem product_type, sem docs -> is_placeholder == True."""
    data = _data_with(
        cliente_direto="", cliente_final="", product_type="",
        proposal_type="", docs_total=0, masterplan_items_total=0,
    )
    ctx = resumo_executivo.render_context(data)
    assert ctx["is_placeholder"] is True
    assert ctx["fatos"] == []
    assert "sera gerado apos" in ctx["paragrafo"].lower() or "aguardando" in ctx["paragrafo"].lower()


# ==========================================================================
# §3.5 Ficha Tecnica (v0.7.0)
# ==========================================================================

def _saipem_masterplan_items_for_ficha():
    """Helper: minimo viavel de items que cobre os 12 IDs curados subsea."""
    return [
        {"id": "m2.tech.2.1", "state": "CONFIRMADO", "label": "Equipamento?",
         "value": "FLETs e ILTs", "source": {"doc": "TP-0184.pdf", "section": "§2"}},
        {"id": "m2.tech.1.3", "state": "CONFIRMADO", "label": "Ambiente?",
         "value": "Offshore subsea", "source": None},
        {"id": "m2.tech.3.1", "state": "CONFIRMADO", "label": "Normas?",
         "value": "API 17D, DNV", "source": None},
        {"id": "m2.tech.3.3", "state": "PREMISSA", "label": "Pressao?",
         "value": "5000 PSI",
         "assumption_basis": "Premissa DELP padrao subsea profundidade > 1500m",
         "source": None},
        {"id": "m2.tech.3.5", "state": "CONFIRMADO", "label": "Homologacao?",
         "value": "ASME U-Stamp + DNV-OS-F101", "source": None},
        {"id": "m2.subsea.4.1", "state": "CONFIRMADO", "label": "Material?",
         "value": "Duplex 22Cr", "source": None},
        {"id": "m2.subsea.4.4", "state": "CONFIRMADO", "label": "Sour?",
         "value": "Sim, NACE MR0175", "source": None},
        {"id": "m2.subsea.4.5", "state": "NAO_APLICAVEL", "label": "Cladding?",
         "value": "", "source": None},
        {"id": "m2.subsea.5.1", "state": "CONFIRMADO", "label": "Soldagem?",
         "value": "GTAW + SMAW", "source": None},
        {"id": "m2.subsea.6.1", "state": "CONFIRMADO", "label": "Hidro?",
         "value": "1.5x design pressure", "source": None},
        {"id": "m2.subsea.6.3", "state": "CONFIRMADO", "label": "FAT?",
         "value": "FAT obrigatorio com presenca cliente", "source": None},
        {"id": "m2.subsea.7.3", "state": "NAO_IDENTIFICADO", "label": "Ambiente paint?",
         "value": "",
         "proposed_action": "Solicitar especificacao C5-M ou submerso ISO 12944", "source": None},
    ]


def test_ficha_resolves_subsea_curation():
    """product_type=subsea -> 12 IDs curados resolvidos (algum state)."""
    data = _data_with(
        product_type="subsea",
        masterplan_items=_saipem_masterplan_items_for_ficha(),
    )
    ctx = ficha_tecnica.render_context(data)
    assert ctx["curation_pending"] is False
    assert ctx["total_curated"] == 12
    assert ctx["total_rendered"] == 12  # todos os 12 IDs estao no mock
    assert len(ctx["cards"]) == 12


def test_ficha_returns_placeholder_for_vasos():
    """product_type=vasos -> curation_pending=True, cards vazios."""
    data = _data_with(product_type="vasos", masterplan_items=[])
    ctx = ficha_tecnica.render_context(data)
    assert ctx["curation_pending"] is True
    assert ctx["cards"] == []
    assert ctx["total_curated"] == 0
    assert ctx["total_rendered"] == 0


def test_ficha_shows_missing_card_when_id_not_in_masterplan():
    """Curated ID que nao esta no masterplan -> 1 card state=MISSING (nao silencia)."""
    data = _data_with(
        product_type="subsea",
        masterplan_items=[
            # Só 1 dos 12 IDs curados; os outros 11 viram MISSING
            {"id": "m2.tech.2.1", "state": "CONFIRMADO",
             "label": "Equipamento?", "value": "FLETs"},
        ],
    )
    ctx = ficha_tecnica.render_context(data)
    assert len(ctx["cards"]) == 12  # ainda monta 12 cards (com MISSING para os 11)
    missing_cards = [c for c in ctx["cards"] if c["state"] == "MISSING"]
    assert len(missing_cards) == 11
    assert ctx["total_rendered"] == 1  # só o 1 que existe conta como "rendered real"


def test_ficha_renders_premissa_with_assumption_basis():
    """Item PREMISSA -> value inclui assumption_basis no final."""
    data = _data_with(
        product_type="subsea",
        masterplan_items=_saipem_masterplan_items_for_ficha(),
    )
    ctx = ficha_tecnica.render_context(data)
    pressao_card = next(c for c in ctx["cards"] if c["id"] == "m2.tech.3.3")
    assert pressao_card["state"] == "PREMISSA"
    assert "5000 PSI" in pressao_card["value"]
    assert "Premissa assumida:" in pressao_card["value"]
    assert "padrao subsea" in pressao_card["value"]


def test_ficha_renders_nao_identificado_with_proposed_action():
    """Item NAO_IDENTIFICADO -> value cita proposed_action, com warn emoji."""
    data = _data_with(
        product_type="subsea",
        masterplan_items=_saipem_masterplan_items_for_ficha(),
    )
    ctx = ficha_tecnica.render_context(data)
    paint_card = next(c for c in ctx["cards"] if c["id"] == "m2.subsea.7.3")
    assert paint_card["state"] == "NAO_IDENTIFICADO"
    assert "⚠" in paint_card["value"]
    assert "C5-M" in paint_card["value"] or "ISO 12944" in paint_card["value"]
    assert "Acao proposta:" in paint_card["value"]


def test_ficha_renders_nao_aplicavel_label():
    """Item NAO_APLICAVEL -> value = 'Nao aplicavel a este escopo.'"""
    data = _data_with(
        product_type="subsea",
        masterplan_items=_saipem_masterplan_items_for_ficha(),
    )
    ctx = ficha_tecnica.render_context(data)
    cladding_card = next(c for c in ctx["cards"] if c["id"] == "m2.subsea.4.5")
    assert cladding_card["state"] == "NAO_APLICAVEL"
    assert cladding_card["value"] == "Nao aplicavel a este escopo."


def test_ficha_total_counts_match_curated_len():
    """total_curated == len(curated_ids); total_rendered <= total_curated."""
    data = _data_with(
        product_type="subsea",
        masterplan_items=_saipem_masterplan_items_for_ficha(),
    )
    ctx = ficha_tecnica.render_context(data)
    assert ctx["total_curated"] == 12
    assert ctx["total_rendered"] <= ctx["total_curated"]
    assert ctx["total_rendered"] == 12  # com mock completo
