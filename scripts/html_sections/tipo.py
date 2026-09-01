# scripts/html_sections/tipo.py
"""§2 Tipo de proposta — duas cards (Tipo proposta | Tipo produto).

Cada card mostra:
- nome do tipo detectado (proposal_type / product_type)
- confidence formatada como percentual (campo armazenado como 0-1)
- ate 5 "sinais usados" — extraidos de proposal_type_signals / product_type_signals
  (estruturas dict com {signal, peso, source}; tolera entradas string legadas)
"""
from __future__ import annotations

from builders._shared import ProjectData, format_signal_line

# Quantidade maxima de sinais exibidos por card. SAIPEM tem ~11 por dimensao —
# manter a UI focada nos pesos mais altos. (Sinais ja vem ordenados por peso
# descendente do agente proposal-type-detector.)
MAX_SIGNALS = 5


def _fmt_confidence(value: float) -> str:
    """Confidence eh armazenado como float 0-1; renderizar como '85%'.

    Defensive: aceita None / strings; clamp a 0..1; arredonda pra int."""
    try:
        v = float(value or 0.0)
    except (TypeError, ValueError):
        v = 0.0
    v = max(0.0, min(1.0, v))
    return f"{v * 100:.0f}%"


def _build_card(tipo_value: str, confidence: float, signals: list) -> dict:
    """Cria o dict de uma das 2 cards (proposta ou produto)."""
    sinais_fmt: list[str] = []
    for s in (signals or [])[:MAX_SIGNALS]:
        line = format_signal_line(s)
        if line:
            sinais_fmt.append(line)
    return {
        "tipo": str(tipo_value or "—"),
        "confidence": _fmt_confidence(confidence),
        "sinais": sinais_fmt,
    }


def render_context(data: ProjectData) -> dict:
    """Retorna o context dict para `partials/tipo.html.j2`. Funcao pura.

    Mapeamento ProjectData -> shape:
      data.proposal_type / _confidence / _signals -> ctx.proposta
      data.product_type  / _confidence / _signals -> ctx.produto
    """
    return {
        "proposta": _build_card(
            getattr(data, "proposal_type", "") or "",
            getattr(data, "proposal_type_confidence", 0.0) or 0.0,
            getattr(data, "proposal_type_signals", []) or [],
        ),
        "produto": _build_card(
            getattr(data, "product_type", "") or "",
            getattr(data, "product_type_confidence", 0.0) or 0.0,
            getattr(data, "product_type_signals", []) or [],
        ),
    }


def required_assets() -> set[str]:
    """Sem dependencia de vendor assets para esta secao (pure HTML/CSS)."""
    return set()
