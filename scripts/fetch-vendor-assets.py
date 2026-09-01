#!/usr/bin/env python3
"""Fetch vendor assets (Chart.js + Mermaid + D3 + Inter fonts) for HTML builder.

Usage:
  python scripts/fetch-vendor-assets.py                  # baixa se ausente, valida SHA
  python scripts/fetch-vendor-assets.py --force          # re-baixa sempre
  python scripts/fetch-vendor-assets.py --update-manifest  # baixa + preenche MANIFEST
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

VENDOR_DIR = Path(__file__).resolve().parent / "assets" / "vendor"
FONTS_DIR = VENDOR_DIR / "fonts"
MANIFEST_PATH = VENDOR_DIR / "MANIFEST.json"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def target_for(asset_name: str) -> Path:
    return FONTS_DIR / asset_name if asset_name.startswith("inter-") else VENDOR_DIR / asset_name


def download(url: str) -> bytes:
    print(f"  download: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "eav-piloto-fetch-vendor/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--update-manifest", action="store_true")
    args = parser.parse_args()

    if not MANIFEST_PATH.exists():
        sys.exit(f"ERROR: {MANIFEST_PATH} nao existe. Commit MANIFEST template antes.")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assets = manifest["assets"]
    manifest_dirty = False

    for asset_name, meta in assets.items():
        target = target_for(asset_name)
        expected_sha = meta.get("sha256")

        # Path 1: file exists and not --force
        if target.exists() and not args.force:
            actual_sha = sha256_bytes(target.read_bytes())
            if expected_sha is None:
                if args.update_manifest:
                    meta["sha256"] = actual_sha
                    meta["size_bytes"] = target.stat().st_size
                    manifest_dirty = True
                    print(f"[fill-manifest] {asset_name}: sha={actual_sha[:12]}...")
                else:
                    print(f"[exists, sha null in manifest] {asset_name} - rode --update-manifest")
            elif actual_sha != expected_sha:
                sys.exit(f"ERROR: {asset_name} local SHA nao bate com MANIFEST.\n"
                         f"  expected: {expected_sha}\n  actual:   {actual_sha}")
            else:
                print(f"[skip-ok] {asset_name} (SHA OK)")
            continue

        # Path 2: download
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = download(meta["source_url"])
        except Exception as e:
            sys.exit(f"ERROR: download failed for {asset_name} from {meta['source_url']}: {e}")
        actual_sha = sha256_bytes(data)

        if expected_sha is None or args.update_manifest:
            target.write_bytes(data)
            meta["sha256"] = actual_sha
            meta["size_bytes"] = len(data)
            manifest_dirty = True
            print(f"[downloaded+manifest] {asset_name}: {len(data):,} bytes, sha={actual_sha[:12]}...")
        elif actual_sha != expected_sha:
            sys.exit(f"ERROR: {asset_name} downloaded SHA nao bate com MANIFEST esperado.\n"
                     f"  expected: {expected_sha}\n  downloaded: {actual_sha}\n"
                     f"  Verifique source_url ou rode --update-manifest se versao mudou intencionalmente.")
        else:
            target.write_bytes(data)
            print(f"[downloaded] {asset_name}: SHA OK")

    if manifest_dirty:
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nMANIFEST.json atualizado: {MANIFEST_PATH}")

    print("\nVendor assets prontos.")


if __name__ == "__main__":
    main()
