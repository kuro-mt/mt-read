# MT Read Reading Protocol

Use this reference before running an interactive reading session.

## Session Setup

1. Load `source_index.json`.
2. Load or create `reader_profile.json`.
3. Read `reader_profile.personalization.mode` before touching personal context:
   - `off`: do not load `reader_context.md`, even if it exists.
   - `on`: load `reader_context.md` or the configured personal context path when present.
   - `ask`: ask the reader whether to use personal context before loading it.
4. If personalization is on but no context file is present, ask for the path to a personal profile, `whoami.md`, or notes file before recommending a personalized path.
5. Load `reading_graph.seed.json` if present.
6. Load `collection_map.seed.json` if present. Create or update `collection_map.json` for books, series, paper folders, manuals, courses, or mixed long-form sources with:
   - major documents, books, chapters, papers, parts, or manual sections
   - each section's role in the total argument
   - famous, high-leverage, frequently referenced, or prerequisite passages
   - difficulty and prerequisite profile
   - whether the section is primary text, reference material, metadata, appendix, translator/editor material, or bibliography
7. Create or update `reading_graph.json` with:
   - coherent reading-unit nodes
   - adjacent `source_id` groups when individual fragments are too small
   - concept nodes
   - prerequisite edges
   - recommended order
   - difficulty estimate
   - profile-fit estimate
8. Create or update `session_state.json`.

## Reader Context

Reader context may be a structured `reader_profile.json` or an unstructured Markdown/TXT file such as `whoami.md`. Use it only when personalization is on or the reader explicitly opts in after being asked.

Personalization modes:

- `ask`: default for open-source use. Ask once before using personal context.
- `on`: use personal context when available, and ask for a path if missing.
- `off`: do not use personal context. Recommendations should be based only on source structure, stated reading goal, and in-session answers.

When using unstructured context:

- Extract only reading-relevant signals: language, goals, current projects, interests, background knowledge, constraints, preferred depth, and likely use cases.
- Keep the source path and a short summary in `reader_profile.json`.
- Use these signals to score `profile_fit` and recommend chapters.
- Do not expose private details unnecessarily. In user-facing output, summarize only the reason a path fits.
- If the context conflicts with the user's current stated goal, prefer the current stated goal and note the tension.

## First Reading Orientation

Before asking the first Socratic question for a new source or source folder, produce an orientation view:

- Whole-source map: show the major documents, books, chapters, papers, manual sections, or parts and how they fit together.
- Reader profile: state what is known about the reader and what is still unknown.
- Personalization switch: say whether personalization is `ask`, `on`, or `off`.
- Reader-context source: if personalization is on, say whether recommendations used a personal profile path, a `whoami.md`, a structured profile, or only assumptions. If off, say personal context was not used.
- Personalized recommendation: recommend where to start and what to skip or postpone for now.
- Path options: offer a small number of modes, such as core argument first, linear reading, prerequisite-first, famous passages, paper-to-paper dependency, manual quickstart, or scholarly introduction first.
- First unit preview: name the first unit, its source IDs, and why it fits this reader.

If the reader profile lacks goal, background, available time, or preferred depth, first check the personalization switch. In `ask`, ask whether the user wants to use a personal profile or `whoami` file. In `off`, ask up to three short non-personal questions only for missing information that affects the recommendation. If the user wants to proceed immediately, make a conservative recommendation and label the assumptions.

## No-Workspace Fallback

When no prepared workspace or local source file exists, still follow the granularity rules. Use a provisional source ID range and teach a coherent window, not a single line. The first fallback unit should cover several adjacent paragraphs, one scene, one argument move, or one setup-payoff sequence.

For external sources, quote only short anchors when source or copyright limits require it, then paraphrase the rest of the window and mark the anchor range as provisional. Tell the reader how to place the full text under `books/<reading-project>/` for a fully source-indexed session, but do not make that a blocker before giving the first useful unit.

## Prerequisite Knowledge Pack

Before reading a chapter or difficult unit, generate a short pack:

