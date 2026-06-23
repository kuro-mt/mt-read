# MT Read Open Source Audit

Date: 2026-06-23

## Executive Summary

MT Read has a coherent skill-level concept and a usable deterministic workspace preparation flow. It is not yet ready to publish as a polished GitHub project.

The current code can index Markdown/TXT reading material, create stable source IDs, generate seed maps and reading graphs, preserve explicit personalization controls, and validate prepared workspaces. A fresh run against the bundled Hongloumeng sample completed successfully and validated.

Before publishing, the project needs a proper repository shell: top-level README, LICENSE, .gitignore, install/run instructions, test harness, CI, sample data policy, and cleanup of generated/private/local files. It should also fix a schema drift around `collection_type`.

## Current Strengths

- Clear skill purpose: local-first, source-grounded nonlinear reading for books, papers, manuals, courses, and mixed folders.
- Good user mental model: put materials under `books/<reading-project>/`, prepare a workspace, then read from `.mt-read-workspaces/<reading-project>`.
- Deterministic preparation script: no model dependency for indexing and seed generation.
- Useful grounding contract: stable `source_id` values flow through fragments, reading units, maps, questions, reports, and notes.
- Personalization is explicit: `ask`, `on`, and `off` are documented and represented in `reader_profile.json`.
- Workspace validator exists and catches missing files, stale current nodes, invalid source IDs, thin reading units, and personalization inconsistencies.

## Functional Completeness

Ready enough for a public alpha:

- Markdown/TXT folder ingestion.
- Single-file ingestion.
- Recursive folder scan with ignored generated/cache directories.
- Seed files:
  - `source_index.json`
  - `reader_profile.json`
  - `collection_map.seed.json`
  - `book_map.seed.json`
  - `reading_graph.seed.json`
  - `session_state.json`
- Validation script.
- Skill docs and protocol references.

Not complete enough for a mature open-source release:

- No top-level README or quickstart.
- No top-level LICENSE.
- No project-local `.gitignore`.
- No install script, packaging config, or CLI entry point.
- No automated test suite, only helper scripts and a saved result fixture.
- No CI.
- No documented sample-data licensing policy.
- No native PDF/EPUB/DOCX ingestion despite broad user-facing language; docs correctly say direct support is Markdown/TXT only, but README should make this very visible.

## Bugs And Risks

### P1: `collection_type` schema drift

The CLI accepts `--kind` values `series`, `papers`, and `mixed`, and `infer_collection_type()` returns any requested kind directly. The schema docs instead describe values such as `book_series`, `paper_collection`, and `mixed_collection`.

Observed example:

```text
python3 skills/mt-read/scripts/mt_read_prepare.py books/.../chapter-001.md --kind papers
```

The generated `source_index.json` contains:

```json
"collection_type": "papers"
```

This is inconsistent with `references/output-schemas.md`.

Recommended fix:

- Normalize CLI aliases before writing artifacts:
  - `series` -> `book_series`
  - `papers` -> `paper_collection`
  - `mixed` -> `mixed_collection`
- Add validator checks for `source_index.collection_type` and `collection_map.seed.json.collection_type`.

### P2: Open-source repo currently contains publish-unfriendly files

Current project files include:

- `.DS_Store`
- `tests/.DS_Store`
- `books/hongloumeng-wikisource/*.md`
- `tests/results/hongloumeng-wikisource-27/*.json`

The Hongloumeng sample may be acceptable if license provenance is documented, but it should not live in `books/` as if it were user-owned material. Generated fixtures should be either intentionally kept under `tests/fixtures/` with a short provenance note, or regenerated during tests.

Recommended fix:

- Delete `.DS_Store` files before publishing.
- Add a project-local `.gitignore`.
- Decide whether sample text is committed, minimized, or generated.
- If committed, add `NOTICE` or `tests/fixtures/README.md` explaining source and license.

### P2: No automated regression tests

The scripts compile and the current sample validates, but there is no test command that a contributor can run.

Recommended fix:

- Add `tests/test_prepare_workspace.py`.
- Use temporary directories.
- Cover:
  - single Markdown file
  - folder with nested Markdown/TXT
  - unsupported files are listed but skipped
  - personalization `off` removes stale `reader_context.md`
  - `--reader-info` creates `reader_context.md`
  - `--kind` aliases normalize correctly
  - validator fails on bad source IDs

### P2: Top-level onboarding is missing

The skill docs explain runtime behavior, but a GitHub visitor needs repository-level orientation.

Recommended top-level structure:

```text
mt-read/
├── README.md
├── LICENSE
├── .gitignore
├── pyproject.toml
├── books/
│   └── README.md
├── skills/
│   └── mt-read/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       ├── references/
│       └── scripts/
└── tests/
    ├── fixtures/
    ├── test_prepare_workspace.py
    └── tools/
```

### P3: `source_root` and document paths expose local absolute paths

Generated workspaces intentionally include local paths. That is fine for local-first use, but public fixtures should not include a personal machine path.

Recommended fix:

- Do not commit generated user workspaces.
- For committed fixtures, regenerate under a neutral path in tests or scrub absolute paths.

## GitHub Boundary

The parent repository currently ignores the whole `mt-read/` directory. That is good for separating it from the user's main workspace.

Recommended publishing workflow:

```bash
cd "/Users/mt/Desktop/Artificial Intelligence/mt-read"
git init
git add README.md LICENSE .gitignore pyproject.toml skills tests books/README.md
git commit -m "Initial open-source MT Read skill"
```

Do not add:

- `.DS_Store`
- `.mt-read-workspace/`
- `.mt-read-workspaces/`
- arbitrary user material under `books/**`
- generated local reading workspaces
- private `reader_context.md` files

## Verification Performed

Commands run from `/Users/mt/Desktop/Artificial Intelligence`:

```bash
PYTHONPYCACHEPREFIX=/private/tmp/mt-read-pycache python3 -m py_compile \
  mt-read/skills/mt-read/scripts/mt_read_prepare.py \
  mt-read/skills/mt-read/scripts/validate_workspace.py \
  mt-read/tests/tools/fetch_hongloumeng_wikisource.py \
  mt-read/tests/tools/clean_hongloumeng_download.py

python3 mt-read/skills/mt-read/scripts/validate_workspace.py \
  mt-read/tests/results/hongloumeng-wikisource-27

python3 mt-read/skills/mt-read/scripts/mt_read_prepare.py \
  mt-read/books/hongloumeng-wikisource \
  --out /private/tmp/mt-read-open-source-audit

python3 mt-read/skills/mt-read/scripts/validate_workspace.py \
  /private/tmp/mt-read-open-source-audit
```

Results:

- Python compile check passed after redirecting pycache to `/private/tmp`.
- Existing saved Hongloumeng workspace passed validation with one compatibility warning for `book_map.seed.json`.
- Fresh Hongloumeng preparation completed:
  - 27 documents
  - 723 fragments
  - 183 reading units
- Fresh workspace passed validation with the same compatibility warning.

## Recommended Next Steps

1. Fix `collection_type` normalization and add validator coverage.
2. Add top-level `README.md`, `LICENSE`, `.gitignore`, and `pyproject.toml`.
3. Move or reduce sample material into `tests/fixtures/` with provenance.
4. Add pytest-based regression tests.
5. Initialize a Git repository inside `mt-read/`, not in the parent workspace.
6. Publish as alpha until PDF/EPUB/DOCX ingestion, richer tests, and CI are added.
