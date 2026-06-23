#!/usr/bin/env python3
"""Fetch public-domain Hongloumeng chapters from zh.wikisource for mt-read testing."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


API = "https://zh.wikisource.org/w/api.php"
USER_AGENT = "mt-read-test/0.1 (local testing; contact local-user)"


def fetch_wikitext(title: str) -> str:
    query = urllib.parse.urlencode(
        {
            "action": "parse",
            "page": title,
            "prop": "wikitext",
            "format": "json",
        }
    )
    request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 5:
                raise
            wait_seconds = 10 * attempt
            print(f"{title}: rate limited, retrying in {wait_seconds}s")
            time.sleep(wait_seconds)
    else:
        raise RuntimeError(f"{title}: failed after retries")
    if "error" in payload:
        raise RuntimeError(f"{title}: {payload['error']}")
    return payload["parse"]["wikitext"]["*"]


def clean_wikitext(raw: str) -> str:
    text = raw
    text = re.sub(r"\{\{样式:古典小说\}\}\s*", "", text)
    text = re.sub(r"\[\[\.\./\|回目[录錄]\]\]\s*", "", text)
    text = re.sub(r"<poem>", "", text)
    text = re.sub(r"</poem>", "", text)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\{\{[^\{\}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"'''?", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def main() -> None:
    output_dir = Path("books/hongloumeng-wikisource")
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "title": "紅樓夢",
        "source": "https://zh.wikisource.org/wiki/紅樓夢",
        "license_note": "Fetched from Wikisource for local mt-read testing.",
        "chapters": [],
    }

    for chapter in range(1, 121):
        title = f"紅樓夢/第{chapter:03d}回"
        out_path = output_dir / f"chapter-{chapter:03d}.md"
        if out_path.exists() and out_path.stat().st_size > 2000:
            existing = out_path.read_text(encoding="utf-8")
            manifest["chapters"].append(
                {
                    "chapter": chapter,
                    "title": title,
                    "file": out_path.name,
                    "chars": len(existing),
                }
            )
            print(f"{chapter:03d}: skipped existing")
            continue
        raw = fetch_wikitext(title)
        clean = clean_wikitext(raw)
        heading = clean.splitlines()[0].strip() if clean.splitlines() else title
        out_path.write_text(f"# {heading}\n\n{clean}\n", encoding="utf-8")
        manifest["chapters"].append(
            {
                "chapter": chapter,
                "title": title,
                "file": out_path.name,
                "chars": len(clean),
            }
        )
        print(f"{chapter:03d}: {len(clean)} chars")
        time.sleep(1.0)

    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(manifest['chapters'])} chapters to {output_dir}")


if __name__ == "__main__":
    main()
