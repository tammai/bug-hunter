# The hunter's draft heredoc ends only at a per-run delimiter

## Why

**Request (verbatim):** Q-020 — "Fix the review tickets left by 2026-12-19-l-q3-replay-departure-leftovers: stop the hunter's draft heredoc from running commands before the BH_DRAFT_END check (security M-2, code M5: a random delimiter per run, or a replay that reads the draft from stdin), then probe long non-ASCII paths behind a %25 layer in _leaves_base (code N3, unconfirmed)."

On a `/hunt --reference` run, the hunter writes its finding-v1 draft with `cat > "<SCRATCH>/draft.md" <<'BH_DRAFT_END'` (`agents/bug-hunter.md:99`). The draft quotes what the targets answered. A target that puts a line `BH_DRAFT_END` in a response ends the heredoc early, and every draft line after it runs as a shell command in the hunter's shell. `drafts.py check` (added in 2026-12-19-l-q3-replay-departure-leftovers) refuses such a draft, but only afterwards: the commands have already run. The owner wants the cut to be impossible, not only caught.

The second ticket, code N3, asked whether long non-ASCII paths behind a `%25` layer take extra decode rounds through `_leaves_base`'s Latin-1 child, so that a real path could hit `MAX_DECODES` (10) or `MAX_PATH_SPELLINGS` (64) and be refused.

**The user's words:** none asked; the queue row names both fixes for M-2, and the choice between them is settled by the code (Decisions).

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| `/hunt` gives each hunter its own delimiter, `DRAFT_END`, printed by a new `drafts.py delimiter`: `BH_DRAFT_END_` and 16 random hex digits (`secrets.token_hex(8)`). The hunter writes the heredoc with `<<'<DRAFT_END>'` and never puts that value anywhere else (not in a request, not in the draft). | A `replay` that reads the draft from stdin | Stdin still has to be fed by the hunter's shell, and the hunter has no Write tool (`tests/test_plugin_files.py` keeps agents read-only), so the draft would still pass through a heredoc with a fixed end line. Only an end line no target can know closes the hole. |
| The delimiter comes from a script, not a one-liner in `hunt.md` | `python3 -c 'import secrets…'` written in the command file | A script subcommand is tested (form and freshness); a one-liner in prose isn't. |
| One delimiter per hunter, generated at dispatch | One per run | Hunters of one run share `RUN`; per hunter costs nothing more and keeps one hunter's value out of another's prompt. |
| `drafts.py check` refuses a line that is `BH_DRAFT_END` or `BH_DRAFT_END_<hex>` once stripped | Passing the run's delimiter to `check` | Every delimiter has that form, so the check needs no new argument; it stays the second line behind the delimiter, as it is today. |
| N3: probed in Define, not a bug. Thirty mixed CJK, Greek and accented characters settle in 4 rounds and 4 spellings encoded once, 5 and 5 encoded twice (`%25` layer), far under 10 and 64. A test pins that answer. | Raising the caps or changing the Latin-1 child | Nothing to fix; the test keeps a later change from making it one. |

**Bug:** M-2 / M5. Proof: a draft holding the line `BH_DRAFT_END` and then `touch pwned`, written the way `bug-hunter.md:99` says, creates `pwned` (AC-004 runs exactly that through bash with the old and the new delimiter). Root cause: the heredoc's end line is a fixed, public word, and the draft's text is partly chosen by the target.

**Proposals not asked for:** none.

## Acceptance criteria

- **AC-001** `python3 scripts/drafts.py delimiter` prints one line, `BH_DRAFT_END_` followed by 16 lowercase hex digits, and exits 0; two calls print different values.
- **AC-002** Given a finding-v1 draft holding a line that is a per-run delimiter (`BH_DRAFT_END_` and hex digits, with or without surrounding spaces), `drafts.py check` prints a problem naming `BH_DRAFT_END` and exits 1. The same value inside a longer line passes that check, and the bare `BH_DRAFT_END` line is still refused.
- **AC-003** `agents/bug-hunter.md` tells the hunter to end its draft heredoc with the `DRAFT_END` it was given (`<<'<DRAFT_END>'`), never the literal `<<'BH_DRAFT_END'`, and never to write that value anywhere else; `commands/hunt.md` tells `/hunt` to run `drafts.py delimiter` for each hunter of a reference run and give it as `DRAFT_END`.
- **AC-004** Given draft text holding a line `BH_DRAFT_END` followed by a line that creates a file, written through bash with `cat > draft.md <<'<delimiter>'` and a delimiter from `drafts.py delimiter`, the file `draft.md` holds the whole text and no command in it ran. (The same text with the old fixed delimiter does run the command: the test shows both.)
- **AC-005** `_leaves_base` allows `/api/` followed by 30 mixed CJK, Greek and accented characters percent-encoded once and twice (`%25` layer), and still refuses the twice-encoded `..` (`/%252e%252e/x`) beside them.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q20_draft_delimiter.py › test_delimiter_is_fresh_and_random | `uv run pytest tests/test_q20_draft_delimiter.py::test_delimiter_is_fresh_and_random` |
| AC-002 | tests/test_q20_draft_delimiter.py › test_a_per_run_delimiter_line_fails_the_check | `uv run pytest tests/test_q20_draft_delimiter.py::test_a_per_run_delimiter_line_fails_the_check` |
| AC-003 | tests/test_q20_draft_delimiter.py › test_hunter_and_hunt_use_the_per_run_delimiter | `uv run pytest tests/test_q20_draft_delimiter.py::test_hunter_and_hunt_use_the_per_run_delimiter` |
| AC-004 | tests/test_q20_draft_delimiter.py › test_a_target_end_line_cannot_cut_the_heredoc | `uv run pytest tests/test_q20_draft_delimiter.py::test_a_target_end_line_cannot_cut_the_heredoc` |
| AC-005 | manual | pinning test `tests/test_q20_draft_delimiter.py::test_long_non_ascii_paths_behind_a_percent_25_layer_pass`: N3 isn't a bug (probed in Define), so it passes before the change and has no red step; it runs in every full suite |

