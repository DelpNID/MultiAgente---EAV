"""Integration: HTMLBuilder com dados reais do SAIPEM gera HTML valido com 14 secoes.

Esses testes complementam o suite de unit tests de html_sections/ — aqui validamos
que o builder integrado produz um documento self-contained, parseavel como HTML5,
com vendor inline e size em range realista (~4.6 MB com Mermaid full).
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from builders.html_builder import HTMLBuilder  # noqa: E402
from builders._shared import load_project  # noqa: E402

VENDOR_DIR = ROOT / "scripts" / "assets" / "vendor"


# Note: saipem_project_dir fixture comes from tests/conftest.py (shared).


@pytest.fixture
def built_html(tmp_path, saipem_project_dir):
    data = load_project(saipem_project_dir)
    out = tmp_path / "out.html"
    HTMLBuilder(data, vendor_dir=VENDOR_DIR).build(out)
    return out


def test_html_has_all_16_sections(built_html):
    html = built_html.read_text(encoding="utf-8")
    expected_sections = [
        "resumo-executivo",  # §0 NOVO v0.7.0
        "hero", "tipo", "checklist",
        "ficha-tecnica",     # §3.5 NOVO v0.7.0
        "masterplan-overview", "items",
        "agents-diagram", "secao-11", "sankey", "redteam", "vd002",
        "contingencia", "alertas", "recomendacao", "audit",
    ]
    missing = [s for s in expected_sections if f'id="{s}"' not in html]
    assert not missing, f"missing sections: {missing}"


def test_html_parses_as_valid_html5(built_html):
    """Structural HTML5 validity — tags/attrs/nesting well-formed.

    Does NOT use strict=True because html5lib flags control codepoints
    inside <script> bodies (minified vendor JS contains a handful of
    \\x01/\\x7f/\\x80/\\x85 inside string literals — legal in JS, opaque
    to HTML tokenizer in script-data state, irrelevant to rendering).
    Filters those out and asserts no structural errors remain.
    """
    html5lib = pytest.importorskip("html5lib")
    parser = html5lib.HTMLParser()  # non-strict, accumulates errors
    parser.parse(built_html.read_text(encoding="utf-8"))
    structural_errors = [e for e in parser.errors if e[1] != "invalid-codepoint"]
    assert not structural_errors, (
        f"HTML5 structural errors: {structural_errors[:5]}"
    )


def test_vendor_inlined(built_html):
    html = built_html.read_text(encoding="utf-8")
    # Inter font as base64 woff2
    assert "data:font/woff2;base64," in html, "Inter font nao inlineada"
    # Chart.js body
    assert "Chart.register" in html or "Chart=" in html, "Chart.js body ausente"
    # Mermaid body
    assert "mermaid" in html.lower(), "Mermaid body ausente"


def test_html_size_in_expected_range(built_html):
    """Realistic range: ~4.6 MB with full Mermaid 10.9.0 inlined.
    Originally spec'd [0.5, 3.5] MB but Mermaid alone is 3.3 MB —
    chosen tradeoff: full lib for diagram fidelity over swap to mermaid-mini."""
    size_bytes = built_html.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    assert 0.5 < size_mb < 5.5, f"HTML size {size_mb:.2f} MB fora de [0.5, 5.5]"


def test_html_self_contained(built_html):
    """No external <script src=...> or <link href=cdn...> — everything must be inline."""
    html = built_html.read_text(encoding="utf-8")
    import re
    # Allow data: URIs but not http(s) or // (protocol-relative)
    external_scripts = re.findall(r'<script[^>]+src=["\'](https?:|//)', html)
    external_links = re.findall(r'<link[^>]+href=["\'](https?:|//)', html)
    assert not external_scripts, f"External scripts found: {external_scripts}"
    assert not external_links, f"External links found: {external_links}"


def test_mermaid_source_not_html_escaped(built_html):
    """Regression: Jinja autoescape converted `<br/>` -> `&lt;br/&gt;` and
    `-->` -> `--&gt;` inside the agents-flowchart Mermaid div, breaking the
    Mermaid 10.9.0 parser ("Syntax error in text"). Fixed via `| safe` in
    partials/agents_diagram.html.j2. The unit tests check the raw `mermaid_src`
    string from render_context — they miss the Jinja-escape step. This test
    closes that gap by inspecting the FINAL rendered HTML."""
    import re
    html = built_html.read_text(encoding="utf-8")
    m = re.search(
        r'<div class="mermaid" id="agents-flowchart">(.*?)</div>',
        html,
        re.DOTALL,
    )
    assert m, "agents-flowchart div not found in rendered HTML"
    mermaid_body = m.group(1)
    # The Mermaid source MUST contain unescaped `<br/>` (line breaks in node labels)
    # and unescaped `-->` (edge syntax). Any HTML escape will crash the parser.
    assert "<br/>" in mermaid_body, (
        "Mermaid <br/> got HTML-escaped — Jinja autoescape regression. "
        "Use `{{ ctx.mermaid_src | safe }}` in the template."
    )
    assert "-->" in mermaid_body, (
        "Mermaid edge `-->` got HTML-escaped — Jinja autoescape regression."
    )
    assert "&lt;" not in mermaid_body, (
        "Mermaid body contains &lt; — Jinja autoescape leaked through."
    )
    assert "&gt;" not in mermaid_body, (
        "Mermaid body contains &gt; — Jinja autoescape leaked through."
    )


def test_resumo_paragraph_renders_in_final_html(built_html):
    """Regression: garantir que o parágrafo do Resumo Executivo nao foi
    HTML-escaped pelo Jinja autoescape (mesma classe de bug do Mermaid em v0.6.0).
    O parágrafo eh texto plano, então deve renderizar sem &lt;/&gt; vazando."""
    import re
    html = built_html.read_text(encoding="utf-8")
    m = re.search(
        r'<section id="resumo-executivo"[^>]*>.*?</section>',
        html, re.DOTALL,
    )
    assert m, "resumo-executivo section not found"
    body = m.group(0)
    # SAIPEM tem cliente direto Saipem e operador Petrobras — devem aparecer raw
    assert "Saipem" in body or "Petrobras" in body, \
        "Resumo body parece vazio ou parágrafo não renderizou"
    # Confidence pcts: confidence aparece como número + '%'
    assert "%" in body, "Confidence percentual ausente do parágrafo"


def test_ficha_details_summary_pattern_present(built_html):
    """Ficha Técnica usa <details>/<summary> nativo. Espera >= 12 details
    dentro da secao #ficha-tecnica para SAIPEM (subsea)."""
    import re
    html = built_html.read_text(encoding="utf-8")
    m = re.search(
        r'<section id="ficha-tecnica"[^>]*>.*?</section>',
        html, re.DOTALL,
    )
    assert m, "ficha-tecnica section not found"
    body = m.group(0)
    details_count = body.count("<details")
    assert details_count >= 12, (
        f"esperado >=12 <details> em ficha-tecnica, encontrei {details_count}. "
        f"Curadoria pode estar pendente ou todos os IDs viraram MISSING."
    )
    summary_count = body.count("<summary")
    assert summary_count >= 12, f"esperado >=12 <summary>, encontrei {summary_count}"
