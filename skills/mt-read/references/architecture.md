# MT Read Internal Architecture

Use this reference when designing, extending, or implementing the MT Read workflow.

## System Model

MT Read has six internal capabilities:

1. Source indexing
   - Split source material into stable fragments.
   - Preserve chapter, heading, paragraph order, and original text.
   - Every downstream artifact must cite `source_id`.

2. Reader modeling
   - Capture goal, background, preferred language, time budget, and known/unknown concepts.
   - Update the model after each answer.

3. Knowledge preparation
   - Generate prerequisite concepts before reading.
   - Label each concept as required, helpful, optional, or external context.
   - Tie required/helpful concepts to the source IDs they unlock.

4. Reading graph
   - Convert sections into coherent reading-unit nodes.
   - Bundle adjacent short fragments when a single fragment is too small for a meaningful tutoring turn.
   - Add concept and prerequisite edges.
   - Recommend a nonlinear order based on readiness and leverage.

5. Interactive tutoring
   - Present source excerpts, annotations, and one Socratic question.
   - Wait for the user's answer before giving full interpretation unless the user asks for it.

6. Export
   - Write reports, concept notes, and book/chapter notes.
   - Use source IDs so users can trace every insight back to the original text.

## Recommended Workspace

```text
workspace/
├── source_index.json
├── reader_profile.json
├── collection_map.json
├── collection_map.seed.json
├── book_map.seed.json
├── reading_graph.json
├── reading_graph.seed.json
├── session_state.json
├── reports/
│   ├── chapter-<id>.md
│   └── book-report.md
└── knowledge_base/
    ├── Books/<Book Title>/index.md
    ├── Books/<Book Title>/chapter-<id>.md
    └── Concepts/<Concept>.md
```

## Agent Boundaries

- Deterministic scripts can index source text and create seed files.
- Keep source indexing granular and stable; make tutoring efficient by grouping fragments in the reading graph rather than deleting source anchors.
- The agent is responsible for interpretation, prioritization, question generation, evaluation, and report writing.
- Future apps should call the same protocol instead of embedding product-specific assumptions in the skill.
- Folder-based materials should be treated as one learning collection first, then as individual documents.

## Provider Independence

Do not assume a specific LLM provider. If implementation code later needs a model, isolate it behind a `ModelGateway` with these operations:

- `annotate_fragment(fragment, reader_profile)`
- `generate_prerequisites(source_index, reader_profile)`
- `rank_next_nodes(reading_graph, session_state)`
- `evaluate_answer(question, answer, rubric, source_fragments)`
- `write_report(completed_units, reader_profile)`
