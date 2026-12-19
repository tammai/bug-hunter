# The `oracle.py` tickets left by 2026-11-22-m-oracle-tickets

## Why

**Request (verbatim, queue row Q-001, source `todo:4ba8bdb518`):** Resolve the remaining `oracle.py` tickets from 2026-11-22-m-oracle-tickets (duplicate section parsers, cuts duplicated from `scope.py`, double spec parse, cited criteria mismatch, numstat cost, brief from first story only).

`/hunt --oracle` judges bugs against a spec. Six tickets were left when [2026-11-22-m-oracle-tickets](2026-11-22-m-oracle-tickets.md) shipped, because each needed a file another parallel change owned. Two are real gaps in what a hunt sees and checks:

- **Cited criteria mismatch.** `drafts.py check --oracle` accepts any ID in the lock, but the verifier's "Cited criteria (from the spec)" block is filled from the part's own `criteria` only. A draft citing another feature's criterion passes the check and reaches the verifier with no text for that criterion, so Expected is judged against nothing.
- **Brief from the first story only.** A feature whose criteria live in several story files gets `failure_modes` and `domain_rules` from the first file alone, so its ranking and its hunter's brief miss the rest.

One is cost on large repos: the all-history `git log --numstat` (R2-4) diffs every file of every commit to keep a handful. The other three are duplication: four section parsers, the `--max`/`--budget` cuts and their checks copied from `scope.py`, and `finding_v1.classify_by_oracle` reading the lock and `domain.md` twice per draft.

