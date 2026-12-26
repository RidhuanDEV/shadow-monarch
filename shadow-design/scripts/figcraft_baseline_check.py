#!/usr/bin/env python3
"""Deterministic offline baseline gate for FigCraft (.figcraft / document.json) files.

Checks the 4 Audience-Ready Baseline structural requirements that can be verified offline:
1. Semantic variables collection with Light/Dark (or >=2) modes and bound nodes.
2. Reusable components (component / component_set) present.
3. Mobile reflow viewport frame(s) present (width 360-430px).
4. Clickable prototype flow(s) with interactions and zero dangling destinations.
Plus optional checks for an exported standalone HTML prototype bundle and default layer names.
"""

from __future__ import annotations

import argparse
from collections import deque
import json
from pathlib import Path
import re
import sys
from typing import Any
import zipfile

DEFAULT_NAME_RE = re.compile(r"^(?:Frame|Rectangle|Ellipse|Text|Group|Line)\s+\d+$")
LIGHT_DARK_RE = re.compile(r"\b(?:light|dark|day|night)\b", re.IGNORECASE)


def _load_document(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"FigCraft file not found: {path}")
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as zf:
            if "document.json" not in zf.namelist():
                raise ValueError(f"ZIP archive does not contain document.json: {path}")
            raw = zf.read("document.json").decode("utf-8")
    else:
        raw = path.read_text(encoding="utf-8")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("nodes"), dict):
        raise ValueError(f"Invalid FigCraft document schema (missing nodes dict): {path}")
    return parsed


def _node_type(node: dict[str, Any]) -> str:
    for key in ("type", "kind"):
        raw = node.get(key)
        if isinstance(raw, str):
            return raw.lower()
        if isinstance(raw, dict) and isinstance(raw.get("type"), str):
            return raw["type"].lower()
    return ""


def _iter_descendants(nodes: dict[str, Any], root_id: str) -> list[tuple[str, dict[str, Any]]]:
    visited: set[str] = set()
    stack: list[str] = [root_id]
    result: list[tuple[str, dict[str, Any]]] = []
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        node = nodes.get(current)
        if not isinstance(node, dict):
            continue
        result.append((current, node))
        children = node.get("children")
        if isinstance(children, list):
            for child_id in children:
                cid = str(child_id)
                if cid not in visited:
                    stack.append(cid)
    return result


