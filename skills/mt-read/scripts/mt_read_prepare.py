#!/usr/bin/env python3
"""Prepare a local MT Read workspace from files or a material folder.

This script is deterministic and model-free. It scans Markdown/TXT material,
creates stable source IDs, and writes seed JSON files so an agent using the
mt-read skill can continue with interpretation, tutoring, assessment, and
knowledge-base export.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


SUPPORTED_TEXT_SUFFIXES = {".md", ".markdown", ".txt"}
MATERIAL_TYPE_ALIASES = {
    "book": "book",
    "series": "book",
    "book_series": "book",
    "paper": "paper",
    "papers": "paper",
    "paper_collection": "paper",
    "manual": "manual",
    "manual_collection": "manual",
    "course": "course",
    "course_collection": "course",
    "mixed": "mixed",
    "mixed_collection": "mixed",
}
COLLECTION_TYPE_ALIASES = {
    "book": "book",
    "series": "book_series",
    "book_series": "book_series",
    "paper": "paper",
    "papers": "paper_collection",
    "paper_collection": "paper_collection",
    "manual": "manual",
    "manual_collection": "manual_collection",
    "course": "course",
    "course_collection": "course_collection",
    "mixed": "mixed_collection",
    "mixed_collection": "mixed_collection",
}
IGNORED_DIR_NAMES = {
    ".cache",
    ".git",
    ".mt-read-workspace",
    ".mt-read-workspaces",
    "__pycache__",
    "cache",
    "chapter-cache",
    "chapters-cache",
    "knowledge_base",
    "reports",
}


@dataclass
class SourceDocument:
    document_id: str
    title: str
    path: str
    relative_path: str
    suffix: str
    language: str
    material_type: str
    text: str


@dataclass
class Fragment:
    source_id: str
    document_id: str
    document_title: str
    source_path: str
    chapter: str
    heading: str
    source_type: str
    position: int
    document_position: int
    text: str


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def slugify(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip().lower())
    slug = re.sub(r"-+", "-", slug).strip("-._")
    return slug or "reading"


def read_text_file(path: Path) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def detect_language(text: str) -> str:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if cjk > latin:
        return "zh-CN"
    if latin > 0:
        return "en"
    return "auto"


def markdown_title(text: str) -> str | None:
    for line in text.splitlines():
        match = re.match(r"^#\s+(.+?)\s*$", line)
        if match:
            return normalize_space(match.group(1))
    return None


def plain_text_title(text: str) -> str | None:
    for raw_line in text.splitlines():
        line = normalize_space(raw_line)
        if not line:
            continue
        if len(line) > 120:
            continue
        if line.startswith("*** "):
            continue
        return line
    return None


def infer_title(path: Path, text: str) -> str:
    return markdown_title(text) or plain_text_title(text) or path.stem


def infer_material_type(path: Path, title: str, text: str, requested: str) -> str:
    if requested != "auto":
        return MATERIAL_TYPE_ALIASES[requested]

    lower = f"{path} {title}".lower()
    sample = text[:8000].lower()
    if "abstract" in sample and "references" in sample:
        return "paper"
    if any(term in lower for term in ["paper", "论文", "article", "journal"]):
        return "paper"
    if any(term in lower for term in ["manual", "handbook", "guide", "docs", "工具书", "手册"]):
        return "manual"
    if any(term in lower for term in ["course", "lecture", "syllabus", "课程", "讲义"]):
        return "course"
    return "book"


def looks_like_table_or_formula_heading(clean: str) -> bool:
    if re.search(r"\d+\.\d+", clean):
        return True
    if re.search(r"[∈∑∞±≤≥×]", clean):
        return True
    if re.search(r"\b[A-Za-z]+-\d+\b", clean):
        return True
    if len(clean.split()) <= 3 and re.search(r"[-_/]", clean) and clean.upper() == clean:
        return True
    return False


def detect_plain_heading(line: str) -> str | None:
    clean = normalize_space(line)
    if not clean or len(clean) > 100:
        return None

    numbered_match = re.match(
        r"^(BOOK|CHAPTER|PART|SECTION|ARTICLE|LECTURE|PAPER|APPENDIX)\s+([A-Z0-9IVXLC]+|[一二三四五六七八九十百]+)\.?\s*(.*)$",
        clean,
    )
    if numbered_match:
        if len((numbered_match.group(3) or "").strip()) > 45:
            return None
        return clean.title() if clean.isupper() else clean

    chinese_match = re.match(r"^(第[一二三四五六七八九十百0-9]+[章节篇部讲课])\s*(.*)$", clean)
    if chinese_match:
        if len((chinese_match.group(2) or "").strip()) > 45:
            return None
        return clean

    decimal_heading_match = re.match(r"^\d+(?:\.\d+)*\.\s+(.+)$", clean)
    if decimal_heading_match:
        tail = decimal_heading_match.group(1).strip()
        if not re.search(r"\.\s+\.\s+\.", tail) and not re.search(r"\s+\d+$", tail) and len(tail) <= 80:
            return clean

    if looks_like_table_or_formula_heading(clean):
        return None

    normalized = clean.rstrip(".:：")
    canonical_headings = {
        "Abstract",
        "Introduction",
        "Background",
        "Method",
        "Methods",
        "Result",
        "Results",
        "Discussion",
        "Conclusion",
        "References",
        "Bibliography",
        "Acknowledgments",
        "Contribution",
        "Contributions",
        "Evaluation",
        "Experiment",
        "Experiments",
        "Future Work",
        "Implementation",
        "Limitation",
        "Limitations",
        "Motivation",
        "Related Work",
        "Theoretical Background",
    }
    if normalized in canonical_headings or normalized.upper() in {item.upper() for item in canonical_headings}:
        if clean[0].islower():
            return None
        return normalized

    if re.match(r"^(第[一二三四五六七八九十百0-9]+[章节篇部讲课])\s*(.*)$", clean):
        match = re.match(r"^(第[一二三四五六七八九十百0-9]+[章节篇部讲课])\s*(.*)$", clean)
        if match:
            if len(match.group(2).strip()) > 45:
                return None
            return clean.title() if clean.isupper() else clean

    words = clean.split()
    if words and all(len(word.strip("()[]{}.,;:：+-−=<>∑∞0123456789")) <= 3 for word in words):
        return None
    if 1 <= len(words) <= 8 and clean.isupper() and re.fullmatch(r"[A-Z][A-Z ]{3,}", clean):
        return clean.title()
    return None


def iter_heading_blocks(text: str) -> Iterable[tuple[str, str]]:
    heading = "Untitled"
    buffer: list[str] = []

    for line in text.splitlines():
        markdown_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        plain_heading = None if markdown_match else detect_plain_heading(line)

        if markdown_match or plain_heading:
            if buffer:
                yield heading, "\n".join(buffer).strip()
                buffer = []
            heading = markdown_match.group(2).strip() if markdown_match else plain_heading or "Untitled"
        else:
            buffer.append(line)

    if buffer:
        yield heading, "\n".join(buffer).strip()


def split_paragraphs(block: str, max_chars: int) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", block) if p.strip()]
    chunks: list[str] = []

    for paragraph in paragraphs:
        clean = normalize_space(paragraph)
        if len(clean) <= max_chars:
            chunks.append(clean)
            continue

        sentences = re.split(r"(?<=[.!?。！？])\s+", clean)
        if len(sentences) == 1 and len(sentences[0]) > max_chars:
            chunks.extend(sentences[0][start : start + max_chars] for start in range(0, len(sentences[0]), max_chars))
            continue
        current: list[str] = []
        current_len = 0
        for sentence in sentences:
            if current and current_len + len(sentence) > max_chars:
                chunks.append(normalize_space(" ".join(current)))
                current = []
                current_len = 0
            current.append(sentence)
            current_len += len(sentence)
        if current:
            chunks.append(normalize_space(" ".join(current)))

    return chunks


def classify_section(heading: str, text: str = "") -> str:
    normalized = heading.lower()
    text_sample = normalize_space(text[:500]).lower()
    note_markers = [
        "downloaded via",
        "pdf:",
        "source:",
        "source note",
        "来源说明",
        "版本说明",
        "版权说明",
        "license",
        "copyright",
        "project gutenberg",
    ]
    if any(
        term in normalized
        for term in [
            "source note",
            "来源说明",
            "版本说明",
            "版权说明",
            "contents",
            "metadata",
            "project gutenberg",
            "license",
            "copyright",
            "department of",
            "persons of the dialogue",
            "dramatis personae",
            "characters",
        ]
    ):
        return "metadata"
    if re.match(r"^={2,}\s*page\s+\d+\s*={2,}$", text_sample):
        return "metadata"
    if text_sample in {"回目录", "回目录 下一回", "上一回 回目录", "上一回 回目录 下一回"}:
        return "metadata"
    if text_sample.startswith("contents"):
        return "metadata"
    if text_sample.startswith("title:") and any(marker in text_sample for marker in ["source:", "pdf:"]):
        return "metadata"
    if text_sample.startswith("master thesis in"):
        return "metadata"
    if (
        "master thesis" in text_sample
        and any(marker in text_sample for marker in ["submission date", "supervisor:", "advisor:", "author:"])
    ):
        return "metadata"
    if text_sample.startswith("i confirm that this master thesis"):
        return "metadata"
    if text_sample.startswith(">") and any(marker in text_sample for marker in note_markers):
        return "metadata"
    if any(text_sample.startswith(marker) for marker in note_markers):
        return "metadata"
    if any(term in normalized for term in ["preface", "foreword", "translator", "editor"]):
        return "translator_or_editor_material"
    if any(term in normalized for term in ["references", "bibliography", "acknowledg"]):
        return "reference_material"
    return "primary_text"


def should_skip_dir(path: Path) -> bool:
    name = path.name.lower()
    return (
        path.name.startswith(".")
        or name in IGNORED_DIR_NAMES
        or name.endswith("-cache")
        or name.endswith("_cache")
    )


def collect_candidate_files(source_path: Path) -> tuple[list[Path], list[Path]]:
    if source_path.is_file():
        if source_path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES:
            return [source_path], []
        return [], [source_path]

    supported: list[Path] = []
    unsupported: list[Path] = []
    for path in sorted(source_path.rglob("*")):
        if any(
            should_skip_dir(parent)
            for parent in path.parents
            if parent not in {source_path, source_path.parent}
        ):
            continue
        if not path.is_file():
            continue
        if path.name.startswith("."):
            continue
        if path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES:
            supported.append(path)
        else:
            unsupported.append(path)
    return supported, unsupported


def load_documents(source_path: Path, requested_type: str) -> tuple[list[SourceDocument], list[str]]:
    files, unsupported = collect_candidate_files(source_path)
    if not files:
        raise SystemExit(
            "No supported reading files found. Add .md, .markdown, or .txt files under books/<your-reading-folder>."
        )

    root = source_path if source_path.is_dir() else source_path.parent
    documents: list[SourceDocument] = []
    for index, path in enumerate(files, start=1):
        text = read_text_file(path)
        title = infer_title(path, text)
        documents.append(
            SourceDocument(
                document_id=f"d{index:03d}",
                title=title,
                path=str(path.resolve()),
                relative_path=str(path.relative_to(root)),
                suffix=path.suffix.lower(),
                language=detect_language(text),
                material_type=infer_material_type(path, title, text, requested_type),
                text=text,
            )
        )
    return documents, [str(path.relative_to(root)) for path in unsupported]


def build_fragments(documents: list[SourceDocument], max_chars: int) -> list[Fragment]:
    fragments: list[Fragment] = []
    global_position = 1

    for document in documents:
        document_position = 1
        for heading, block in iter_heading_blocks(document.text):
            for chunk in split_paragraphs(block, max_chars):
                source_id = f"{document.document_id}.s{document_position:03d}"
                fragments.append(
                    Fragment(
                        source_id=source_id,
                        document_id=document.document_id,
                        document_title=document.title,
                        source_path=document.relative_path,
                        chapter=heading,
                        heading=heading,
                        source_type=classify_section(heading, chunk),
                        position=global_position,
                        document_position=document_position,
                        text=chunk,
                    )
                )
                global_position += 1
                document_position += 1

    return fragments


def extract_concepts(text: str, limit: int = 6) -> list[str]:
    english = [
        word.lower()
        for word in re.findall(r"\b[A-Za-z][A-Za-z-]{5,}\b", text)
        if word.lower()
        not in {
            "because",
            "between",
            "without",
            "should",
            "through",
            "almost",
            "itself",
            "reader",
            "source",
        }
    ]
    chinese = re.findall(r"[\u4e00-\u9fff]{2,6}", text)
    counts = Counter(english + chinese)
    return [term for term, _ in counts.most_common(limit)]


def estimate_difficulty(fragment: Fragment) -> int:
    length_score = min(3, max(1, len(fragment.text) // 450 + 1))
    concept_score = 1 if len(extract_concepts(fragment.text, 4)) >= 4 else 0
    return min(5, length_score + concept_score)


def infer_collection_type(documents: list[SourceDocument], requested: str) -> str:
    if requested != "auto":
        return COLLECTION_TYPE_ALIASES[requested]
    types = {document.material_type for document in documents}
    if len(documents) == 1:
        return next(iter(types))
    if len(types) == 1:
        only = next(iter(types))
        return {
            "book": "book_series",
            "paper": "paper_collection",
            "manual": "manual_collection",
            "course": "course_collection",
        }.get(only, "mixed_collection")
    return "mixed_collection"


def default_profile(language: str) -> dict:
    return {
        "reader_id": "local-user",
        "preferred_language": "zh-CN" if language != "zh-CN" else "zh-CN",
        "goal": "Understand the core argument and produce reusable notes.",
        "background": [],
        "constraints": ["Keep source references explicit."],
        "interests": [],
        "use_cases": [],
        "available_time": "unknown",
        "preferred_depth": "unknown",
        "personalization": {
            "mode": "ask",
            "use_reader_context": False,
            "decision_source": "default",
            "notes": "Ask before using personal context for recommendations.",
        },
        "reader_context": {
            "path": None,
            "format": "unknown",
            "summary": "",
            "signals": {
                "current_projects": [],
                "interests": [],
                "background": [],
                "constraints": [],
                "recommendation_implications": [],
            },
        },
        "known_concepts": [],
        "unknown_concepts": [],
    }


def load_profile(path: Path | None, language: str) -> dict:
    if path is None:
        return default_profile(language)
    return json.loads(path.read_text(encoding="utf-8"))


def set_personalization(profile: dict, mode: str, decision_source: str) -> dict:
    profile["personalization"] = {
        "mode": mode,
        "use_reader_context": mode == "on",
        "decision_source": decision_source,
        "notes": {
            "ask": "Ask before using personal context for recommendations.",
            "on": "Use provided personal context for recommendations.",
            "off": "Do not use personal context for recommendations.",
        }[mode],
    }
    return profile


def detect_context_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown"}:
        return "markdown"
    if suffix == ".txt":
        return "txt"
    if suffix == ".json":
        return "json"
    return "unknown"


def attach_reader_context(
    profile: dict,
    context_path: Path | None,
    out_dir: Path,
    personalization: str | None,
) -> dict:
    if personalization is None:
        personalization = profile.get("personalization", {}).get("mode") or "ask"
        decision_source = profile.get("personalization", {}).get("decision_source") or "profile"
    else:
        decision_source = "cli"

    profile = set_personalization(profile, personalization, decision_source)

    if personalization == "off":
        stale_context = out_dir / "reader_context.md"
        if stale_context.exists():
            stale_context.unlink()
        profile["reader_context"] = {
            "path": None,
            "format": "unknown",
            "summary": "Personalization is off. Reader context was not loaded.",
            "signals": {
                "current_projects": [],
                "interests": [],
                "background": [],
                "constraints": [],
                "recommendation_implications": [],
            },
        }
        profile.setdefault("constraints", []).append("Personal context disabled; do not use reader_context.md for recommendations.")
        return profile

    if context_path is None:
        profile["personalization"]["use_reader_context"] = False
        if personalization == "ask":
            profile.setdefault("reader_context_prompt", "Ask the reader whether to use a personal profile or whoami.md.")
        else:
            profile.setdefault("reader_context_prompt", "Personalization is on; ask for a personal profile or whoami.md path.")
            profile["personalization"][
                "notes"
            ] = "Personalization requested, but no reader context was provided yet. Ask for a profile path before personalized recommendations."
        return profile

    resolved = context_path.expanduser().resolve()
    text = read_text_file(resolved)
    context_format = detect_context_format(resolved)

    (out_dir / "reader_context.md").write_text(
        f"# Reader Context\n\nSource path: {resolved}\n\n{text.rstrip()}\n",
        encoding="utf-8",
    )

    profile["reader_context"] = {
        "path": str(resolved),
        "format": context_format,
        "summary": "Reader context provided. Agent should extract reading-relevant signals before recommending chapters.",
        "signals": {
            "current_projects": [],
            "interests": [],
            "background": [],
            "constraints": [],
            "recommendation_implications": [],
        },
    }
    profile["personalization"]["use_reader_context"] = True
    if "reader_context.md" not in profile.get("constraints", []):
        profile.setdefault("constraints", []).append("Use reader_context.md for personalized reading recommendations.")
    return profile


def split_section_into_reading_units(
    section_fragments: list[Fragment],
    target_chars: int,
    max_chars: int,
) -> list[list[Fragment]]:
    if not section_fragments:
        return []
    if target_chars <= 0:
        return [[fragment] for fragment in section_fragments]

    total_chars = sum(len(fragment.text) for fragment in section_fragments)
    if len(section_fragments) == 1 or total_chars <= target_chars:
        return [section_fragments]

    unit_count = min(len(section_fragments), max(1, math.ceil(total_chars / target_chars)))
    while unit_count < len(section_fragments) and total_chars / unit_count > max_chars:
        unit_count += 1

    target_per_unit = total_chars / unit_count
    units: list[list[Fragment]] = []
    current: list[Fragment] = []
    current_len = 0

    for index, fragment in enumerate(section_fragments):
        remaining_fragments = len(section_fragments) - index
        remaining_units = unit_count - len(units) - 1
        projected_len = current_len + len(fragment.text)
        should_close = (
            current
            and len(units) < unit_count - 1
            and remaining_fragments >= remaining_units
            and (current_len >= target_per_unit or projected_len > max_chars)
        )
        if should_close:
            units.append(current)
            current = []
            current_len = 0

        current.append(fragment)
        current_len += len(fragment.text)

    if current:
        units.append(current)
    return units


def group_fragments_for_reading_units(
    fragments: list[Fragment],
    target_chars: int,
    max_chars: int,
) -> list[list[Fragment]]:
    if target_chars <= 0:
        return [[fragment] for fragment in fragments]

    max_chars = max(target_chars, max_chars)
    grouped_units: list[list[Fragment]] = []
    section: list[Fragment] = []
    active_key: tuple[str, str, str] | None = None

    for fragment in fragments:
        key = (fragment.document_id, fragment.heading, fragment.source_type)
        if section and key != active_key:
            grouped_units.extend(split_section_into_reading_units(section, target_chars, max_chars))
            section = []
        section.append(fragment)
        active_key = key

    if section:
        grouped_units.extend(split_section_into_reading_units(section, target_chars, max_chars))
    return grouped_units


def reading_unit_text(unit_fragments: list[Fragment]) -> str:
    return "\n\n".join(fragment.text for fragment in unit_fragments)


def build_reading_graph_seed(fragments: list[Fragment], unit_target_chars: int, unit_max_chars: int) -> dict:
    nodes = []
    edges = []
    previous_node = None

    reading_units = group_fragments_for_reading_units(fragments, unit_target_chars, unit_max_chars)
    for index, unit_fragments in enumerate(reading_units, start=1):
        first = unit_fragments[0]
        last = unit_fragments[-1]
        combined_text = reading_unit_text(unit_fragments)
        node_id = f"n{index:04d}"
        nodes.append(
            {
                "node_id": node_id,
                "source_ids": [fragment.source_id for fragment in unit_fragments],
                "source_id_range": [first.source_id, last.source_id],
                "fragment_count": len(unit_fragments),
                "document_id": first.document_id,
                "document_title": first.document_title,
                "source_path": first.source_path,
                "title": first.heading,
                "source_type": first.source_type,
                "text_length": len(combined_text),
                "concepts": extract_concepts(combined_text),
                "difficulty": max(estimate_difficulty(fragment) for fragment in unit_fragments),
                "prerequisites": [],
                "recommended_reason": "Seed unit groups adjacent source fragments into a coherent teaching window; the agent should rerank by reader goal and material structure.",
            }
        )
        if previous_node is not None:
            edges.append({"from": previous_node, "to": node_id, "type": "source_order"})
        previous_node = node_id

    return {
        "nodes": nodes,
        "edges": edges,
        "recommended_order": [node["node_id"] for node in nodes if node["source_type"] == "primary_text"],
        "notes": [
            "This is a deterministic seed graph.",
            "Use the mt-read skill to enrich prerequisites, dependencies, and nonlinear order.",
            "A reading unit may cite multiple source_ids so tutoring can cover a coherent argument move without losing precise source anchors.",
            "For long books or folders, build a smaller high-level reading_graph.json before interactive tutoring.",
        ],
    }


def section_key(fragment: Fragment) -> tuple[str, str]:
    return fragment.document_id, fragment.heading


def aggregate_source_type(items: list[Fragment]) -> str:
    priority = [
        "primary_text",
        "translator_or_editor_material",
        "reference_material",
        "metadata",
    ]
    for source_type in priority:
        if any(item.source_type == source_type for item in items):
            return source_type
    return items[0].source_type if items else "metadata"


def section_anchor_items(items: list[Fragment], source_type: str) -> list[Fragment]:
    anchors = [item for item in items if item.source_type == source_type]
    return anchors or items


def build_collection_map_seed(
    title: str,
    source_path: Path,
    collection_type: str,
    documents: list[SourceDocument],
    fragments: list[Fragment],
    unsupported_files: list[str],
) -> dict:
    sections: list[dict] = []
    grouped: dict[tuple[str, str], list[Fragment]] = {}
    for fragment in fragments:
        grouped.setdefault(section_key(fragment), []).append(fragment)

    for index, ((document_id, heading), items) in enumerate(grouped.items(), start=1):
        section_source_type = aggregate_source_type(items)
        anchors = section_anchor_items(items, section_source_type)
        first = anchors[0]
        last = anchors[-1]
        sections.append(
            {
                "section_id": f"sec{index:04d}",
                "document_id": document_id,
                "document_title": first.document_title,
                "source_path": first.source_path,
                "title": heading,
                "source_ids": [first.source_id, last.source_id],
                "source_type": section_source_type,
                "fragment_count": len(items),
                "role": "Seed section map generated from file and heading structure; enrich this before tutoring.",
                "difficulty": max(estimate_difficulty(item) for item in anchors),
                "why_read": "Use this section if it supports the reader's goal or unlocks later concepts.",
                "postpone_if": "Postpone if it is metadata, references, or not relevant to the current learning goal.",
            }
        )

    primary_sections = [section["section_id"] for section in sections if section["source_type"] == "primary_text"]
    return {
        "title": title,
        "collection_type": collection_type,
        "source_root": str(source_path),
        "documents": [
            {
                "document_id": document.document_id,
                "title": document.title,
                "relative_path": document.relative_path,
                "language": document.language,
                "material_type": document.material_type,
            }
            for document in documents
        ],
        "unsupported_files": unsupported_files,
        "sections": sections,
        "recommended_paths": [
            {
                "path_id": "ask_reader_profile_first",
                "for_reader": "Use this when no reader context is available yet.",
                "order": [],
                "next_step": "Ask whether the reader wants to use a personal profile, whoami.md, or short onboarding answers.",
            },
            {
                "path_id": "primary_text_first",
                "for_reader": "Reader wants to start with main material before metadata, references, or editor material.",
                "order": primary_sections,
            },
            {
                "path_id": "linear_all_material",
                "for_reader": "Reader wants to read all supported material in folder order.",
                "order": [section["section_id"] for section in sections],
            },
        ],
        "notes": [
            "This is a deterministic seed collection map.",
            "Use the mt-read skill to enrich roles, dependencies, difficulty, and personalized paths.",
        ],
    }


def first_current_node(graph_seed: dict) -> str | None:
    for node in graph_seed["nodes"]:
        if (
            node.get("source_type") == "primary_text"
            and node.get("title") != "Untitled"
            and node.get("text_length", 0) >= 200
        ):
            return node["node_id"]
    for node in graph_seed["nodes"]:
        if (
            node.get("source_type") == "primary_text"
            and node.get("title") != "Untitled"
            and node.get("text_length", 0) >= 40
        ):
            return node["node_id"]
    for node in graph_seed["nodes"]:
        if node.get("source_type") == "primary_text":
            return node["node_id"]
    return graph_seed["nodes"][0]["node_id"] if graph_seed["nodes"] else None


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def default_workspace_dir(source_path: Path) -> Path:
    name = source_path.name if source_path.is_dir() else source_path.stem
    return Path(".mt-read-workspaces") / slugify(name)


def prepare_workspace(args: argparse.Namespace) -> None:
    source_path = Path(args.source).expanduser().resolve()
    if not source_path.exists():
        raise SystemExit(f"Source does not exist: {source_path}")

    out_dir = Path(args.out).expanduser().resolve() if args.out else default_workspace_dir(source_path).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "reports").mkdir(exist_ok=True)
    (out_dir / "knowledge_base").mkdir(exist_ok=True)

    documents, unsupported_files = load_documents(source_path, args.kind)
    all_text = "\n\n".join(document.text for document in documents)
    language = args.language or detect_language(all_text)
    fragments = build_fragments(documents, args.max_chars)
    if not fragments:
        raise SystemExit(
            "No readable text fragments were produced. Check that the source files contain body text, not only headings or empty files."
        )
    title = args.title or (source_path.name if source_path.is_dir() else documents[0].title)
    collection_type = infer_collection_type(documents, args.kind)

    source_index = {
        "title": title,
        "author": args.author,
        "language": language,
        "collection_type": collection_type,
        "created_at": utc_now(),
        "source_root": str(source_path),
        "document_count": len(documents),
        "documents": [
            {
                key: value
                for key, value in asdict(document).items()
                if key != "text"
            }
            for document in documents
        ],
        "unsupported_files": unsupported_files,
        "fragments": [asdict(fragment) for fragment in fragments],
    }

    profile = load_profile(Path(args.profile).expanduser().resolve() if args.profile else None, language)
    personalization = args.personalization
    if args.reader_info and personalization in {None, "ask"}:
        personalization = "on"
    profile = attach_reader_context(
        profile,
        Path(args.reader_info).expanduser().resolve() if args.reader_info else None,
        out_dir,
        personalization,
    )
    graph_seed = build_reading_graph_seed(fragments, args.unit_target_chars, args.unit_max_chars)
    collection_map_seed = build_collection_map_seed(
        title,
        source_path,
        collection_type,
        documents,
        fragments,
        unsupported_files,
    )
    session_state = {
        "current_node": first_current_node(graph_seed),
        "completed_nodes": [],
        "scores": {},
        "review_queue": [],
        "open_questions": [],
        "notes_created": [],
        "created_at": utc_now(),
    }

    write_json(out_dir / "source_index.json", source_index)
    write_json(out_dir / "reader_profile.json", profile)
    book_map_alias = dict(collection_map_seed)
    book_map_alias["compatibility_alias_for"] = "collection_map.seed.json"
    book_map_alias["notes"] = [
        *collection_map_seed.get("notes", []),
        "book_map.seed.json is kept for backward compatibility; new workflows should read collection_map.seed.json.",
    ]

    write_json(out_dir / "collection_map.seed.json", collection_map_seed)
    write_json(out_dir / "book_map.seed.json", book_map_alias)
    write_json(out_dir / "reading_graph.seed.json", graph_seed)
    write_json(out_dir / "session_state.json", session_state)
    (out_dir / "reports" / "README.md").write_text("# Reports\n\nMT Read reports will be written here.\n", encoding="utf-8")
    (out_dir / "knowledge_base" / "README.md").write_text(
        "# Knowledge Base\n\nMT Read concept, document, and collection notes will be written here.\n",
        encoding="utf-8",
    )

    print(f"Prepared MT Read workspace: {out_dir}")
    print(f"Documents: {len(documents)}")
    print(f"Fragments: {len(fragments)}")
    print(f"Reading units: {len(graph_seed['nodes'])}")
    if unsupported_files:
        print(f"Unsupported files skipped: {len(unsupported_files)}")
    if personalization == "off":
        print("Reader context: personalization off; personal context will not be used.")
    elif args.reader_info:
        print("Reader context: copied to reader_context.md")
    else:
        print("Reader context: not provided; the first session should ask whether to use one.")
    print("Next: use $mt-read with this workspace.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare a local MT Read workspace.")
    parser.add_argument("source", help="Markdown/TXT file or a folder under books/")
    parser.add_argument("--title", help="Book, series, paper set, manual, or learning project title")
    parser.add_argument("--author", help="Source author or collection owner")
    parser.add_argument("--language", help="Source language override, e.g. en or zh-CN")
    parser.add_argument(
        "--kind",
        default="auto",
        choices=[
            "auto",
            "book",
            "series",
            "book_series",
            "paper",
            "papers",
            "paper_collection",
            "manual",
            "manual_collection",
            "course",
            "course_collection",
            "mixed",
            "mixed_collection",
        ],
        help="Material type hint for map generation",
    )
    parser.add_argument("--profile", help="Optional reader_profile.json to copy into the workspace")
    parser.add_argument("--reader-info", help="Optional personal profile, whoami.md, or notes file for recommendations")
    parser.add_argument(
        "--personalization",
        default=None,
        choices=["ask", "on", "off"],
        help="Whether recommendations may use personal context. Default: use profile setting, or ask when no profile is provided.",
    )
    parser.add_argument(
        "--out",
        help="Output workspace directory. Defaults to .mt-read-workspaces/<source-name>",
    )
    parser.add_argument("--max-chars", type=int, default=1400, help="Maximum characters per source fragment")
    parser.add_argument(
        "--unit-target-chars",
        type=int,
        default=900,
        help="Target characters per interactive reading unit after grouping adjacent source fragments; use 0 to keep one node per fragment",
    )
    parser.add_argument(
        "--unit-max-chars",
        type=int,
        default=1800,
        help="Soft maximum characters per interactive reading unit after grouping adjacent source fragments",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    prepare_workspace(args)


if __name__ == "__main__":
    main()