**The user's words:** None asked. The queue row is the owner's approval of this scope.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| `drafts.py check` gets `--feature <feature>` (needs `--oracle`): a cited criterion of another feature is a problem line naming that ID. `/hunt --oracle` passes the part's `feature` at steps 3.4 and 6, so every criterion a kept draft cites is in the part's `criteria`, whose text the verifier gets. | Give the verifier every cited criterion's text from the lock | The earlier change's Out of scope names restricting first; a hunter only ever saw its own feature's criteria, so citing another's is a guess. A `hunt.md`-only fix can't supply text for a `not_hunted` feature. |
| One section reader, `drafts.sections(text)`: each `## ` heading outside a fence, casefolded with a trailing `:` dropped, mapped to its lines (a repeated heading's lines joined). `expected_body`, `finding_v1._sections` and `oracle._section` all read through it. | Also replacing `contracts._section` | `contracts/v1` is vendored from upstream and `test_contracts_vendor.py` checks it against its MANIFEST; `oracle._story` must keep reading criteria exactly as the lock's producer does. |
| `oracle._section` now drops a trailing `:` too, as the other two already did | Keeping its stricter match | One rule for one thing; `## Failure modes:` in a story is the same section. |
| `drafts.oracle_problems` returns `(problems, ids, rules)`; `classify_by_oracle` uses those instead of reloading | A cache on `load_lock` | Smallest change; nothing else calls it. |
| `scope.py` owns the cut: one function takes the ranked parts, `--max` and `--budget` and returns `parts`, `skipped`, `hunters`, `est_tokens` and `budget`; one function checks `--max` and `--budget`. `oracle.py scope` calls both. | Leaving the copies | The two outputs must stay the same shape for `hunt.md` step 2. |
| The all-history numstat names the unnamed files as literal pathspecs (each `:(literal)<name>`, after `--`), with `--full-history`, split so no git command line passes 30,000 characters | No pathspec and a Python filter (today); `--pathspec-from-file` (git log doesn't take it) | Git then diffs only those paths. Literal pathspecs keep `*`, `:(glob)` and a leading `-` in a target-written name from matching other files; `--full-history` keeps the counts git gave without a pathspec; 30,000 stays under Windows' 32,767-character command line. |
| A part gets `stories`: every story file its criteria name, in lock order, each once; `failure_modes` and `domain_rules` come from all of them. `story` stays (the first), so nothing reading it breaks. | Replacing `story` with a list | `story` is output `hunt.md` and the tests read; an added field is low risk. |

**How the build runs:** inline, one part, test-first in a new `tests/test_oracle_leftovers.py`.

**Proposals not asked for:** None. The other two lines of the todo item (`_repo_path` beside `scope._relative`, the install warnings repeated from `scope._main`) aren't in the request and stay as tickets.

## Acceptance criteria

- **AC-001** Given a spec whose lock holds features F-A and F-B, when `drafts.py check --oracle <spec> --feature F-A` checks a draft whose Expected cites an F-B criterion, then it prints a problem line naming that criterion and exits 1; a draft citing only F-A's criterion passes; `--feature` without `--oracle` is a one-line error.
- **AC-002** When `finding_v1.py write --oracle <spec>` classifies a draft, `criteria.lock.json` and `domain.md` are each read once.
- **AC-003** Given a story whose failure-modes heading is `## Failure modes:` (trailing colon), `oracle.py scope` counts its failure modes, as `drafts.py` already reads `## Expected:`.
- **AC-004** `drafts.expected_body`, `finding_v1`'s section reader and `oracle`'s section reader all read through `drafts.sections`.
- **AC-005** `oracle.py scope`'s `--max` and `--budget` checks and cuts are `scope.py`'s own: the same error lines, and the same `parts`, `skipped`, `hunters`, `est_tokens` and `budget` for the same ranked parts.
- **AC-006** The all-history walk passes git only the unnamed feature files, as literal pathspecs: a tracked file named `*.py` or `:(glob)**` counts only its own lines, and the counts equal those of the walk without a pathspec (merges included in the history).
- **AC-007** With enough unnamed files that one command line would pass 30,000 characters, the walk runs several git calls, none longer than that, and the counts are the same as one call's.
- **AC-008** Given a feature whose criteria live in two story files, its part lists both in `stories` (lock order), counts both files' failure modes, and names the `domain.md` sections either cites; `story` is the first file.
- **AC-009** `commands/hunt.md` passes `--feature "<the part's feature>"` with every `drafts.py check --oracle`, and the hunter's oracle brief holds the text of every file in `stories`.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_oracle_leftovers.py › test_a_draft_citing_another_features_criterion_fails_the_part_check | `uv run pytest tests/test_oracle_leftovers.py -k test_a_draft_citing_another_features_criterion_fails_the_part_check` |
| AC-002 | tests/test_oracle_leftovers.py › test_classify_reads_the_lock_and_domain_once | `uv run pytest tests/test_oracle_leftovers.py -k test_classify_reads_the_lock_and_domain_once` |
| AC-003 | tests/test_oracle_leftovers.py › test_a_failure_modes_heading_with_a_colon_is_counted | `uv run pytest tests/test_oracle_leftovers.py -k test_a_failure_modes_heading_with_a_colon_is_counted` |
| AC-004 | tests/test_oracle_leftovers.py › test_every_section_reader_goes_through_drafts_sections | `uv run pytest tests/test_oracle_leftovers.py -k test_every_section_reader_goes_through_drafts_sections` |
| AC-005 | tests/test_oracle_leftovers.py › test_oracle_cuts_are_scopes_cuts | `uv run pytest tests/test_oracle_leftovers.py -k test_oracle_cuts_are_scopes_cuts` |
| AC-006 | tests/test_oracle_leftovers.py › test_history_walk_names_only_unnamed_files_literally | `uv run pytest tests/test_oracle_leftovers.py -k test_history_walk_names_only_unnamed_files_literally` |
| AC-007 | tests/test_oracle_leftovers.py › test_history_walk_splits_long_command_lines | `uv run pytest tests/test_oracle_leftovers.py -k test_history_walk_splits_long_command_lines` |
| AC-008 | tests/test_oracle_leftovers.py › test_a_feature_across_two_story_files_briefs_from_both | `uv run pytest tests/test_oracle_leftovers.py -k test_a_feature_across_two_story_files_briefs_from_both` |
| AC-009 | tests/test_oracle_leftovers.py › test_hunt_passes_the_feature_and_every_story | `uv run pytest tests/test_oracle_leftovers.py -k test_hunt_passes_the_feature_and_every_story` |

## Must never break

- `drafts.py check --oracle` without `--feature` accepts and refuses exactly what it does today.
- A feature with one story file gets the same part as today (`tests/test_oracle*.py` unchanged and passing).
- `contracts/v1/` is untouched: `test_contracts_vendor.py` passes.
- A failing `git log` is still one `error:` line, never read as empty history; a named commit's lines are still counted once.

## Failure modes

- Untrusted input: tracked file names the hunted repo chose, used as pathspecs (`*`, `:(magic)`, a leading `-`) → AC-006.
- Scale: a feature listing many files, on Windows' 32,767-character command line → AC-007.
- Untrusted input: a second story path outside the spec or through a link is not read, as the first isn't (the existing `_load_story` guard, now applied to each) → AC-008.

## Out of scope

- Replacing `contracts._section`: vendored upstream (Decisions).
- `_repo_path` beside `scope._relative`, and the install warnings repeated from `scope._main`: in the todo item but not in the request; they stay as tickets.
- Giving the verifier text for criteria outside its part: AC-001 makes such a draft fail instead.

## Review

**What fired:** the code review (`sdlc:code-reviewer` on opus), because the track is L and `## Public Surface` isn't empty. The agent chose it without asking, as L allows. Security didn't fire: risk is low, no path is in `areas.sensitive` or `areas.migrations`, and file names reach git only as an argument list, never through a shell. UI didn't fire.

**Round 1: FAIL** on three bugs, fixed test first in `tests/test_oracle_leftovers_r1.py`:
- CR1-1: the 30,000-character budget now measures the Windows command line, with quoting and UTF-16 units.
- CR1-2: `--feature ""` without `--oracle` is an error.
- CR1-3: a story named in two spellings is read once.

Also fixed: CR1-4 (an unknown `--feature` is one `error:` line), CR1-5 (a running batch length), CR1-6 (tests for AC-006's odd names), CR1-7 (a space before a heading's colon), F-1 and F-2.

**Round 2: FAIL** on R2-1, a high the CR1-7 fix added. `drafts.sections` dropped the space before a colon but `finding_v1._headings` didn't, so `finding_v1.py render`/`write` ended in a traceback on `## Repro (finding-v1) :`. Also open:
- R2-2 (medium): a story named in another case was counted twice on a case-insensitive file system.
- R2-3: `drafts.py check` now accepts that heading spelling.
- R2-4: a test gap for root-level magic names.
- R2-5: `problems()` kept its own copy of the section loop.

At the review cap the owner chose one more fix round. Fixed test first in `tests/test_oracle_leftovers_r2.py`:
- One heading-name rule, `drafts.heading`, now used by `sections`, `problems` (which reads through `sections`) and `finding_v1._headings`.
- A missing heading in `render`/`_replace_section` is a `BadDraft`.
- Stories are keyed by file identity (device and inode).
- Root-level `-x.py` and `:(glob)**.py` are tested.
- R2-3 is recorded as a deviation: one heading rule for the checker and the readers.

**Round 3: PASS.** R2-1 to R2-5 are gone in every instance. `render` output for ordinary headings is unchanged byte for byte, the "more than one Steps" refusal holds, and `problems()`' order checks are unchanged.

**Tickets** (in `docs/sdlc/todo.md`):
- R3-1 (unconfirmed): `oracle._identity` treats every file as one story where the file system reports `st_ino == 0`.
- An older difference: `sections` splits with `splitlines()` and `_headings` with `split("\n")`, which now ends in a `BadDraft`, not a traceback.
- R3-2, adding `drafts.heading` to Public Surface: covered by its `## Deviations` line (the plan is written only in Define).

**Drift and manual checks:** every drift line is in `## Deviations`, including `drafts.sections`, `drafts.heading`, `oracle_problems` and the r1/r2 test files. There is no `manual` criterion. `oracle.py`'s `_git` (GIT_PINS) will conflict with the unmerged 2026-12-14-s-git-stderr-remote branch; see Handoff.

**Learn:** one recurring defect filed in `docs/sdlc/recurring-defects.md`: two readers of one format folding heading names differently. No lesson beyond it.