def _as_float(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def analyze_document(
    doc: dict[str, Any],
    *,
    prototype_html: Path | None = None,
    strict_binding_ratio: float = 0.0,
) -> dict[str, Any]:
    nodes: dict[str, Any] = doc["nodes"]
    pages_raw = doc.get("pages") if isinstance(doc.get("pages"), list) else []
    page_ids = [str(pid) for pid in pages_raw]

    # 1. Variables & bindings
    vars_obj = doc.get("variables") if isinstance(doc.get("variables"), dict) else {}
    collections = vars_obj.get("collections") if isinstance(vars_obj.get("collections"), list) else []
    variables = vars_obj.get("variables") if isinstance(vars_obj.get("variables"), list) else []
    has_light_dark = False
    for col in collections:
        if not isinstance(col, dict):
            continue
        modes = col.get("modes") if isinstance(col.get("modes"), list) else []
        mode_names = [str(m.get("name", "")) for m in modes if isinstance(m, dict)]
        if len(modes) >= 2:
            if any(LIGHT_DARK_RE.search(n) for n in mode_names) or len(modes) >= 2:
                has_light_dark = True

    bound_node_count = 0
    frame_count = 0
    bound_frame_count = 0
    component_count = 0
    instance_count = 0
    default_names: list[dict[str, str]] = []
    interaction_count = 0
    dangling: list[dict[str, Any]] = []
    node_outgoing: dict[str, list[str]] = {}

    for nid, node in nodes.items():
        if not isinstance(node, dict):
            continue
        ntype = _node_type(node)
        bound = node.get("bound")
        has_bound = isinstance(bound, dict) and len(bound) > 0
        if has_bound:
            bound_node_count += 1
        if ntype == "frame":
            frame_count += 1
            if has_bound:
                bound_frame_count += 1
        if ntype in {"component", "component_set"}:
            component_count += 1
        elif ntype == "instance":
            instance_count += 1

        name = str(node.get("name", ""))
        if ntype not in {"page", ""} and DEFAULT_NAME_RE.match(name):
            default_names.append({"id": nid, "name": name, "type": ntype})

        interactions = node.get("interactions")
        if isinstance(interactions, list) and interactions:
            for inter in interactions:
                if not isinstance(inter, dict):
                    continue
                interaction_count += 1
                actions = inter.get("actions")
                if not isinstance(actions, list):
                    continue
                for action in actions:
                    if not isinstance(action, dict):
                        continue
                    dest = action.get("dest")
                    if dest is None:
                        continue
                    dest_id = str(dest)
                    if dest_id not in nodes:
                        dangling.append(
                            {
                                "sourceId": nid,
                                "sourceName": name,
                                "destId": dest_id,
                            }
                        )
                    else:
                        node_outgoing.setdefault(nid, []).append(dest_id)

    binding_ratio = (bound_frame_count / frame_count) if frame_count > 0 else 0.0
    ratio_ok = binding_ratio >= strict_binding_ratio if strict_binding_ratio > 0 else True
    variables_pass = len(variables) > 0 and has_light_dark and bound_node_count > 0 and ratio_ok

    # 2. Components
    components_pass = component_count > 0

    # 3. Mobile reflow frames (360-430px direct children of any page) & 4. Prototype flows
    mobile_frames: list[dict[str, Any]] = []
    flow_starts: list[str] = []
    flow_count = 0

    for pid in page_ids:
        page = nodes.get(pid)
        if not isinstance(page, dict):
            continue
        flows = page.get("flows")
        if isinstance(flows, list):
            for flow in flows:
                if not isinstance(flow, dict):
                    continue
                flow_count += 1
                start = flow.get("start")
                if start is not None and str(start) in nodes:
                    flow_starts.append(str(start))
                elif start is not None:
                    dangling.append(
                        {
                            "sourceId": pid,
                            "sourceName": str(page.get("name", "")),
                            "destId": str(start),
                        }
                    )
        children = page.get("children")
        if not isinstance(children, list):
            continue
        for cid in children:
            child = nodes.get(str(cid))
            if not isinstance(child, dict) or _node_type(child) != "frame":
                continue
            width = _as_float(child.get("width"))
            height = _as_float(child.get("height"))
            if width is not None and 360.0 <= width <= 430.0:
                mobile_frames.append(
                    {
                        "id": str(cid),
                        "name": str(child.get("name", "")),
                        "width": width,
                        "height": height,
                    }
                )

    # BFS reachable screens from flow start frames across descendant interactions
    reachable: set[str] = set()
    queue: deque[str] = deque(flow_starts)
    while queue:
        screen_id = queue.popleft()
        if screen_id in reachable:
            continue
        reachable.add(screen_id)
        for desc_id, _desc_node in _iter_descendants(nodes, screen_id):
            for dest_id in node_outgoing.get(desc_id, []):
                if dest_id not in reachable:
                    queue.append(dest_id)

    mobile_pass = len(mobile_frames) > 0
    prototype_pass = flow_count > 0 and interaction_count > 0 and len(dangling) == 0

    result: dict[str, Any] = {
        "pageCount": len(page_ids),
        "nodeCount": len(nodes),
        "variables": {
            "collectionCount": len(collections),
            "variableCount": len(variables),
            "hasLightAndDarkModes": has_light_dark,
            "boundNodeCount": bound_node_count,
            "frameCount": frame_count,
            "boundFrameCount": bound_frame_count,
            "bindingRatio": round(binding_ratio, 4),
            "strictBindingRatio": strict_binding_ratio,
            "pass": variables_pass,
        },
        "components": {
            "componentCount": component_count,
            "instanceCount": instance_count,
            "pass": components_pass,
        },
        "mobileReflow": {
            "mobileFrameCount": len(mobile_frames),
            "mobileFrames": mobile_frames,
            "pass": mobile_pass,
        },
        "prototype": {
            "flowCount": flow_count,
            "interactionCount": interaction_count,
            "reachableScreenCount": len(reachable),
            "danglingDestinations": dangling,
            "pass": prototype_pass,
        },
        "namingHygiene": {
            "warningOnly": True,
            "defaultLayerNameCount": len(default_names),
            "sample": default_names[:10],
        },
    }

    checks = [variables_pass, components_pass, mobile_pass, prototype_pass]
    if prototype_html is not None:
        exists = prototype_html.is_file()
        size_bytes = prototype_html.stat().st_size if exists else 0
        html_pass = exists and size_bytes > 0
        result["prototypeHtml"] = {
            "path": str(prototype_html),
            "exists": exists,
            "sizeBytes": size_bytes,
            "pass": html_pass,
        }
        checks.append(html_pass)

    result["passed"] = all(checks)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic offline verifier for FigCraft baseline (.figcraft / document.json) files."
    )
    parser.add_argument("figcraft_file", help="Path to .figcraft ZIP archive or extracted document.json")
    parser.add_argument("--prototype-html", default="", help="Optional exported standalone HTML prototype path")
    parser.add_argument(
        "--strict-binding-ratio",
        type=float,
        default=0.0,
        help="Optional minimum boundFrameCount/frameCount ratio (0.0 disables ratio floor)",
    )
    parser.add_argument("--warn-only", action="store_true", help="Exit 0 even when checks fail")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        doc = _load_document(Path(args.figcraft_file))
        proto_path = Path(args.prototype_html) if args.prototype_html else None
        report = analyze_document(
            doc,
            prototype_html=proto_path,
            strict_binding_ratio=args.strict_binding_ratio,
        )
        report["file"] = str(args.figcraft_file)
        print(json.dumps(report, indent=2))
        if report["passed"] or args.warn_only:
            return 0
        return 1
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"passed": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
