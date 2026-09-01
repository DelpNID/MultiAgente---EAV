# scripts/html_sections/ficha_tecnica.py
"""Ficha Tecnica do Equipamento (secao 3.5) - cards expansiveis com 12 specs curados.

Renderiza ENTRE Checklist (secao 3) e MASTERPLAN (secao 4). Mostra TODOS os 12 cards
regardless do state (CONFIRMADO / PREMISSA / NAO_IDENTIFICADO / NAO_APLICAVEL / MISSING)
- lacunas sao dado em si.

Curadoria product-aware: subsea populado em v0.7.0; vasos/estruturas mostram
placeholder amigavel ate 1o caso real chegar.
"""
from __future__ import annotations

import sys

from builders._shared import ProjectData


FICHA_TECNICA_IDS_BY_PRODUCT: dict[str, list[str]] = {
    "subsea": [
        "m2.tech.2.1",      # Equipamento fabricado
        "m2.tech.1.3",      # Ambiente (offshore/onshore)
        "m2.tech.3.1",      # Normas e codigos
        "m2.tech.3.3",      # Classe de pressao
        "m2.tech.3.5",      # Homologacao ASME/DNV/cliente
        "m2.subsea.4.1",    # Material principal
        "m2.subsea.4.4",    # Sour service (NACE MR0175)
        "m2.subsea.4.5",    # Cladding / overlay
        "m2.subsea.5.1",    # Processos de soldagem
        "m2.subsea.6.1",    # Teste hidrostatico
        "m2.subsea.6.3",    # FAT
        "m2.subsea.7.3",    # Ambiente offshore C5-M / submerso
    ],
    "vasos": [],        # placeholder em v0.7.0; popular quando 1o caso real chegar
    "estruturas": [],   # placeholder em v0.7.0; popular quando 1o caso real chegar
}

STATE_BADGE_COLORS = {
    "CONFIRMADO":       "#28a745",  # verde
    "PREMISSA":         "#ffc107",  # amarelo
    "NAO_IDENTIFICADO": "#dc3545",  # vermelho
    "NAO_APLICAVEL":    "#6c757d",  # cinza
    "MISSING":          "#6c757d",  # cinza (ID curado ausente do masterplan)
}


def render_context(data: ProjectData) -> dict:
    product = (data.product_type or "subsea").lower()
    curated_ids = FICHA_TECNICA_IDS_BY_PRODUCT.get(product, [])

    if not curated_ids:
        return {
            "product_type": product,
            "curation_pending": True,
            "cards": [],
            "total_curated": 0,
            "total_rendered": 0,
        }

    items_by_id = {it.get("id", ""): it for it in (data.masterplan_items or [])}
    cards = [_card_from_item(cid, items_by_id.get(cid)) for cid in curated_ids]

    total_rendered = sum(1 for c in cards if c["state"] != "MISSING")

    if (data.masterplan_items or []) and total_rendered == 0:
        print(
            f"[WARN] ficha-tecnica: 0/{len(curated_ids)} curated IDs found in "
            f"masterplan_items - schema may have changed; check modo2 prompts",
            file=sys.stderr,
        )

    return {
        "product_type": product,
        "curation_pending": False,
        "cards": cards,
        "total_curated": len(curated_ids),
        "total_rendered": total_rendered,
    }


def required_assets() -> set[str]:
    """Ficha usa <details> nativo + paleta DELP. Sem vendor especifico."""
    return set()


def _card_from_item(item_id: str, item: dict | None) -> dict:
    """Retorna sempre um dict; nunca None. Item ausente do masterplan vira MISSING."""
    if item is None:
        return {
            "id": item_id,
            "label": f"(ID {item_id} nao encontrado no masterplan)",
            "state": "MISSING",
            "badge_color": STATE_BADGE_COLORS["MISSING"],
            "value": "Item curado para Ficha Tecnica nao foi encontrado no state.modo2. "
                     "IDs do schema modo2 podem ter mudado.",
            "source": None,
        }

    state = (item.get("state") or "NAO_IDENTIFICADO").upper()
    badge = STATE_BADGE_COLORS.get(state, STATE_BADGE_COLORS["MISSING"])

    if state == "CONFIRMADO":
        value = item.get("value", "") or ""
    elif state == "PREMISSA":
        value = item.get("value", "") or ""
        basis = item.get("assumption_basis") or ""
        if basis:
            value += f"\n\nPremissa assumida: {basis}"
    elif state == "NAO_IDENTIFICADO":
        action = item.get("proposed_action") or ""
        value = (
            f"⚠ Nao identificado nos documentos analisados.\n\nAcao proposta: {action}"
            if action
            else "⚠ Nao identificado nos documentos analisados. Solicitar ao cliente."
        )
    elif state == "NAO_APLICAVEL":
        value = "Nao aplicavel a este escopo."
    else:
        value = item.get("value", "") or ""

    return {
        "id": item_id,
        "label": item.get("label", "") or item_id,
        "state": state,
        "badge_color": badge,
        "value": value,
        "source": item.get("source"),
    }
