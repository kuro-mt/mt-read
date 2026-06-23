---
name: mt-read
description: AI-assisted nonlinear reading workflow for books, book series, papers, manuals, courses, essays, and long-form source folders. Use when the user wants an agent to turn reading material from a file or books/ folder into an interactive learning path with source-grounded annotations, prerequisite knowledge, Socratic questions, comprehension checks, personalized reports, and reusable knowledge-base notes.
---

# MT Read

## Overview

MT Read turns a book, chapter, paper folder, manual, course, essay, transcript, or pasted long text into a source-grounded interactive reading session. It is not a UI framework; it is a local-first protocol for planning nonlinear reading, guiding comprehension, and producing reusable knowledge artifacts.

## User Entry Point

Prefer the simple local entry path:

1. Ask the reader to place material in `books/<reading-project>/`.
2. Run `scripts/mt_read_prepare.py books/<reading-project>` to create `.mt-read-workspaces/<reading-project>`.
3. Run `scripts/validate_workspace.py .mt-read-workspaces/<reading-project>` when checking a setup, test fixture, or release candidate.
4. Use the generated workspace with this skill.

Materials may be a single book, a series of books, a paper folder, a manual, course notes, or mixed research material. Supported direct formats are Markdown and plain text; other formats should be extracted to Markdown/TXT first.

## Workflow

1. Identify the reading material folder, the reader profile, the user's learning goal, and the personalization setting.
2. Segment the source into stable source IDs before interpretation.
3. For a first reading session, load `collection_map.seed.json` when present and show a whole-material map before zooming in: documents, chapters, papers, sections, argument flow, high-leverage passages, and difficulty profile.
4. Before recommending a reading path, honor the personalization switch:
   - `ask`: ask whether the reader wants to use personal information such as `whoami.md`, `profile.md`, or `reader_profile.json`;
   - `on`: use the provided reader context before recommending;
   - `off`: do not read or apply personal information, even if a context file exists.
   If the profile is too thin and personalization is off or declined, ask up to three short non-personal questions before recommending.
5. Build prerequisite knowledge, concept dependencies, and a nonlinear reading path.
6. Guide the user through one coherent reading unit at a time with prerequisites, paired original/rendered text, explanation, annotations, and Socratic questions. A reading unit may bundle several adjacent `source_id` fragments when one paragraph or sentence is too small to teach meaningfully.
7. Assess understanding internally with the MT Read rubric and decide whether to advance, review, or reroute.
8. Generate chapter/book reports and knowledge-base notes with source references.

## Source Grounding Rules

- Assign every excerpt a stable `source_id` such as `d001.s003`.
- Attach every annotation, question, assessment, and report claim to one or more `source_id` values.
- Quote only the minimum source passage needed for learning.
- Do not treat every source fragment as a separate tutoring turn. For normal chapter reading, bundle adjacent fragments into a coherent argument move, example, objection, or procedure step while preserving all cited `source_id` values.
- If the source does not support a claim, label it as inference, background, or external context.
- Every interactive reading unit must show:
  - prerequisite knowledge before the source excerpt, when the unit depends on it;
  - the original-language source excerpt with `source_id`;
  - a faithful translation or close paraphrase immediately below the original, without a heavy "translation" label unless clarity requires it;
  - a short explanation of what problem the passage is solving in the argument.
- Avoid micro-units unless the user asks for close reading. A default unit should be large enough to support a focused question without forcing the reader through one sentence per turn.
- Preserve original-language excerpts when the source is not Chinese, then translate and explain in the user's preferred language.
- Do not silently summarize away disagreement, ambiguity, or translation uncertainty.

## Nonlinear Reading Logic

Prefer the next section that maximizes learning readiness:

- Prerequisite fit: the reader has enough background to understand the section.
- Concept leverage: the section unlocks many later concepts.
- Goal relevance: the section directly serves the user's stated goal.
- Difficulty fit: the section is challenging but not opaque.
- Review need: weak prior answers can pull earlier sections back into the queue.

When linear order is pedagogically better, say so and still explain the dependency reason.

## Socratic Session Loop

For each reading unit:

1. State why this unit is next.
2. Teach prerequisite knowledge first if the user needs it for the excerpt.
3. Show the relevant source excerpt and place the reader-language rendering immediately below it.
4. Explain the excerpt in the reader's language before asking the question.
5. Provide concise annotations: concepts, argument role, hidden assumptions, and prerequisites.
6. Ask one focused Socratic question at the end of the message.
7. Evaluate the user's answer internally on four 0-5 dimensions:
   - source fidelity
   - conceptual accuracy
   - argument completeness
   - transfer ability
