# MT Read Output Schemas

Use this reference when creating or validating MT Read files.

## source_index.json

```json
{
  "title": "Book or chapter title",
  "author": "optional",
  "language": "auto|en|zh-CN|...",
  "collection_type": "book|book_series|paper|paper_collection|manual|manual_collection|course|course_collection|mixed_collection",
  "created_at": "2026-06-16T00:00:00Z",
  "source_root": "/path/to/books/my-reading",
  "document_count": 1,
  "documents": [
    {
      "document_id": "d001",
      "title": "Document title",
      "path": "/absolute/path/to/file.md",
      "relative_path": "file.md",
      "suffix": ".md",
      "language": "en",
      "material_type": "book|paper|manual|course|mixed"
    }
  ],
  "unsupported_files": ["paper.pdf"],
  "fragments": [
    {
      "source_id": "d001.s001",
      "document_id": "d001",
      "document_title": "Document title",
      "source_path": "file.md",
      "chapter": "Chapter heading",
      "heading": "Local heading",
      "source_type": "primary_text|metadata|translator_or_editor_material|reference_material",
      "position": 1,
      "document_position": 1,
      "text": "Original source text."
    }
  ]
}
```

## reader_profile.json

```json
{
  "reader_id": "local-user",
  "preferred_language": "zh-CN",
  "goal": "What the reader wants from this text",
  "background": [],
  "constraints": [],
  "interests": [],
  "use_cases": [],
  "available_time": "unknown",
  "preferred_depth": "overview|normal|deep|scholarly|unknown",
  "personalization": {
    "mode": "ask|on|off",
    "use_reader_context": false,
    "decision_source": "default|cli|user_prompt|profile",
    "notes": "Whether recommendations may use personal context."
  },
  "reader_context": {
    "path": "optional/path/to/whoami.md",
    "format": "markdown|txt|json|unknown",
    "summary": "Short reading-relevant summary extracted by the agent.",
    "signals": {
      "current_projects": [],
      "interests": [],
      "background": [],
      "constraints": [],
      "recommendation_implications": []
    }
  },
  "known_concepts": [],
  "unknown_concepts": []
}
```

## reader_context.md

Optional local copy of a user-provided personal profile, `whoami.md`, or notes file. Keep this file in the MT Read workspace only when the user provides it or passes `--reader-info`.

Do not read or apply this file when `reader_profile.personalization.mode` is `off`.

```markdown
# Reader Context

Source path: /path/to/whoami.md

<verbatim or lightly normalized local reader context>
```

## collection_map.json

Use for book-length, folder-based, or long-form sources before the first reading question.

```json
{
  "title": "Book title",
  "collection_type": "book|book_series|paper|paper_collection|manual|manual_collection|course|course_collection|mixed_collection",
  "source_root": "/path/to/books/my-reading",
  "documents": [
    {
      "document_id": "d001",
      "title": "Document title",
      "relative_path": "chapter-01.md",
      "language": "en",
      "material_type": "book"
    }
  ],
  "unsupported_files": [],
  "sections": [
    {
      "section_id": "sec0001",
      "document_id": "d001",
      "document_title": "Document title",
      "source_path": "chapter-01.md",
      "title": "Book I",
      "source_ids": ["d001.s001", "d001.s120"],
      "source_type": "primary_text",
      "role": "Opens the problem and tests common definitions.",
      "difficulty": 3,
      "why_read": "Gives the problem the rest of the book tries to solve.",
      "postpone_if": "Reader only wants the Cave or the Form of the Good first."
    }
  ],
  "recommended_paths": [
    {
      "path_id": "core_argument_first",
      "for_reader": "Reader wants the main argument efficiently.",
      "order": ["sec0001", "sec0002", "sec0004"]
    }
  ]
}
```

`book_map.seed.json` may exist as a backward-compatible alias for `collection_map.seed.json`.

## reading_graph.json

