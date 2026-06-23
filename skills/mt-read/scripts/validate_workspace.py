#!/usr/bin/env python3
"""Validate an MT Read workspace produced by mt_read_prepare.py."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FILES = [
    "source_index.json",
    "reader_profile.json",
    "reading_graph.seed.json",
    "session_state.json",
]
VALID_COLLECTION_TYPES = {
    "book",
    "book_series",
    "paper",
    "paper_collection",
    "manual",
    "manual_collection",
    "course",
    "course_collection",
    "mixed_collection",
}
VALID_MATERIAL_TYPES = {"book", "paper", "manual", "course", "mixed"}


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON: {path} ({exc})") from exc


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def first_repair_node(nodes: list[dict[str, Any]]) -> str | None:
    for node in nodes:
        if node.get("source_type") == "primary_text" and node.get("node_id"):
            return node["node_id"]
    for node in nodes:
        if node.get("node_id"):
            return node["node_id"]
    return None


def validate_workspace(workspace: Path, repair_session: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not workspace.exists():
        fail(errors, f"Workspace does not exist: {workspace}")
        return errors, warnings
    if not workspace.is_dir():
        fail(errors, f"Workspace is not a directory: {workspace}")
        return errors, warnings

    for name in REQUIRED_FILES:
        if not (workspace / name).exists():
            fail(errors, f"Missing required file: {name}")

    if errors:
        return errors, warnings

    source_index = load_json(workspace / "source_index.json")
    reader_profile = load_json(workspace / "reader_profile.json")
    collection_map_path = workspace / "collection_map.seed.json"
    legacy_book_map_path = workspace / "book_map.seed.json"
    if collection_map_path.exists():
        collection_map = load_json(collection_map_path)
    elif legacy_book_map_path.exists():
        collection_map = load_json(legacy_book_map_path)
        warnings.append("collection_map.seed.json is missing; using legacy book_map.seed.json as a fallback")
    else:
        fail(errors, "Missing required file: collection_map.seed.json")
        collection_map = {}

    seed_graph = load_json(workspace / "reading_graph.seed.json")
    enriched_graph_path = workspace / "reading_graph.json"
    enriched_graph = load_json(enriched_graph_path) if enriched_graph_path.exists() else None
    session_state = load_json(workspace / "session_state.json")

    fragments = source_index.get("fragments", [])
    if not fragments:
        fail(errors, "source_index.json has no fragments")

    source_ids = [fragment.get("source_id") for fragment in fragments]
    source_id_set = {source_id for source_id in source_ids if source_id}
    if any(not source_id for source_id in source_ids):
        fail(errors, "Every fragment must have source_id")
    if len(source_ids) != len(set(source_ids)):
        fail(errors, "source_id values must be unique")

    document_count = source_index.get("document_count")
    documents = source_index.get("documents", [])
    if document_count is None and not documents and source_index.get("source_file"):
        warnings.append("source_index.json uses a legacy single-file schema without documents metadata")
    elif document_count != len(documents):
        fail(errors, "document_count does not match documents length")
    collection_type = source_index.get("collection_type")
    if collection_type not in VALID_COLLECTION_TYPES:
        fail(errors, f"source_index.collection_type is invalid: {collection_type}")
    for document in documents:
        material_type = document.get("material_type")
        if material_type not in VALID_MATERIAL_TYPES:
            fail(errors, f"document material_type is invalid: {document.get('document_id')} -> {material_type}")

    current_node = session_state.get("current_node")
    seed_nodes = seed_graph.get("nodes", [])
    enriched_nodes = enriched_graph.get("nodes", []) if enriched_graph else []
    if current_node and any(node.get("node_id") == current_node for node in enriched_nodes):
        nodes = enriched_nodes
        graph_label = "reading_graph.json"
    elif current_node and any(node.get("node_id") == current_node for node in seed_nodes):
        nodes = seed_nodes
        graph_label = "reading_graph.seed.json"
    elif repair_session and enriched_nodes:
        nodes = enriched_nodes
        graph_label = "reading_graph.json"
    else:
        nodes = seed_nodes
        graph_label = "reading_graph.seed.json"

    if not nodes:
        fail(errors, f"{graph_label} has no nodes")
    node_by_id = {node.get("node_id"): node for node in nodes}
    for node in nodes:
        if not node.get("source_ids"):
            fail(errors, f"Node has no source_ids: {node.get('node_id')}")
        for source_id in node.get("source_ids", []):
            if source_id not in source_id_set:
                fail(errors, f"Node references unknown source_id: {node.get('node_id')} -> {source_id}")

    primary_nodes = [node for node in nodes if node.get("source_type") == "primary_text"]
    tiny_primary_nodes = [node for node in primary_nodes if node.get("text_length", 0) < 250]
    if len(primary_nodes) >= 5 and len(tiny_primary_nodes) / len(primary_nodes) > 0.5:
        warnings.append(
            "More than half of primary reading units are under 250 characters; consider increasing --unit-target-chars."
        )

    if current_node and current_node not in node_by_id:
        replacement = first_repair_node(nodes) if repair_session else None
        if replacement:
            session_state["current_node"] = replacement
            write_json(workspace / "session_state.json", session_state)
            warnings.append(f"repaired session_state.current_node: {current_node} -> {replacement}")
            current_node = replacement
        else:
            fail(errors, f"session_state.current_node does not exist in active graph: {current_node}")
    current_node_record = node_by_id.get(current_node, {}) if current_node else {}
    if current_node_record.get("source_type") and current_node_record.get("source_type") != "primary_text":
        fail(errors, f"session_state.current_node is not primary_text: {current_node}")
    if current_node and current_node_record and "source_type" not in current_node_record:
        warnings.append(f"{graph_label} nodes do not include source_type; current_node primary-text check was skipped")

    sections = collection_map.get("sections", [])
    if not sections:
        fail(errors, "collection_map.seed.json has no sections")
    if not collection_map.get("recommended_paths"):
        fail(errors, "collection_map.seed.json has no recommended_paths")
    collection_map_type = collection_map.get("collection_type")
    if collection_map_type not in VALID_COLLECTION_TYPES:
        fail(errors, f"collection_map.seed.json collection_type is invalid: {collection_map_type}")

    personalization = reader_profile.get("personalization", {})
    mode = personalization.get("mode")
    if mode not in {"ask", "on", "off"}:
        fail(errors, "reader_profile.personalization.mode must be ask, on, or off")

    reader_context_file = workspace / "reader_context.md"
    reader_context_profile = reader_profile.get("reader_context", {})
    has_reader_context = reader_context_file.exists() or bool(reader_context_profile.get("path"))
    if mode == "off" and reader_context_file.exists():
        warnings.append("reader_context.md exists while personalization is off; agents must ignore it")
    if mode == "on" and not has_reader_context:
        warnings.append(
            "personalization is on but no reader_context.md or reader_context.path is present; first session should ask for a profile path before personalized recommendations"
        )
    if mode == "on" and has_reader_context and not personalization.get("use_reader_context"):
        fail(errors, "personalization is on but use_reader_context is false")
    if mode == "ask" and reader_context_file.exists():
        warnings.append("reader_context.md exists while personalization is ask; first session should ask before using it")

    book_map_path = workspace / "book_map.seed.json"
    if book_map_path.exists():
        book_map = load_json(book_map_path)
        if book_map.get("compatibility_alias_for") != "collection_map.seed.json":
            warnings.append("book_map.seed.json is a legacy file without compatibility_alias_for")
        warnings.append("book_map.seed.json is a compatibility alias; prefer collection_map.seed.json")

    return errors, warnings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate an MT Read workspace.")
    parser.add_argument("workspace", help="Path to .mt-read-workspaces/<reading-project>")
    parser.add_argument(
        "--repair-session",
        action="store_true",
        help="Reset session_state.current_node to the first valid graph node when it points to a missing node.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).expanduser().resolve()
    errors, warnings = validate_workspace(workspace, repair_session=args.repair_session)

    for warning in warnings:
        print(f"WARN: {warning}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)

    print(f"PASS: {workspace}")


if __name__ == "__main__":
    main()
