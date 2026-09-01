# scripts/html_sections/resumo_executivo.py
"""Resumo Executivo (secao 0) - sintese deterministica do contexto do projeto.

Renderiza ANTES do Hero. Cumpre funcao de elevator pitch: paragrafo descritivo
+ grade de 7 fatos rich. Skip-aware: fatos com valor vazio nao aparecem (grid contrai).

Sem LLM, sem schema bump. Le exclusivamente ProjectData campos canonicos.
"""
from __future__ import annotations

from builders._shared import ProjectData


def render_context(data: ProjectData) -> dict:
    return {
        "paragrafo": _synthesize_paragraph(data),
        "fatos": _select_facts(data),
        "data_analise": data.data_analise or "",
        "is_placeholder": _is_data_insufficient(data),
    }


def required_assets() -> set[str]:
    """Resumo nao usa vendor especifico - fontes/css ja globais."""
    return set()


def _synthesize_paragraph(data: ProjectData) -> str:
    if _is_data_insufficient(data):
        slug = data.slug or "<sem slug>"
        return (
            f"Resumo executivo sera gerado apos Modo 1+2 concluidos. "
            f"Aguardando dados do projeto em projetos/{slug}/analises/."
        )

    proposal = (data.proposal_type or "").strip() or "—"
    product = (data.product_type or "").strip() or "—"
    pct_p = int(round((data.proposal_type_confidence or 0.0) * 100))
    pct_pd = int(round((data.product_type_confidence or 0.0) * 100))
    cliente_d = data.cliente_direto or "—"
    cliente_f = data.cliente_final or ""
    operador = data.operador_final or ""
    items_total = data.masterplan_items_total or 0
    n_secoes = len(data.masterplan_secoes or {})
    docs_rec = data.docs_recebidos or 0
    docs_tot = data.docs_total or 0

    parts = [
        f"Proposta de {proposal} (confidence {pct_p}%) para fornecimento de "
        f"equipamento {product} (confidence {pct_pd}%) ao cliente direto {cliente_d}"
    ]
    if cliente_f and cliente_f != cliente_d:
        parts[-1] += f", com {cliente_f} como cliente final"
    parts[-1] += "."

    if operador:
        parts.append(f"Operador final: {operador}.")

    if items_total > 0:
        parts.append(
            f"MASTERPLAN identificou {items_total} itens distribuidos em "
            f"{n_secoes} secoes; {docs_rec} de {docs_tot} documentos processados."
        )
    elif docs_tot > 0:
        parts.append(
            f"Documentacao: {docs_rec} de {docs_tot} documentos processados; "
            f"analise MASTERPLAN ainda nao concluida."
        )

    return " ".join(parts)


def _select_facts(data: ProjectData) -> list[dict]:
    if _is_data_insufficient(data):
        return []

    pct_p = int(round((data.proposal_type_confidence or 0.0) * 100))
    pct_pd = int(round((data.product_type_confidence or 0.0) * 100))

    operador_raw = data.operador_final or ""
    operador_short = ""
    if operador_raw:
        first, _, rest = operador_raw.partition(" - ")
        if rest:
            local = rest.split("(", 1)[0].strip()
            operador_short = f"{first} / {local}" if local else first
        else:
            operador_short = first

    candidates = [
        ("Cliente direto", data.cliente_direto or "", bool(data.cliente_direto)),
        ("Cliente final", data.cliente_final or "",
         bool(data.cliente_final) and data.cliente_final != data.cliente_direto),
        ("Operador / local", operador_short, bool(operador_short)),
        ("Proposta",
         f"{data.proposal_type} ({pct_p}%)" if data.proposal_type else "",
         bool(data.proposal_type)),
        ("Produto",
         f"{data.product_type} ({pct_pd}%)" if data.product_type else "",
         bool(data.product_type)),
        ("Documentacao",
         f"{data.docs_recebidos}/{data.docs_total} docs · {data.docs_criticos} criticos"
         if (data.docs_total or 0) > 0 else "",
         (data.docs_total or 0) > 0),
        ("Analise",
         f"{data.masterplan_items_total} itens MASTERPLAN · "
         f"{len(data.alertas_p1 or [])} alertas P1 · analise concluida em {data.data_analise or '—'}"
         if (data.masterplan_items_total or 0) > 0 else "",
         (data.masterplan_items_total or 0) > 0),
    ]

    return [{"label": lbl, "value": val} for lbl, val, keep in candidates if keep]


def _is_data_insufficient(data: ProjectData) -> bool:
    """True quando ProjectData nao tem nem cliente, nem product_type, nem docs.
    Template renderiza mensagem de orientacao em vez de paragrafo + fatos vazios."""
    return (
        not data.cliente_direto
        and not data.product_type
        and (data.docs_total or 0) == 0
    )
