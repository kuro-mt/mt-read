#!/usr/bin/env python3
"""Normalize downloaded Hongloumeng chapter files for mt-read testing."""

from __future__ import annotations

import re
from pathlib import Path


BOOK_DIR = Path("books/hongloumeng-wikisource")


def clean_file(path: Path) -> None:
    match = re.search(r"chapter-(\d{3})\.md$", path.name)
    chapter = match.group(1) if match else path.stem
    text = path.read_text(encoding="utf-8")

    if text.startswith("# "):
        text = "\n".join(text.splitlines()[1:])

    text = text.replace("{{~~|", "")
    text = text.replace("}}", "")
    text = text.replace("----", "")
    text = re.sub(r"-\{([^{}]+)\}-", r"\1", text)
    text = re.sub(r"^\s*(?:上一回|下一回|回目录|回目錄)(?:[\s　]+(?:上一回|下一回|回目录|回目錄))*\s*$", "", text, flags=re.M)
    text = re.sub(r"\{\{[^\n{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    path.write_text(f"# 紅樓夢 第{chapter}回\n\n{text}\n", encoding="utf-8")


def main() -> None:
    files = sorted(BOOK_DIR.glob("chapter-*.md"))
    for path in files:
        clean_file(path)
    print(f"Cleaned {len(files)} chapter files in {BOOK_DIR}")


if __name__ == "__main__":
    main()