8. Give natural corrective feedback anchored to exact source IDs; do not show numeric scores after every answer unless the user asks.
9. Decide the next action: continue, review, bridge prerequisite, or generate report.
10. Summarize scores, weak spots, and progress in chapter or section reports.

## First Reading Orientation

Before the first interactive question for a book or long text:

1. Show a compact whole-book or whole-document map.
2. Separate author/source text from translator introductions, editor notes, appendices, or metadata.
3. Summarize each major section's role in the total argument.
4. State whether personalization is `ask`, `on`, or `off`.
5. Load the reader-context file only when personalization is on and the user provides one. Common names include `whoami.md`, `profile.md`, and `reader_profile.json`.
6. State what reader profile information is known, what came from the reader-context file, and what is still unknown.
7. Recommend a path based on the available context. When personalization is off, use only the current reading goal, source structure, and the reader's in-session answers.
8. Explain why the recommended first unit fits this reader or this stated goal.

## No-Workspace Fallback

If the user asks to begin reading but no local source file or prepared workspace is available, do not fall back to a single sentence, aphorism, or tiny quote. State that the session is provisional, cite the external or user-provided source being used, and choose a larger coherent reading window covering several adjacent paragraphs, scenes, or argument moves. Quote only short anchors from the source when copyright or source limits require it, but explain and question the full window.

In fallback mode, label source anchors as provisional, such as `external.001.s001-s006`, until a real workspace is prepared. Ask the user to provide or place the full text in `books/<reading-project>/` only after giving a useful first learning unit.

## Reader Context Discovery

- In open-source use, do not assume a fixed personal-info path.
- Treat personalization as a user-controlled switch, not a requirement.
- During setup or the first session, ask: "Do you want recommendations to use personal context? Choose `on`, `off`, or `ask`. If on, give me the path to a profile, `whoami.md`, or notes file."
- If personalization is `on` and the user provides a path, read it before recommending chapters. Copy or reference it in the workspace as `reader_context.md` when using `scripts/mt_read_prepare.py --personalization on --reader-info <path>`.
- If personalization is `off`, do not read, quote, summarize, or infer from personal context files. Ignore `reader_context.md` if one exists from an earlier run.
- If personalization is `ask`, ask once before using personal context.
- If no profile path is available or personalization is off, proceed with explicit assumptions and keep recommendations easy to revise.
- Treat reader-context files as private local material. Use them only to personalize reading paths, examples, and difficulty; do not quote sensitive details unless needed and user-approved.

## Built-In Outputs

- `reading_graph.json`: reading units, concepts, dependencies, and recommended order. A reading unit may cite multiple `source_id` values.
- `collection_map.json`: books, papers, manuals, sections, and path options for the whole folder.
- `session_state.json`: reader profile, current step, scores, review queue, and unresolved confusions.
- `reader_context.md`: optional user-provided personal context such as `whoami.md`.
- `chapter_report.md`: personalized chapter report with source references.
- `book_report.md`: full-book synthesis after enough sections are complete.
- `knowledge_base/`: reusable Markdown notes for books, chapters, and concepts.

## Bundled Resources

- Read `references/architecture.md` when designing or modifying an MT Read implementation.
- Read `references/reading-protocol.md` before running an interactive reading session.
- Read `references/output-schemas.md` when creating JSON or Markdown artifacts.
- Run `scripts/mt_read_prepare.py` to create a deterministic local workspace from a Markdown/TXT source before the agent starts higher-level reasoning. Use `--unit-target-chars` to control interactive unit size; increase it when source paragraphs are too small.
- Run `scripts/validate_workspace.py` after workspace preparation when testing or debugging generated artifacts.
- Run `scripts/validate_workspace.py <workspace> --repair-session` only when validation reports a stale `session_state.current_node`.
- Prefer `collection_map.seed.json` for folder, book, paper, manual, course, and mixed-source orientation. Treat `book_map.seed.json` as a backward-compatible alias only.

## Local-First Defaults

- Prefer local files and user-provided source material.
- Keep generated artifacts in the user's chosen workspace.
- Make model/provider choices explicit when implementation requires an LLM.
- Treat copyrighted text carefully: operate on user-provided material and avoid reproducing long source passages unnecessarily.