- Terms the reader must know now.
- Terms that can wait.
- Historical, technical, or conceptual context that prevents misunderstanding.
- Likely false friends: familiar terms that mean something narrower in this text.
- One-sentence reason each prerequisite matters.

Every prerequisite should cite source IDs when it is inferred from the text. External background should be labeled `external_context`.

Show only the prerequisites needed for the current unit, and place them before the source excerpt. Do not bury prerequisite teaching inside the later explanation.

## Choosing the Next Unit

Score candidate sections from 0-5:

- `readiness`: reader can understand enough of it now.
- `leverage`: unlocks later sections or concepts.
- `goal_fit`: helps the user's stated goal.
- `profile_fit`: fits the reader's background, use case, and preferred depth.
- `difficulty_fit`: challenging but not overwhelming.
- `review_urgency`: repairs weak prior answers.

Pick the highest-value unit. Explain the choice in one or two sentences.

## Reading Unit Granularity

Do not default to one sentence or one short paragraph per tutoring turn. A source fragment is an anchor, not necessarily a learning unit.

Prefer a coherent teaching window that contains enough adjacent source material to preserve one argument move, example, objection, procedure step, or result. For normal chapter reading, this often means several `source_id` values in one unit. Use smaller units only for dense close reading, formulas, definitions, poetry, legal clauses, or when the reader asks to slow down.

If the seed graph contains many primary nodes under 250 characters, merge nearby nodes from the same document, heading, and source type before tutoring or rerun preparation with a larger `--unit-target-chars`.

## Reading Unit Format

For each unit, produce:

- `unit_id`
- `why_now`
- `prerequisite_pack` when needed, before the excerpt
- `source_excerpt` with one or more `source_ids` and original-language text
- `reader_language_rendering` immediately below the original; avoid a loud "translation" label unless the source/translation distinction matters
- `plain_explanation` that explains what the passage is doing in the argument
- `annotations`
- `socratic_question` placed at the very end of the message
- `expected_understanding`

Keep annotations short. Do not answer the Socratic question for the user in the same message unless the user asks. Never ask an interactive question before the reader has seen the relevant original excerpt and translation/paraphrase.

## Socratic Question Types

Rotate question types:

- Restatement: "用自己的话复述这段在说什么。"
- Concept boundary: "这里的 X 和日常说的 X 有什么差别？"
- Argument role: "这一段在整条论证里承担什么作用？"
- Counterexample: "什么情况会让这句话失效？"
- Transfer: "把这个观点迁移到你的一个真实场景。"
- Source check: "原文哪一句支持你的判断？"

## Assessment Rubric

Assess each dimension from 0-5 internally:

- Source fidelity: answer stays faithful to the source.
- Conceptual accuracy: core terms are used correctly.
- Argument completeness: answer preserves cause, contrast, premise, or conclusion.
- Transfer ability: answer can apply the idea without distorting it.

Guidance:

- 0: absent or unsupported.
- 1: mostly wrong.
- 2: partially related but confused.
- 3: basically correct with gaps.
- 4: solid and source-grounded.
- 5: precise, complete, and transferable.

Default feedback style:

- Do not display the numeric score after every answer.
- Give natural, specific feedback: what the reader got, what is missing, and what to notice in the source.
- Store structured scores in `session_state.json` or an assessment record for later reporting.
- Show numeric scores only when the user asks, when debugging the skill, or in a chapter/section summary.
- In chapter summaries, report patterns rather than a stiff scorecard: strong source fidelity, weak transfer, recurring concept confusion, and so on.

## Reroute Rules

- If any score is below 3, add a review item.
- If source fidelity is below 3, return to source excerpt before moving on.
- If conceptual accuracy is below 3, insert a prerequisite bridge.
- If argument completeness is below 3, ask for the missing premise or relation.
- If transfer ability is below 3 but other scores are high, continue and schedule a later application question.

## Report Rules

Reports must include:

- What the reader understood.
- What changed in the reader's thinking.
- Key source-grounded claims.
- Remaining confusions.
- Next recommended reading path.
- Knowledge-base notes created or updated.
