# scripts/html_sections/recomendacao.py
"""§8 Recomendação narrativa + next_steps numerados + assinatura.

Source of truth: `data.recomendacao_geral` (atencao/saudavel/critico),
`recomendacao_justificativa` (parágrafo narrativo, pode ter \\n\\n breaks),
`proximos_passos` (lista de strings já formatadas pelo Modo 3 — note: o
campo no dataclass se chama `proximos_passos`, **não** `next_steps`).

Heading color = mesma lógica do hero:
    - atencao -> ATENÇÃO (#C00000)
    - atencao_alta -> ATENÇÃO ALTA (#7a0000)
    - saudavel -> SAUDÁVEL (#2d6a4f)
    - critico -> CRÍTICO (#7a0000)

Contrato com o template (partials/recomendacao.html.j2):
    - heading         str           label upper-case "ATENÇÃO" etc
    - heading_cor     str (#hex)    cor do heading + bordas
    - recomendacao    str           passa-through canônico ("atencao" etc)
    - justificativa   str           prosa, com \\n\\n preservados
    - paragrafos      list[str]     justificativa split em parágrafos (ready-to-loop)
    - next_steps      list[dict]    each: {idx (1-based), texto}
    - assinatura      dict          {ptc, coord_tecnico, diretoria_eav}
"""
from __future__ import annotations

from builders._shared import ProjectData


# Mesmas chaves canônicas do hero — mantemos espelhadas para garantir
# consistência visual entre Hero (§1) e Recomendação (§8).
RECOMENDACAO_MAP: dict[str, tuple[str, str]] = {
    "atencao":      ("ATENÇÃO",       "#C00000"),
    "atencao_alta": ("ATENÇÃO ALTA",  "#7a0000"),
    "saudavel":     ("SAUDÁVEL",      "#2d6a4f"),
    "critico":      ("CRÍTICO",       "#7a0000"),
}


def _split_paragraphs(text: str) -> list[str]:
    """Split a long justification into paragraphs on \\n\\n boundaries."""
    if not text:
        return []
    raw = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n")]
    return [p for p in raw if p]


def _build_next_steps(raw_steps) -> list[dict]:
    """Convert proximos_passos (list[str]) to numbered dicts (1-based idx)."""
    if not raw_steps:
        return []
    out: list[dict] = []
    for i, step in enumerate(raw_steps, start=1):
        if isinstance(step, str):
            texto = step.strip()
        elif isinstance(step, dict):
            # Legacy dict shape: {label, acao}
            texto = " · ".join(
                str(step.get(k, "")) for k in ("label", "acao") if step.get(k)
            )
        else:
            texto = str(step)
        if texto:
            out.append({"idx": i, "texto": texto})
    return out


def render_context(data: ProjectData) -> dict:
    """Build context for `partials/recomendacao.html.j2`. Pure function — no I/O."""
    key = (getattr(data, "recomendacao_geral", "") or "atencao").lower()
    label, color = RECOMENDACAO_MAP.get(key, ("ATENÇÃO", "#C00000"))

    justificativa = str(getattr(data, "recomendacao_justificativa", "") or "")
    paragrafos = _split_paragraphs(justificativa)

    next_steps = _build_next_steps(getattr(data, "proximos_passos", []) or [])

    analista = str(getattr(data, "analista_ptc", "") or "<a preencher>")
    assinatura = {
        "ptc": f"PTC EAV — {analista}",
        "coord_tecnico": "Coord. Técnico EAV",
        "diretoria_eav": "Diretoria EAV",
    }

    return {
        "recomendacao": key,
        "heading": label,
        "heading_cor": color,
        "justificativa": justificativa,
        "paragrafos": paragrafos,
        "next_steps": next_steps,
        "assinatura": assinatura,
    }


def required_assets() -> set[str]:
    """Pure HTML/CSS, no vendor deps."""
    return set()
