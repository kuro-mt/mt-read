from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PREPARE_SCRIPT = PROJECT_ROOT / "skills" / "mt-read" / "scripts" / "mt_read_prepare.py"
VALIDATE_SCRIPT = PROJECT_ROOT / "skills" / "mt-read" / "scripts" / "validate_workspace.py"


def load_prepare_module():
    spec = importlib.util.spec_from_file_location("mt_read_prepare", PREPARE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PrepareWorkspaceTests(unittest.TestCase):
    def run_prepare(self, source: Path, out_dir: Path, *extra_args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(PREPARE_SCRIPT), str(source), "--out", str(out_dir), *extra_args],
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=True,
        )

    def run_validate(self, workspace: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(VALIDATE_SCRIPT), str(workspace)],
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=True,
        )

    def test_single_markdown_file_prepares_and_validates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "chapter.md"
            source.write_text(
                "# Opening\n\nThis is a primary passage. It has enough substance for a reading unit.\n",
                encoding="utf-8",
            )
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir)
            validation = self.run_validate(out_dir)

            source_index = json.loads((out_dir / "source_index.json").read_text(encoding="utf-8"))
            graph = json.loads((out_dir / "reading_graph.seed.json").read_text(encoding="utf-8"))
            self.assertEqual(source_index["document_count"], 1)
            self.assertEqual(source_index["collection_type"], "book")
            self.assertTrue(source_index["fragments"])
            self.assertTrue(graph["nodes"])
            self.assertIn("PASS:", validation.stdout)

    def test_nested_folder_tracks_unsupported_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "books" / "mixed"
            nested = source_dir / "nested"
            nested.mkdir(parents=True)
            (source_dir / "intro.md").write_text("# Intro\n\nMain text.\n", encoding="utf-8")
            (nested / "notes.txt").write_text("SECTION 1\n\nPlain text material.\n", encoding="utf-8")
            (nested / "paper.pdf").write_bytes(b"%PDF-placeholder")
            out_dir = root / "workspace"

            self.run_prepare(source_dir, out_dir)

            source_index = json.loads((out_dir / "source_index.json").read_text(encoding="utf-8"))
            self.assertEqual(source_index["document_count"], 2)
            self.assertEqual(source_index["collection_type"], "book_series")
            self.assertEqual(source_index["unsupported_files"], ["nested/paper.pdf"])

    def test_kind_aliases_normalize_collection_and_material_types(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "paper.md"
            source.write_text("# Abstract\n\nA research abstract.\n\n# References\n\nA reference.\n", encoding="utf-8")
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir, "--kind", "papers")

            source_index = json.loads((out_dir / "source_index.json").read_text(encoding="utf-8"))
            collection_map = json.loads((out_dir / "collection_map.seed.json").read_text(encoding="utf-8"))
            self.assertEqual(source_index["collection_type"], "paper_collection")
            self.assertEqual(collection_map["collection_type"], "paper_collection")
            self.assertEqual(source_index["documents"][0]["material_type"], "paper")

    def test_personalization_off_removes_stale_reader_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            source.write_text("# Chapter\n\nA passage.\n", encoding="utf-8")
            out_dir = root / "workspace"
            out_dir.mkdir()
            (out_dir / "reader_context.md").write_text("private", encoding="utf-8")

            self.run_prepare(source, out_dir, "--personalization", "off")

            profile = json.loads((out_dir / "reader_profile.json").read_text(encoding="utf-8"))
            self.assertFalse((out_dir / "reader_context.md").exists())
            self.assertEqual(profile["personalization"]["mode"], "off")
            self.assertFalse(profile["personalization"]["use_reader_context"])

    def test_reader_info_creates_reader_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            profile = root / "profile.md"
            source.write_text("# Chapter\n\nA passage.\n", encoding="utf-8")
            profile.write_text("# Profile\n\nInterested in philosophy.\n", encoding="utf-8")
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir, "--reader-info", str(profile))

            reader_profile = json.loads((out_dir / "reader_profile.json").read_text(encoding="utf-8"))
            self.assertTrue((out_dir / "reader_context.md").exists())
            self.assertEqual(reader_profile["personalization"]["mode"], "on")
            self.assertTrue(reader_profile["personalization"]["use_reader_context"])

    def test_profile_personalization_is_preserved_without_cli_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            profile = root / "reader_profile.json"
            source.write_text("# Chapter\n\nA passage with body text.\n", encoding="utf-8")
            profile.write_text(
                json.dumps(
                    {
                        "reader_id": "profile-user",
                        "preferred_language": "en",
                        "goal": "custom goal",
                        "background": [],
                        "constraints": [],
                        "interests": [],
                        "use_cases": [],
                        "available_time": "unknown",
                        "preferred_depth": "normal",
                        "personalization": {
                            "mode": "off",
                            "use_reader_context": False,
                            "decision_source": "profile",
                            "notes": "profile disables context",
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
                ),
                encoding="utf-8",
            )
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir, "--profile", str(profile))

            reader_profile = json.loads((out_dir / "reader_profile.json").read_text(encoding="utf-8"))
            self.assertEqual(reader_profile["personalization"]["mode"], "off")
            self.assertEqual(reader_profile["personalization"]["decision_source"], "profile")
            self.assertFalse(reader_profile["personalization"]["use_reader_context"])

    def test_cli_personalization_overrides_profile(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            profile = root / "reader_profile.json"
            source.write_text("# Chapter\n\nA passage with body text.\n", encoding="utf-8")
            profile.write_text(
                json.dumps(
                    {
                        "reader_id": "profile-user",
                        "preferred_language": "en",
                        "goal": "custom goal",
                        "background": [],
                        "constraints": [],
                        "interests": [],
                        "use_cases": [],
                        "available_time": "unknown",
                        "preferred_depth": "normal",
                        "personalization": {
                            "mode": "off",
                            "use_reader_context": False,
                            "decision_source": "profile",
                            "notes": "profile disables context",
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
                ),
                encoding="utf-8",
            )
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir, "--profile", str(profile), "--personalization", "ask")

            reader_profile = json.loads((out_dir / "reader_profile.json").read_text(encoding="utf-8"))
            self.assertEqual(reader_profile["personalization"]["mode"], "ask")
            self.assertEqual(reader_profile["personalization"]["decision_source"], "cli")

    def test_title_only_source_fails_before_writing_invalid_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "title-only.md"
            out_dir = root / "workspace"
            source.write_text("# Only Title\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(PREPARE_SCRIPT), str(source), "--out", str(out_dir)],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("No readable text fragments were produced", result.stderr or result.stdout)
            self.assertFalse((out_dir / "source_index.json").exists())

    def test_long_punctuation_free_paragraph_obeys_max_chars(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            source.write_text("# Chapter\n\n" + ("x" * 1200) + "\n", encoding="utf-8")
            out_dir = root / "workspace"

            self.run_prepare(source, out_dir, "--max-chars", "500", "--unit-target-chars", "0")

            source_index = json.loads((out_dir / "source_index.json").read_text(encoding="utf-8"))
            lengths = [len(fragment["text"]) for fragment in source_index["fragments"]]
            self.assertEqual(lengths, [500, 500, 200])

    def test_explicit_hidden_source_root_is_scanned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / ".hidden-source"
            source_dir.mkdir()
            (source_dir / "book.md").write_text("# Chapter\n\nHidden source body.\n", encoding="utf-8")
            out_dir = root / "workspace"

            self.run_prepare(source_dir, out_dir)

            source_index = json.loads((out_dir / "source_index.json").read_text(encoding="utf-8"))
            self.assertEqual(source_index["document_count"], 1)
            self.assertEqual(source_index["documents"][0]["relative_path"], "book.md")

    def test_validator_rejects_invalid_collection_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "book.md"
            source.write_text("# Chapter\n\nA passage.\n", encoding="utf-8")
            out_dir = root / "workspace"
            self.run_prepare(source, out_dir)

            source_index_path = out_dir / "source_index.json"
            source_index = json.loads(source_index_path.read_text(encoding="utf-8"))
            source_index["collection_type"] = "papers"
            source_index_path.write_text(json.dumps(source_index, ensure_ascii=False), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(VALIDATE_SCRIPT), str(out_dir)],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("source_index.collection_type is invalid", result.stdout)

    def test_normalization_helpers_are_explicit(self) -> None:
        module = load_prepare_module()
        self.assertEqual(module.MATERIAL_TYPE_ALIASES["series"], "book")
        self.assertEqual(module.COLLECTION_TYPE_ALIASES["series"], "book_series")
        self.assertEqual(module.MATERIAL_TYPE_ALIASES["papers"], "paper")
        self.assertEqual(module.COLLECTION_TYPE_ALIASES["papers"], "paper_collection")


if __name__ == "__main__":
    unittest.main()
