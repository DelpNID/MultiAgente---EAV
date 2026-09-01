# tests/test_vendor_inliner.py
"""Tests for VendorInliner in builders._shared.

Note: tests require vendor dir to be populated first (run fetch-vendor-assets.py).
"""
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
VENDOR_DIR = REPO_ROOT / "scripts" / "assets" / "vendor"

from builders._shared import VendorInliner, VendorSHAError, VendorAssetsMissing


def test_inliner_loads_manifest():
    inliner = VendorInliner(VENDOR_DIR)
    assert inliner.manifest_timestamp.startswith("2026-")
    assert "chart.umd.min.js" in inliner.manifest["assets"]


def test_inliner_inline_all_includes_script_and_font():
    inliner = VendorInliner(VENDOR_DIR)
    inlined = inliner.inline_all()
    # Should be > 3 MB (mermaid alone is 3.3 MB); near-empty output would suggest bodies missing
    assert len(inlined) > 3_000_000, f"inline_all output suspiciously small: {len(inlined):,} bytes"
    assert "<script>" in inlined
    # Sanity tokens that prove real library bodies are present, not just comment headers
    assert "Chart.register" in inlined or "Chart=" in inlined, "Chart.js body absent"
    assert "mermaid" in inlined.lower(), "Mermaid body absent"
    # Fonts inlined as base64 data URIs
    assert "@font-face" in inlined
    assert "data:font/woff2;base64," in inlined


def test_inliner_aborts_if_dir_missing(tmp_path):
    nonexistent = tmp_path / "no-such-vendor"
    with pytest.raises(VendorAssetsMissing, match="fetch-vendor-assets.py"):
        VendorInliner(nonexistent)


def test_inliner_aborts_if_sha_mismatch(tmp_path):
    # Mock vendor dir with manifest pointing to wrong SHA
    (tmp_path / "MANIFEST.json").write_text(json.dumps({
        "vendor_version": "test",
        "generated_at": "2026-05-25T00:00:00Z",
        "assets": {
            "chart.umd.min.js": {
                "version": "test",
                "sha256": "deadbeef" * 8,
                "size_bytes": 4,
                "source_url": "https://example.com/ignored"
            }
        }
    }))
    (tmp_path / "chart.umd.min.js").write_bytes(b"fake")
    with pytest.raises(VendorSHAError, match="SHA mismatch"):
        VendorInliner(tmp_path).inline_all()


def test_inliner_aborts_if_sha_missing_in_manifest(tmp_path):
    """Build-time inlining requires SHA pinned. Null/empty SHA in MANIFEST must fail
    explicitly — silently accepting un-pinned assets would defeat the trust model."""
    (tmp_path / "MANIFEST.json").write_text(json.dumps({
        "vendor_version": "test",
        "generated_at": "2026-05-25T00:00:00Z",
        "assets": {
            "chart.umd.min.js": {
                "version": "test",
                "sha256": None,
                "size_bytes": 4,
                "source_url": "https://example.com/ignored"
            }
        }
    }))
    (tmp_path / "chart.umd.min.js").write_bytes(b"any bytes")
    with pytest.raises(VendorSHAError, match="sem SHA no MANIFEST"):
        VendorInliner(tmp_path).inline_all()
