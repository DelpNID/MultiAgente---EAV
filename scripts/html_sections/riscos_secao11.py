# scripts/html_sections/riscos_secao11.py
"""§4.3 Riscos consolidados — 6 narrativas MASTERPLAN §11.

Lê `ProjectData.modo2_secao_11` (dict achatado vindo de
`state.modo2.secao_11_riscos`):

    {
        "11_1_premissas_adotadas": "8 PREMISSAs explícitas (...)",
        "11_2_dados_indefinidos": "5 NAO_IDENTIFICADOs (...)",
        "11_3_cronograma_realista": "PARCIAL — realista se ...",
        "11_4_risco_alteracao_escopo": "ALTO — 5 premissas frouxas (...)",
        "11_5_contingencia": "Orçamento não declara (...)",
        "11_6_revisoes_tecnicas_posteriores": "PARCIAL — VOR mecanismo (...)",
    }

O schema não carrega `titulo`/`nivel` explícitos; sintetizamos aqui:
- `titulo` deriva da chave: `11_4_risco_alteracao_escopo` → `§11.4 Risco alteracao escopo`
- `nivel` é extraído heuristicamente da narrativa (primeira palavra antes de
  `—` se for um dos rótulos canônicos CRITICO/ALTO/PARCIAL; default INFO)
- `narrativa` é a string crua

Visual no partial: grid 2-col de 6 cards, cada um com border-left tintada
pelo nivel. Graceful degradation: dict vazio → disabled=True com razão.
"""
from __future__ import annotations

import re

from builders._shared import ProjectData


# Ordem canônica dos §11.1..§11.6 — usada quando as chaves vêm fora de ordem
# ou parcialmente preenchidas. Determinístico para que o layout não dance
# entre rebuilds.
CANONICAL_ORDER: tuple[str, ...] = (
    "11_1",
    "11_2",
    "11_3",
    "11_4",
    "11_5",
    "11_6",
)

NIVEL_COLORS: dict[str, str] = {
    "CRITICO": "#C00000",   # DELP red
    "ALTO": "#f59e0b",      # amber/orange
    "PARCIAL": "#fbbf24",   # yellow
    "INFO": "#888",         # neutral (sem nivel detectado)
}

# Padrão pra extrair nivel: token canônico no início, opcionalmente seguido de
# travessão/em-dash. Aceita variações `PARCIAL —`, `ALTO -`, `CRITICO:`.
_NIVEL_PREFIX_RE = re.compile(
    r"^\s*(CRITICO|ALTO|PARCIAL)\b",
    re.IGNORECASE,
)


def _derive_nivel(narrativa: str) -> str:
    """Extrai nivel da narrativa via prefix-match. Default 'INFO' quando ausente."""
    m = _NIVEL_PREFIX_RE.match(narrativa or "")
    if not m:
        return "INFO"
    return m.group(1).upper()


def _derive_titulo(key: str) -> str:
    """Converte chave `11_N_descricao_em_snake` em título humano `§11.N Descricao em snake`.

    Exemplos:
        '11_1_premissas_adotadas' -> '§11.1 Premissas adotadas'
        '11_4_risco_alteracao_escopo' -> '§11.4 Risco alteracao escopo'

    Se a chave não casar com o padrão canônico, retorna a chave bruta entre
    quotes — evita silencioso fallback que escondesse dado lixo.
    """
    parts = key.split("_", 2)
    # Esperamos 3+ partes: ['11', 'N', 'rest_of_label']
    if len(parts) < 3 or parts[0] != "11":
        return f"§11.? {key}"
    try:
        n = int(parts[1])
    except ValueError:
        return f"§11.? {key}"
    desc = parts[2].replace("_", " ").strip()
    if desc:
        desc = desc[0].upper() + desc[1:]
    return f"§11.{n} {desc}"


def _sort_key(item_key: str) -> tuple:
    """Ordena chaves §11.N primeiro pelo número, depois lexicograficamente."""
    parts = item_key.split("_", 2)
    if len(parts) >= 2 and parts[0] == "11":
        try:
            return (0, int(parts[1]), item_key)
        except ValueError:
            pass
    return (1, 0, item_key)


def render_context(data: ProjectData) -> dict:
    """Contexto para `partials/riscos_secao11.html.j2`. Pura — sem I/O."""
    secao11 = dict(getattr(data, "modo2_secao_11", {}) or {})
    # Filtra apenas entradas com narrativa não-vazia
    filtered = {k: str(v) for k, v in secao11.items() if str(v or "").strip()}

    if not filtered:
        return {
            "disabled": True,
            "razao": (
                "Modo 2 não produziu narrativas §11 consolidadas. "
                "Disponível a partir do schema state.modo2.v0.2 "
                "(re-rodar Modo 2 v0.2.0+ para popular esta seção)."
            ),
            "narrativas": [],
            "nivel_colors": NIVEL_COLORS,
        }

    sorted_keys = sorted(filtered.keys(), key=_sort_key)
    narrativas: list[dict] = []
    for k in sorted_keys:
        narr = filtered[k]
        nivel = _derive_nivel(narr)
        narrativas.append({
            "key": k,
            "titulo": _derive_titulo(k),
            "narrativa": narr,
            "nivel": nivel,
            "nivel_cor": NIVEL_COLORS.get(nivel, NIVEL_COLORS["INFO"]),
        })

    return {
        "disabled": False,
        "razao": "",
        "narrativas": narrativas,
        "nivel_colors": NIVEL_COLORS,
        "total": len(narrativas),
    }


def required_assets() -> set[str]:
    """Pure HTML/CSS — sem JS externo."""
    return set()
