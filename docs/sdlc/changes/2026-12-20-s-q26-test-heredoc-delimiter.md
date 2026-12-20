# A browser hunter's test heredoc ends only at a per-run delimiter

## Why

**Request (verbatim):** Q-026 — "Fix the review tickets from 2026-12-20-m-q20-draft-heredoc-delimiter: stop the browser hunter from writing bh-repro.spec.ts through the fixed <<'BH_TEST_END' heredoc that page text can cut early (agents/bug-hunter.md:62; security S2, code C2), and make commands/hunt.md step 2 say to save a hunter's draft to $RUN/drafts/ with the Write tool instead of a fixed-delimiter heredoc (code C3)."

In browser mode the hunter writes its Playwright test with `cat > bh-repro.spec.ts <<'BH_TEST_END'` in its own shell (`agents/bug-hunter.md:62`). The test asserts what a page shows, so it quotes page text the target chose. A page that shows a line `BH_TEST_END` ends the heredoc early when the hunter copies it in, and every line after it runs as a command in the hunter's shell. Only the rule "no line of the test equal to `BH_TEST_END`" stands in the way, and it relies on the agent noticing. `drafts.py check` refuses such a draft, but only afterwards, after the commands have already run. This is the same cause as M-2, fixed for the draft heredoc in 2026-12-20-m-q20-draft-heredoc-delimiter.

C3: `/hunt` step 3.4 (named step 2 in the ticket) says "Write each draft to `$RUN/drafts/<part>-<n>.md`" without saying how. Written through a shell heredoc with a fixed end line, a draft that quotes a target could cut it the same way, in the session's own shell.

**Bug:** S2 / C2. Proof: `tests/test_q20_draft_delimiter.py › test_a_target_end_line_cannot_cut_the_heredoc` shows that a fixed end line inside quoted text runs the next line as a command, and that a `drafts.py delimiter` end line doesn't. Root cause: the test heredoc's end line is a fixed, public word, and the test's text is partly chosen by the target.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| `/hunt` gives each browser hunter its own `TEST_END`, a fresh `drafts.py delimiter` line, and the hunter writes its test with `<<'<TEST_END>'`; with no `TEST_END` in its prompt it writes no test and lists the suspect under DROPPED | Giving the hunter the Write tool | Write has no path limit, so the hunter could change `REPO`; `tests/test_plugin_files.py` keeps agents read-only. |
| A separate `TEST_END`, not the hunter's `DRAFT_END` | Reusing `DRAFT_END` for both heredocs | The hunter is told never to write `DRAFT_END` anywhere but its draft heredoc, and a browser hunter on a run without `--reference` gets no `DRAFT_END`. |
| The draft's own step 3 keeps `<<'BH_TEST_END'` | Putting the per-run value in the draft | The draft is run by a verifier and later by people; `drafts.py check` already checks that heredoc (exactly one `BH_TEST_END` line) before anyone runs it, and refuses any line of the delimiter's form, so a leaked `TEST_END` fails the check. |
| `/hunt` step 3.4 saves each draft with the Write tool, never a shell heredoc | A per-run delimiter for the session too | The session has the Write tool. A file written by Write never passes through a shell. |

No code changes: `drafts.py delimiter` and `check` already do what this needs.

## Acceptance criteria

- **AC-001** `agents/bug-hunter.md` tells a browser hunter to write `bh-repro.spec.ts` with a heredoc ending at the `TEST_END` it was given (`<<'<TEST_END>'`), never `<<'BH_TEST_END'` in its own shell, never to write that value anywhere else, and with no `TEST_END` to write no test and list the suspect under DROPPED.
- **AC-002** `commands/hunt.md`'s browser mode tells `/hunt` to give each browser hunter its own `TEST_END`, a fresh `drafts.py delimiter` line.
- **AC-003** `commands/hunt.md` step 3.4 tells `/hunt` to write each draft to `$RUN/drafts/` with the Write tool, never through a shell heredoc.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q26_test_delimiter.py › test_browser_hunter_ends_its_test_at_its_own_delimiter | `uv run pytest tests/test_q26_test_delimiter.py::test_browser_hunter_ends_its_test_at_its_own_delimiter` |
| AC-002 | tests/test_q26_test_delimiter.py › test_hunt_gives_each_browser_hunter_a_delimiter | `uv run pytest tests/test_q26_test_delimiter.py::test_hunt_gives_each_browser_hunter_a_delimiter` |
| AC-003 | tests/test_q26_test_delimiter.py › test_hunt_saves_drafts_with_the_write_tool | `uv run pytest tests/test_q26_test_delimiter.py::test_hunt_saves_drafts_with_the_write_tool` |

## Must never break

- `drafts.py check` still needs exactly one `BH_TEST_END` line in a browser draft's test heredoc, and still refuses a line of the `BH_DRAFT_END` form.
- Agents stay read-only (`tests/test_plugin_files.py`): no Write or Edit tool for the hunter.
- The reference hunter's `DRAFT_END` rules (2026-12-20-m-q20-draft-heredoc-delimiter) are unchanged.
- These are prompt rules: the agent following them is best effort, and the delimiter only makes a cut impossible when it is followed.

## Out of scope

- Other heredocs a hunter writes from repo or target text (stub scenarios, input files): not named by the tickets.
- A tool-level path limit for agents.

## Review

- Fired: security (`Risk: high`). Code review: no trigger (`## Public Surface` is none). UI: no trigger.
- Round 1: security (`sdlc:code-reviewer`, opus) → `security-r1.md` → PASS. Both open questions hold: page text can't cut the hunter's test heredoc when it ends at its own `TEST_END`, and with no `TEST_END` the hunter writes no test (fails closed).
- Tickets, filed in `docs/sdlc/todo.md` (on `scripts/drafts.py`, which this change didn't touch): S1 medium (the `BH_TEST_END` count only fires on the exact `<<'BH_TEST_END'` opener), S2 medium unconfirmed (a fence and `## ` line inside the test may end the Steps section early).
- S3 (process): the branch started behind origin/main's #84; fast-forwarded onto it before Ship and the full suite run again.
- Lessons filed: none.