```json
{
  "nodes": [
    {
      "node_id": "n001",
      "source_ids": ["d001.s001", "d001.s002", "d001.s003"],
      "source_id_range": ["d001.s001", "d001.s003"],
      "fragment_count": 3,
      "document_id": "d001",
      "document_title": "Document title",
      "source_path": "chapter-01.md",
      "title": "Unit title",
      "source_type": "primary_text",
      "text_length": 420,
      "concepts": ["concept"],
      "difficulty": 2,
      "prerequisites": [],
      "profile_fit": "Why this node fits or does not fit the current reader.",
      "reader_context_signals": ["current project", "interest", "background clue"],
      "recommended_reason": "Why this unit belongs here"
    }
  ],
  "edges": [
    {
      "from": "n001",
      "to": "n002",
      "type": "prerequisite|concept_dependency|review"
    }
  ],
  "recommended_order": ["n001", "n002"]
}
```

## Reading Unit

```json
{
  "unit_id": "n001",
  "why_now": "Why this unit is next for this reader.",
  "prerequisite_pack": [
    {
      "term": "Term needed now",
      "explanation": "Short reader-language explanation.",
      "source_ids": ["d001.s001"],
      "context_type": "source_inferred|external_context"
    }
  ],
  "source_excerpt": {
    "source_ids": ["d001.s001", "d001.s002"],
    "original": "Original-language excerpt. May combine adjacent fragments into one coherent teaching window.",
    "reader_language_rendering": "Reader-language rendering placed immediately below the original."
  },
  "plain_explanation": "What this excerpt is doing in the argument.",
  "annotations": {
    "concepts": [],
    "argument_role": "definition|objection|example|analogy|conclusion|transition",
    "hidden_assumptions": [],
    "prerequisites": []
  },
  "socratic_question": "One focused question placed last in the user-facing message.",
  "expected_understanding": "What a good answer should preserve."
}
```

## session_state.json

```json
{
  "current_node": "n001",
  "completed_nodes": [],
  "scores": {},
  "review_queue": [],
  "open_questions": [],
  "notes_created": []
}
```

## Assessment Record

```json
{
  "node_id": "n001",
  "question": "Question asked to the reader",
  "answer": "Reader answer",
  "internal_scores": {
    "source_fidelity": 4,
    "conceptual_accuracy": 3,
    "argument_completeness": 4,
    "transfer_ability": 2
  },
  "visible_feedback": "Natural source-grounded feedback shown to the reader without a rigid scorecard.",
  "private_feedback_notes": "Notes for later chapter summary.",
  "show_numeric_scores": false,
  "source_ids": ["d001.s001"],
  "next_action": "continue|review|bridge_prerequisite|report"
}
```

## Chapter Progress Summary

```json
{
  "chapter_id": "book_04",
  "completed_nodes": ["n001", "n002"],
  "understanding_patterns": {
    "strengths": ["source fidelity", "personal transfer"],
    "weak_spots": ["argument completeness"],
    "recurring_confusions": []
  },
  "score_summary": {
    "source_fidelity": "solid",
    "conceptual_accuracy": "developing",
    "argument_completeness": "needs review",
    "transfer_ability": "strong"
  },
  "next_recommendation": "continue|review|bridge_prerequisite|switch_path"
}
```

## Chapter Report Template

```markdown
# <Chapter Title> Reading Report

## Reader Goal

<Goal and why this chapter mattered.>

## Core Ideas

- <Claim> (`source_id`)

## Argument Map

<Premises, contrasts, conclusions, and dependencies.>

## Personal Understanding

<What the reader now understands, in their language.>

## Remaining Confusions

- <Question or weak area>

## Next Path

- <Recommended next unit and reason>
```

## Concept Note Template

```markdown
# <Concept>

## Working Definition

<Definition grounded in the source.>

## Source Anchors

- `<source_id>`: <minimal excerpt or paraphrase>

## Related Concepts

- <Concept>

## Reuse

<How this concept can be reused in future thinking or writing.>
```
