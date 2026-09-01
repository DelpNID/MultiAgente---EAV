# scripts/html_sections/lacunas_m1_m2.py
"""§4.4 Sankey — lacunas Modo 1 → status pós-Modo 2.

Lê duas fontes ProjectData:
- `lacunas_criticas`         (do Modo 1): lista de gaps documentais críticos
- `modo2_lacunas_modo1_status` (do Modo 2): mapping de cada lacuna_id para
  {status_pos_modo2, razao, followup_flag}

Produz um grafo D3 sankey com 2 colunas:
- Sources (esquerda): N nós, um por lacuna do Modo 1 (label = tipo_documento)
- Sinks   (direita) : 3 nós fixos — RESOLVIDA / IMPACTO_REDUZIDO / AINDA_CRITICO

Cada lacuna conecta a exatamente um sink com peso=1 (severidade uniforme em v0.6.0).

Graceful degradation: se não há lacunas OU não há mapping de status pós-Modo 2
(cenário Modo 2 v0.1 antes do schema enriquecido), retorna disabled=True +
razão para o template renderizar um placeholder explicativo — NÃO esconde.

Contrato com `partials/lacunas_m1_m2.html.j2`:
    - disabled       bool         True → renderiza placeholder em vez do svg
    - razao          str          motivo do disabled (vazio se enabled)
    - nodes          list[dict]   N+3 nós: {id, label, kind}
    - links          list[dict]   N links: {source, target, value, lacuna_id, razao, label}
    - status_counts  dict         {RESOLVIDA: int, IMPACTO_REDUZIDO: int, AINDA_CRITICO: int}
    - sankey_data    dict         {nodes, links} pronto para tojson + D3
"""
from __future__ import annotations

from builders._shared import ProjectData


# Canonical status ids (right-column sinks). Manter ordem fixa para
# determinismo de layout (D3 sankey itera nodes por ordem de inserção).
CANONICAL_STATUS_ORDER: list[str] = [
    "RESOLVIDA",
    "IMPACTO_REDUZIDO",
    "AINDA_CRITICO",
]

STATUS_LABELS: dict[str, str] = {
    "RESOLVIDA": "Resolvida",
    "IMPACTO_REDUZIDO": "Impacto reduzido",
    "AINDA_CRITICO": "Ainda crítica",
}

STATUS_COLORS: dict[str, str] = {
    "RESOLVIDA": "#2d6a4f",         # verde
    "IMPACTO_REDUZIDO": "#f59e0b",  # âmbar
    "AINDA_CRITICO": "#C00000",     # DELP red
}


def _normalize_status(raw: str) -> str:
    """Normaliza qualquer variação textual para uma das 3 chaves canônicas.

    Aceita: 'resolvida'/'RESOLVIDA', 'impacto_reduzido'/'IMPACTO REDUZIDO'/
    'IMPACTO_REDUZIDO'/'impacto reduzido', 'ainda_critico'/'AINDA CRÍTICO'/'AINDA_CRITICO'.
    Strings desconhecidas → AINDA_CRITICO (fail-safe: pior caso visível para o analista).
    """
    if not raw:
        return "AINDA_CRITICO"
    s = str(raw).strip().upper().replace(" ", "_")
    # remove acentos básicos que podem aparecer (ainda_crítico -> AINDA_CRITICO)
    s = (s.replace("Á", "A").replace("É", "E").replace("Í", "I")
           .replace("Ó", "O").replace("Ú", "U").replace("Ç", "C"))
    if s in CANONICAL_STATUS_ORDER:
        return s
    # Aliases tolerantes
    alias_map = {
        "RESOLVIDO": "RESOLVIDA",
        "REDUZIDO": "IMPACTO_REDUZIDO",
        "IMPACTO_REDUZIDA": "IMPACTO_REDUZIDO",
        "CRITICO": "AINDA_CRITICO",
        "CRITICA": "AINDA_CRITICO",
        "AINDA_CRITICA": "AINDA_CRITICO",
    }
    return alias_map.get(s, "AINDA_CRITICO")


