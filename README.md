# MT Read

一个本地优先、来源可追溯的 AI 非线性阅读 Skill。它把 Markdown/TXT 书籍、论文、手册、课程和资料文件夹整理成结构化阅读工作区，支持全局导读、个性化阅读路径、苏格拉底式问答、理解检测和知识库沉淀。

MT Read is a local-first skill and deterministic preparation workflow for AI-assisted nonlinear reading. It turns Markdown or plain-text books, papers, manuals, course notes, essays, transcripts, or mixed source folders into a source-grounded workspace that an agent can use for reading maps, Socratic tutoring, comprehension checks, reports, and reusable notes.

MT Read is not an ebook reader and does not call an LLM during preparation. The scripts only index local text and create seed JSON files. Interpretation, tutoring, and report writing happen later through the `mt-read` skill.

## Highlights

- Local-first processing with no LLM calls during workspace preparation.
- Stable source IDs that keep questions, annotations, and reports traceable.
- Folder-level support for books, paper collections, manuals, courses, and mixed research material.
- Explicit opt-in personalization using a reader profile or local notes.
- Deterministic Python preparation and validation scripts with no runtime dependencies.

## Status

Alpha. The direct ingestion formats are Markdown, `.markdown`, and plain text. Convert PDF, EPUB, DOCX, slides, or scans to Markdown/TXT before using this project.

## Quickstart

1. Put reading material in a project folder under `books/`.

```text
books/
└── my-reading-project/
    ├── chapter-01.md
    └── chapter-02.md
```

2. Prepare a workspace.

```bash
python3 skills/mt-read/scripts/mt_read_prepare.py books/my-reading-project
```

This creates:

```text
.mt-read-workspaces/my-reading-project/
├── source_index.json
├── reader_profile.json
├── collection_map.seed.json
├── book_map.seed.json
├── reading_graph.seed.json
├── session_state.json
├── reports/
└── knowledge_base/
```

3. Validate the workspace.

```bash
python3 skills/mt-read/scripts/validate_workspace.py .mt-read-workspaces/my-reading-project
```

4. Use the generated workspace with the `mt-read` skill.

## Personalization

Personal context is optional and explicit.

Default behavior is `ask`: the first session should ask before using profile material.

```bash
python3 skills/mt-read/scripts/mt_read_prepare.py books/my-reading-project \
  --personalization ask
```

To opt in and copy a local profile into the workspace:

```bash
python3 skills/mt-read/scripts/mt_read_prepare.py books/my-reading-project \
  --personalization on \
  --reader-info /path/to/profile.md
```

To disable personal context:

```bash
python3 skills/mt-read/scripts/mt_read_prepare.py books/my-reading-project \
  --personalization off
```

When personalization is `off`, agents must not read or apply `reader_context.md`, even if an old file exists.

## CLI

```bash
python3 skills/mt-read/scripts/mt_read_prepare.py SOURCE [options]
```

Common options:

- `--out PATH`: choose the output workspace directory.
- `--title TITLE`: override the collection title.
- `--author NAME`: set the source author or collection owner.
- `--language LANG`: override detected source language.
- `--kind KIND`: hint material type. Supported values include `book`, `series`, `paper`, `papers`, `manual`, `course`, and `mixed`.
- `--max-chars N`: maximum characters per source fragment.
- `--unit-target-chars N`: target size for grouped reading units.
- `--unit-max-chars N`: soft maximum size for grouped reading units.

## Repository Layout

```text
skills/mt-read/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── architecture.md
│   ├── output-schemas.md
│   └── reading-protocol.md
└── scripts/
    ├── mt_read_prepare.py
    └── validate_workspace.py

books/
└── README.md

tests/
├── test_prepare_workspace.py
└── tools/
```

## Testing

Run the standard-library test suite:

```bash
python3 -m unittest discover -s tests
```

Run syntax checks without writing pycache into a user cache directory:

```bash
PYTHONPYCACHEPREFIX=/tmp/mt-read-pycache python3 -m py_compile \
  skills/mt-read/scripts/mt_read_prepare.py \
  skills/mt-read/scripts/validate_workspace.py
```

## Data And Copyright

Do not commit private reading material, generated workspaces, or `reader_context.md`. The project-level `.gitignore` excludes `books/**` except `books/README.md` and excludes generated workspace directories.

Operate on material you have the right to use. MT Read preserves source references and quotes only the minimum passage needed for learning.