## Must never break

- No agent gets the Write or Edit tool (`tests/test_plugin_files.py`).
- `drafts.py check` prints the same problems as today for every draft without a `BH_DRAFT_END…` line; `BH_TEST_END` checks are unchanged.
- `_leaves_base` refuses everything it refuses today (the existing `tests/test_live_proxy.py` and `tests/test_q3_replay_leftovers*.py` tables).
- The verifier still never writes the draft through its shell.

## Failure modes

- **Untrusted input:** a target's response pasted into the draft holds the heredoc's end line → AC-004 (cannot cut), AC-002 (still refused if it holds a delimiter-shaped line).
- **The delimiter leaks to the target:** the hunter sends it in a request and the target echoes it → the hunter is told never to write it anywhere but the heredoc (AC-003); AC-002 still refuses the draft afterwards. Best effort: a hunter that ignores its prompt can still send it.
- **Scale:** long non-ASCII paths and the decode caps → AC-005.
- Concurrent use, persisted data, migrations, deploy: none apply (a CLI subcommand and prompt text).

## Out of scope

- A `replay --draft -` stdin mode (ruled out above).
- The browser draft's `BH_TEST_END` heredoc: the verifier runs it from the draft's JSON (`browser.py run --draft`), not through a hunter heredoc of target text; not in this ticket.
- Other open tickets in `docs/sdlc/todo.md`.

## Review

- **Recommended and chosen:** security and code, because `Risk: high` (target text reaching the hunter's shell) and a new public command (`drafts.py delimiter`). The user chose both.
- **Verdicts:**
  - Round 1: security (`sdlc:code-reviewer`, opus) → `security-r1.md` → PASS (S1 and S2, medium). Code (built-in `code-review high`) → `code-reviewer-r1.md` → FAIL — C1. Its three findings, with my ratings: C1 high (a hunter given no `DRAFT_END` had no fallback and could write the fixed or placeholder end line; = S1), C2 medium (pre-existing), C3 medium (pre-existing).
  - Round 2: code (`sdlc:code-reviewer`, opus) → `code-reviewer-r2.md` → PASS. C1 is gone in every instance and the fix added no bug. Notes: L1 (a bare `<DRAFT_END>` line is a new refusal; intended), F1 (the problem text says "equal to BH_DRAFT_END" for every form it covers) and F2 (DROPPED could name its reason). F1 and F2 are wording only and were left as is.
- **Fixed:** C1 / S1. `agents/bug-hunter.md` tells a hunter with no `DRAFT_END` to write no draft, never to fall back to `BH_DRAFT_END` or the placeholder, and to list the suspect under DROPPED. `drafts.py check` also refuses a `<DRAFT_END>` line. Tests: `tests/test_q20_draft_delimiter_r1.py` (both failed first).
- **Tickets** (in `docs/sdlc/todo.md`):
  - S2 / C2: a browser hunter's `<<'BH_TEST_END'` heredoc has the same cause (pre-existing, out of scope).
  - C3: `/hunt` isn't told how to save a hunter's draft to `$RUN/drafts/`; it should be the Write tool, never a shell heredoc (pre-existing).
- **Drift and manual checks:**
  - Deviations:
    - AC-005's row is manual. N3 isn't a bug (Define's probe: 4 rounds and 4 spellings encoded once, 5 and 5 encoded twice), so its pinning test passes before the change and has no red step. It runs in every full suite, and both reviews read it.
    - `tests/test_q20_draft_delimiter_r1.py` holds the round-1 tests.
  - Tests: `verify.py` passes (full `uv run pytest` and lint) on tree `056f36849d6736766c4a8bf89eef89b5218d2658`. AC-001 to AC-004 failed first, then passed.
- **Security:** no high open. No dependency was added, so there is no audit to run. No secrets are in the diff.
- **Lessons filed:** one line in [recurring-defects.md](../recurring-defects.md): a per-run value a prompt must carry with no rule for when it's missing.