def _short_label(text: str, limit: int = 60) -> str:
    """Trunca labels longos para a coluna esquerda do sankey caber sem overflow."""
    text = str(text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _build_disabled(razao: str) -> dict:
    """Shape mínima quando não há dados suficientes — mantém chaves para o template."""
    return {
        "disabled": True,
        "razao": razao,
        "nodes": [],
        "links": [],
        "status_counts": {k: 0 for k in CANONICAL_STATUS_ORDER},
        "sankey_data": {"nodes": [], "links": []},
    }


def render_context(data: ProjectData) -> dict:
    """Constrói context para `partials/lacunas_m1_m2.html.j2`. Função pura."""
    lacunas = list(getattr(data, "lacunas_criticas", []) or [])
    status_list = list(getattr(data, "modo2_lacunas_modo1_status", []) or [])

    if not lacunas:
        return _build_disabled(
            "Sem lacunas críticas identificadas no Modo 1 — Sankey não aplicável."
        )
    if not status_list:
        return _build_disabled(
            "Modo 2 não produziu mapeamento de status pós-análise para as "
            "lacunas críticas do Modo 1. Disponível a partir do schema "
            "state.modo2.v0.2 — re-rodar Modo 2 v0.2.0 para popular esta seção."
        )

    # Index mapping lacuna_id -> status dict
    status_by_id: dict[str, dict] = {}
    for entry in status_list:
        if not isinstance(entry, dict):
            continue
        lid = str(entry.get("lacuna_id", "") or "")
        if lid:
            status_by_id[lid] = entry

    # Build N lacuna nodes (determinismo: ordena por id)
    lacuna_entries: list[dict] = []
    for lac in lacunas:
        if not isinstance(lac, dict):
            continue
        lid = str(lac.get("id", "") or "")
        if not lid:
            continue
        # Label preferido: tipo_documento (curto); fallback id
        raw_label = str(lac.get("tipo_documento", "") or lid)
        lacuna_entries.append({
            "id": lid,
            "raw_label": raw_label,
            "label": _short_label(raw_label),
        })
    lacuna_entries.sort(key=lambda e: e["id"])

    if not lacuna_entries:
        return _build_disabled(
            "Lacunas críticas presentes mas sem id válido — não é possível "
            "mapear para o Sankey."
        )

    # Lacunas SEM correspondente em modo2_lacunas_modo1_status são puladas
    # (defensivo: load_project pode ter parcial mismatch). Sankey só mostra
    # as que têm ambos os lados.
    nodes: list[dict] = []
    links: list[dict] = []
    status_counts = {k: 0 for k in CANONICAL_STATUS_ORDER}

    # Coleta os status efetivos primeiro, ignorando lacunas sem mapping.
    resolved_pairs: list[tuple[dict, dict]] = []
    for lac_entry in lacuna_entries:
        status_entry = status_by_id.get(lac_entry["id"])
        if not status_entry:
            continue
        resolved_pairs.append((lac_entry, status_entry))

    if not resolved_pairs:
        return _build_disabled(
            "Lacunas críticas presentes mas nenhum mapping de status pós-Modo 2 "
            "encontrado (IDs divergentes). Re-rodar Modo 2 v0.2.0."
        )

    # Insertion order: lacunas primeiro (ordem id ascendente), depois os 3 status
    # nodes na ordem canônica. D3-sankey 0.12 preserva insertion order quando
    # nodeSort=null (usado no template).
    for lac_entry, _status_entry in resolved_pairs:
        nodes.append({
            "id": lac_entry["id"],
            "label": lac_entry["label"],
            "raw_label": lac_entry["raw_label"],
            "kind": "lacuna",
        })

    for status_key in CANONICAL_STATUS_ORDER:
        nodes.append({
            "id": status_key,
            "label": STATUS_LABELS[status_key],
            "raw_label": STATUS_LABELS[status_key],
            "kind": "status",
            "color": STATUS_COLORS[status_key],
        })

    for lac_entry, status_entry in resolved_pairs:
        status_key = _normalize_status(status_entry.get("status_pos_modo2", ""))
        status_counts[status_key] += 1
        razao = str(status_entry.get("razao", "") or "")
        followup = str(status_entry.get("followup_flag", "") or "")
        links.append({
            "source": lac_entry["id"],
            "target": status_key,
            "value": 1,
            "lacuna_id": lac_entry["id"],
            "lacuna_label": lac_entry["label"],
            "razao": razao[:500],
            "followup_flag": followup,
        })

    sankey_data = {"nodes": nodes, "links": links}

    return {
        "disabled": False,
        "razao": "",
        "nodes": nodes,
        "links": links,
        "status_counts": status_counts,
        "sankey_data": sankey_data,
        # Color map exposto para o template (badges + svg)
        "status_colors": STATUS_COLORS,
        "status_labels": STATUS_LABELS,
        "status_order": CANONICAL_STATUS_ORDER,
        "total_lacunas": len(lacuna_entries),
        "total_mapped": len(resolved_pairs),
    }


def required_assets() -> set[str]:
    """D3 + d3-sankey já estão inlined no <head> via VendorInliner."""
    return set()
