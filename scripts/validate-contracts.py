#!/usr/bin/env python
"""
validate-contracts.py — v0.4.0 contract validator

Valida outputs state.json dos Modos 1+2+3 contra schemas JSON formais em
eav-piloto/schemas/state.modo*.v0.2.schema.json.

Roda APOS Modo 1+2+3 e ANTES do generate-entregaveis.py (modo4-entregaveis-full agent
invoca este script no audit gate).

Comportamento:
- v0.2 schema strict: campos required ausentes -> ERROR + exit 2
- v0.1 tolerance: campos v0.2-only ausentes -> WARN (nao bloqueia)
- JSON malformado -> ERROR + exit 2

Uso:
    python validate-contracts.py --project-dir <path>

Dependencia: jsonschema (pip install jsonschema). Fallback nativo se ausente.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Optional: usar jsonschema se instalado; senao fallback estrutural
try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


SCRIPT_DIR = Path(__file__).resolve().parent
BUNDLE_ROOT = SCRIPT_DIR.parent
SCHEMAS_DIR = BUNDLE_ROOT / "schemas"


def load_schema(modo: int) -> dict:
    """Carrega schema JSON para o Modo N (v0.2)."""
    schema_path = SCHEMAS_DIR / f"state.modo{modo}.v0.2.schema.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema nao encontrado: {schema_path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def load_state(project_dir: Path, modo: int) -> tuple[dict | None, str]:
    """Carrega state.json. Retorna (data, schema_version). Se schema='', invalido."""
    state_path = project_dir / "analises" / f"modo{modo}" / "state.json"
    if not state_path.exists():
        return None, ""
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        schema_v = data.get("schema", "")
        return data, schema_v
    except json.JSONDecodeError as e:
        print(f"[ERROR] state.modo{modo}.json malformado: {e}")
        return None, ""


def check_required_recursive(data: Any, schema: dict, path: str = "") -> list[str]:
    """Fallback estrutural: checa apenas required fields recursivamente."""
    errors = []
    if not isinstance(data, dict) or not isinstance(schema, dict):
        return errors
    required = schema.get("required", [])
    properties = schema.get("properties", {})
    for field in required:
        if field not in data:
            errors.append(f"{path}.{field} ausente (required)" if path else f"{field} ausente (required)")
    for field, value in data.items():
        if field in properties and isinstance(value, dict):
            sub_schema = properties[field]
            sub_errors = check_required_recursive(value, sub_schema, f"{path}.{field}" if path else field)
            errors.extend(sub_errors)
    return errors


def validate_with_tolerance(data: dict, schema: dict, expected_version: str) -> tuple[list[str], list[str]]:
    """Retorna (errors, warnings)."""
    errors = []
    warnings = []

    if not data:
        errors.append("state.json vazio ou nao parseado")
        return errors, warnings

    actual_version = data.get("schema", "")
    if actual_version != expected_version:
        warnings.append(f"schema='{actual_version}' (esperado '{expected_version}') — modo tolerancia ativado para campos v0.2-only")
        # Strip required v0.2-only fields para v0.1 tolerance
        v02_only_fields_modo1 = ["client_final", "epc"]
        v02_only_fields_modo3 = ["recomendacao_rationale"]
        if "v0.1" in actual_version:
            # tolerate missing v0.2 fields in nested objects
            pass

    # Campos v0.2-only: nao bloquear validacao em dados v0.1
    V02_ONLY_FIELDS = [
        "categorias", "matriz_3x3", "section_id", "recomendacao_rationale",
        "agent_version", "score_medio_invertido_corrigido", "d6_distribuicao",
        "d6_numeric", "d6_label", "default_modo4",
    ]

    def is_v02_only_field(msg: str) -> bool:
        return any(f in msg for f in V02_ONLY_FIELDS)

    def is_schema_version_mismatch(msg: str) -> bool:
        return "schema:" in msg and "was expected" in msg

    if HAS_JSONSCHEMA:
        validator = jsonschema.Draft202012Validator(schema)
        for err in validator.iter_errors(data):
            path_str = ".".join(str(p) for p in err.absolute_path) if err.absolute_path else "<root>"
            msg = f"{path_str}: {err.message}"
            if "v0.1" in actual_version and (is_v02_only_field(msg) or is_schema_version_mismatch(msg)):
                warnings.append(msg)
            else:
                errors.append(msg)
    else:
        struct_errors = check_required_recursive(data, schema)
        for e in struct_errors:
            if "v0.1" in actual_version and is_v02_only_field(e):
                warnings.append(e)
            else:
                errors.append(e)

    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description="Validate state.json contracts (v0.2)")
    ap.add_argument("--project-dir", required=True, help="Path para projetos/<slug>")
    ap.add_argument("--strict", action="store_true", help="Trata warnings como errors")
    args = ap.parse_args()

    project_dir = Path(args.project_dir)
    if not project_dir.exists():
        print(f"[ERROR] project-dir nao existe: {project_dir}")
        sys.exit(2)

    print(f"[INFO] Validando state.json em {project_dir}")
    print(f"[INFO] Schemas em {SCHEMAS_DIR}")
    if not HAS_JSONSCHEMA:
        print("[INFO] jsonschema nao instalado — usando fallback estrutural (required-only). Instale `pip install jsonschema` para validacao completa.")

    total_errors = []
    total_warnings = []

    for modo in (1, 2, 3):
        print(f"\n=== Modo {modo} ===")
        try:
            schema = load_schema(modo)
        except FileNotFoundError as e:
            print(f"[ERROR] {e}")
            total_errors.append(f"Schema Modo {modo} ausente")
            continue

        data, version = load_state(project_dir, modo)
        if data is None:
            print(f"[ERROR] state.modo{modo}.json ausente ou invalido")
            total_errors.append(f"state.modo{modo}.json ausente")
            continue

        expected = f"state.modo{modo}.v0.2"
        errors, warnings = validate_with_tolerance(data, schema, expected)

        print(f"  schema detectado: {version}")
        if not errors and not warnings:
            print(f"  [OK] state.modo{modo}.json valido contra {expected}")
        else:
            for w in warnings:
                print(f"  [WARN] {w}")
            for e in errors:
                print(f"  [ERROR] {e}")

        total_errors.extend([f"modo{modo}: {e}" for e in errors])
        total_warnings.extend([f"modo{modo}: {w}" for w in warnings])

    print(f"\n{'='*60}")
    print(f"RESULTADO")
    print(f"{'='*60}")
    print(f"Errors:   {len(total_errors)}")
    print(f"Warnings: {len(total_warnings)}")

    if args.strict and total_warnings:
        print("[STRICT MODE] Warnings tratados como errors — bloqueando")
        sys.exit(2)

    if total_errors:
        print("[FAIL] Contract violations detectadas — bloqueando Modo 4")
        sys.exit(2)

    print("[PASS] Contracts validados — Modo 4 pode prosseguir")
    sys.exit(0)


if __name__ == "__main__":
    main()
