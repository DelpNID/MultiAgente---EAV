# scripts/html_sections/audit_trail.py
"""§9 Audit trail — vertical timeline of audit_events filtered by project_slug.

I/O dependency (unique to this section):
    This is the only `html_sections/*.py` module that touches the filesystem.
    It walks `outputs/audit/<YYYY-MM-DD>/audit-events.jsonl` files relative to
    the bundle root and reads/parses each line. All other sections are pure
    functions of `ProjectData`.

    The contract therefore extends `render_context(data, audit_root=...)`:
    when `audit_root` is None, we resolve it to
    `<bundle_root>/outputs/audit/` using `__file__`. Tests should always
    pass an explicit `audit_root` to stay deterministic.

Source of truth: `outputs/audit/<YYYY-MM-DD>/audit-events.jsonl`. Each line is
a JSON object with at minimum:

    {"event_id": "<uuid>",
     "ts": "YYYY-MM-DDTHH:MM:SSZ",
     "actor": "agent:<name>@<version>" | "human:<role>" | "system:<...>",
     "action": "agent_run.start" | "agent_run.completion" | "human.gate_decision" | ...,
     "project_slug": "...",
     "payload_hash": "..." (optional)}

Filtering rules:
    - Only events with `project_slug == data.slug` are kept
    - Sorted by `ts` descending (newest first)
    - DOM emits ALL events filtered (so the UI toggle can flip between
      "últimos 50" and "ver todos"); `shown_count` indicates the default
      visible portion (top 50)

Action color map (DELP palette):
    - agent_run.start         #3b82f6   blue
    - agent_run.completion    #2d6a4f   green
    - agent_run.error         #C00000   DELP red
    - human.gate_decision     #7c3aed   purple
    - dep_install             #9ca3af   gray (fallback)
    - workflow.start          #1d4ed8   info blue
    - agent_run.skipped       #9ca3af   gray (fallback)
    - other / unknown         #9ca3af   gray

Contrato com o template (partials/audit_trail.html.j2):
    - events            list[dict]   each enriched event for the timeline
    - filtered_count    int          total events for this project (across all jsonl)
    - shown_count       int          how many of `events` are visible by default (<= 50)
    - default_visible   int          50 (UI threshold for "ver todos" toggle)
    - disabled          bool         True iff dir absent or no events for project
    - razao             str          non-empty placeholder explanation when disabled
    - action_types      list[str]    distinct actions present (for filter dropdown)
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from builders._shared import ProjectData


# Default ceiling for the "últimos 50" visible toggle.
DEFAULT_VISIBLE = 50

# action -> color. Anything not listed falls through to ACTION_FALLBACK.
ACTION_COLORS: dict[str, str] = {
    "agent_run.start":      "#3b82f6",  # blue
    "agent_run.completion": "#2d6a4f",  # green
    "agent_run.error":      "#C00000",  # DELP red
    "human.gate_decision":  "#7c3aed",  # purple
    "dep_install":          "#9ca3af",  # gray
    "workflow.start":       "#1d4ed8",  # info blue
    "workflow.completion":  "#2d6a4f",  # green
    "agent_run.skipped":    "#9ca3af",  # gray
}
ACTION_FALLBACK = "#9ca3af"


def _format_ts(ts: str) -> str:
    """Format an ISO-8601 UTC timestamp as `dd/mm hh:mm` (PT-BR short form).

    Tolerates the trailing "Z" suffix used in the audit jsonl. On any parse
    error returns the original string unchanged (defensive — we never want
    a malformed ts to break the timeline render).
    """
    if not ts or not isinstance(ts, str):
        return ""
    raw = ts.strip()
    # Accept `2026-05-22T19:50:00Z` and `2026-05-22T19:50:00+00:00`
    candidate = raw[:-1] if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(candidate)
    except ValueError:
        return raw
    return dt.strftime("%d/%m %H:%M")


def _iter_audit_lines(audit_root: Path):
    """Yields one (event_dict | None, raw_line) per line across all jsonl files.

    Globs `<audit_root>/*/audit-events.jsonl` sorted by directory name (which
    is `YYYY-MM-DD`, so lexical sort == chronological). Files that fail to
    read are silently skipped (audit trail is best-effort).
    """
    for jsonl_file in sorted(audit_root.glob("*/audit-events.jsonl")):
        try:
            content = jsonl_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                # Malformed line — skip without aborting the rest of the file
                continue


def render_context(data: ProjectData, audit_root: Path | None = None) -> dict:
    """Build context for `partials/audit_trail.html.j2`.

    NOT a pure function (reads from filesystem). See module docstring for
    the I/O contract.

    Args:
        data: ProjectData (only `data.slug` is consulted)
        audit_root: optional override of the audit directory. When None,
            resolves to `<bundle_root>/outputs/audit/`. Tests should always
            pass this explicitly to avoid coupling to repo state.

    Returns:
        dict matching the contract in the module docstring.
    """
    if audit_root is None:
        # __file__ = <bundle_root>/scripts/html_sections/audit_trail.py
        # parent.parent.parent = <bundle_root>
        audit_root = Path(__file__).resolve().parent.parent.parent / "outputs" / "audit"

    if not audit_root.exists():
        return {
            "events": [],
            "filtered_count": 0,
            "shown_count": 0,
            "default_visible": DEFAULT_VISIBLE,
            "disabled": True,
            "razao": "Diretório outputs/audit/ ausente — nenhum audit event registrado.",
            "action_types": [],
        }

    slug = getattr(data, "slug", "") or ""
    events: list[dict] = []
    for ev in _iter_audit_lines(audit_root):
        if not isinstance(ev, dict):
            continue
        if ev.get("project_slug") != slug:
            continue
        events.append(ev)

    # Newest first
    events.sort(key=lambda e: e.get("ts", ""), reverse=True)

    if not events:
        return {
            "events": [],
            "filtered_count": 0,
            "shown_count": 0,
            "default_visible": DEFAULT_VISIBLE,
            "disabled": True,
            "razao": f"Sem audit events para o projeto {slug}.",
            "action_types": [],
        }

    # Enrich every event (full list goes to DOM so the toggle is purely
    # client-side; shown_count is the default-visible threshold).
    enriched: list[dict] = []
    for ev in events:
        action = str(ev.get("action", "") or "")
        payload_hash = str(ev.get("payload_hash", "") or "")
        enriched.append({
            "event_id": str(ev.get("event_id", "") or ""),
            "ts": str(ev.get("ts", "") or ""),
            "ts_short": _format_ts(str(ev.get("ts", "") or "")),
            "actor": str(ev.get("actor", "") or ""),
            "action": action,
            "color": ACTION_COLORS.get(action, ACTION_FALLBACK),
            "project_slug": str(ev.get("project_slug", "") or ""),
            "payload_hash": payload_hash,
            "payload_hash_short": payload_hash[:8],
        })

    shown_count = min(len(enriched), DEFAULT_VISIBLE)
    # Derive action_types from the FULL filtered set so the dropdown is
    # stable regardless of the visible window.
    action_types = sorted({e["action"] for e in enriched if e["action"]})

    return {
        "events": enriched,
        "filtered_count": len(enriched),
        "shown_count": shown_count,
        "default_visible": DEFAULT_VISIBLE,
        "disabled": False,
        "razao": "",
        "action_types": action_types,
    }


def required_assets() -> set[str]:
    """No vendor JS — pure HTML/CSS + inline filter script."""
    return set()
