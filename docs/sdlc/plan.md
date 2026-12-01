# Plan: week of 2026-11-30, clearing `todo.md`

<!-- The current plan always lives at this path, so a new session finds it (.claude/rules/plan.md points here).
     At a week's end: copy it to docs/sdlc/plans/<week-start>.md, then rewrite this file for the new week. -->

Every open item in [todo.md](todo.md) is listed below, grouped into sdlc changes, each with its size, order and the reason for that order. Each change runs through `/sdlc:start` as usual. Follows [plan-week-2026-11-23.md](plan-week-2026-11-23.md).

**Honest scope:** all of it is about 3 weeks of work again. The small and medium backlog is mostly review tickets now; the weight is in the two programmes (`/hunt` improvements, live `/audit --target`) and the isolate allowlist. This week clears the baseline, finally builds the `/hunt` benchmark that slipped last week, settles the two designs that need you, and closes the security-relevant tickets. What's left is ranked at the end.

## Last week, against its plan

- Done: C1 (`2026-11-22-m-git-env-allowlist`, then `2026-11-22-m-isolate-followups`), C2 (`2026-11-20-m-audit-verdict`, then `2026-11-22-m-audit-verdict-followups`), C3 (`2026-11-22-m-leak-check-followups`, `2026-11-22-m-leak-scan-limits`), C5 (`2026-11-22-m-windows-suite`), C6's correctness groups (`2026-11-22-m-oracle-tickets`, `2026-11-22-m-replay-departure-tickets`), and `/audit` project 2 brainstormed and built (`2026-11-23-l-audit-stack-coverage`), plus eleven S fixes on 2026-11-23.
- Slipped: **C4, the `/hunt` benchmark** (not started), and the brainstorm for `/audit` project 3 (live `--target`). Both come first this week.

## Before starting

- Done (2026-12-01): sdlc upgraded 3.13.0 → 3.18.0. `sdlc-verify.yml` now lets a CI failure listed in `.sdlc/baseline.md` pass.
- `uv` must be on the agent's `PATH` (it wasn't in the 2026-12-01 session); every project command needs it.
- Done (2026-12-01): `todo.md` housekeeping. The seven ticked items still under `## Open` moved to `## Done`, and the three upstream-only tickets moved to its new `## Upstream` section.

## The week

| Day | Change | Size | Todo items it clears | Why here |
|---|---|---|---|---|
| Tue PM | **C1 · `post.py` lock on Python 3.12** ✅ `2026-12-01-s-post-lock-py312` | S | "`post.py` hangs instead of refusing a locked drafts folder on Windows with Python 3.12" | One `os.open(O_EXCL)` attempt instead of `tempfile.mkstemp`'s 2^31 retries. Un-skips the two `tests/test_post.py` lock tests and empties `.sdlc/baseline.md`'s test table, so every later change gates on a clean suite. |
| Wed | **C2 · `/hunt` scoring benchmark** ✅ `2026-12-01-l-hunt-benchmark` (tooling and 8 cases; the paid baseline run is C2b, next week) | M (L if the repos need much setup) | `/hunt` improvement step 1 | Slipped last week. Steps 2–5 are measured against it, so nothing in the programme can be judged without it. 2–3 pinned repos per stack, about 10 planted bugs each with no hints; score found, wrong kept drafts, bad drafts the verifier passes, cost per real bug. Plant a few security bugs too, so it also scores `/audit`. |
| Thu AM | **Brainstorm C3 (isolate env allowlist) and `/audit` project 3 (live `--target`)** | talk, no code | Starts both | Both need you. C3: which variables pass through, and the R2-3 key/cert-file decision. Project 3: the safety model (dev/UAT only, never production), the test accounts and roles, and which writes are allowed. Each ends in an approved design. |
| Thu PM | **C4 · Windows remove-tree** | M | "`throwaway.py`'s `_clear_read_only` repeats `scratch.py`'s helper" + "The Windows half of `throwaway.py`'s `_rmtree` is tested mostly by monkeypatching" | One shared read-only/remove-tree helper and a bounded retry on WinError 32. Same code, so one change. CI no longer runs the test suite (2026-12-01, owner's call: the verify workflow is removed, only `sdlc invariants` runs), so the Windows-run test needs a Windows machine; without one, only the shared helper goes. |
| Fri AM | **C5 · Windows drafts-folder escape and git stderr** | S, high risk | From "Left from the Part 3/5 tickets": a `\` or drive letter in a drafts folder part can escape `~/.bug-hunter` on Windows (L1); git stderr in `throwaway.py` and `oracle.py` errors could quote a remote from a blobless clone (S2, unconfirmed) | The only open tickets that are a path escape or a possible leak. The rest of that item is reuse and waits (C9). |
| Fri PM | **C6 · leak scan and masker edges** | M, high risk | "Leak scan and masker tickets" (SR1-5…7, CR4-3, CR4-5, L-3, L-4, SR2-5, SR3-5, SR4-3…5, the stack filter, unquoted HTML attributes) | Missed masks reach a public draft. Leaks first: the body cut before masking (SR1-5), the guard on sibling readers (SR1-6), `..` in a spec path (SR1-7), loopback spellings (SR4-3). The over-refusals go only if time is left. |

## Upstream, not this repo

`contracts.py` comes from an upstream package. These wait for a change there, then a small change here:
- a public structured runner, so `replay` stops calling `_run_steps`/`_Fail` (S2-7);
- the departure ID pattern `^D-[0-9]{3,}$` has no upper bound and allows a trailing newline;
- `check_lock` and `check_criteria` read stories differently (R2-6).

## Proposed to close without code (needs your OK)

All of these are on the safe side, or are a known limit:
- **isolate.py:** an odd PROXY name holding a harmless `@` stops isolation (R3-4, fails closed); `BASH_FUNC_token+x%%` is refused rather than removed; bash 5 keeping a failed `%%` import, where only a home path can survive (L2).
- **`/audit`:** `GIT_NO_LAZY_FETCH`'s floor stays at 2.45.1 as a margin (L-B).

## Next week and after, ranked

1. **C3 · isolate env allowlist.** L, high risk. Build from Thursday's design; it ends the review-by-review hunt for secret name shapes (S6, S9), and includes the Windows/Git Bash session checks.
2. **C7 · `/audit` project 3: live `/audit --target`.** L, high risk. Build from Thursday's design.
3. **C2b · benchmark baseline run.** Paid: `bench.py run --runs 2` at `main` (about $80), committed with a `knowledge/runs/` record, then label the drafts to triage. Needs your OK on the cost. Every `/hunt` change after it is compared to this result.
3a. **`/hunt` step 2: stricter verifier.** M. Measured on the benchmark.
4. **C8 · `/audit` verdict follow-ups, round 2.** S or M. The report notes, `history_unknown` by script and the unsealed `dedupe` note were done on 2026-11-26 (`2026-11-26-s-report-unpaired-finding`, `-s-history-unknown-by-script`, `-s-dedupe-unsealed-note`). Left: unsealed `$RUN` files (SEC-3) first, then single-branch clones and the test gaps.
5. **`/hunt` steps 3–5:** more bugs per run (two hunters, fix-completeness check, `--since <ref>`); keeping offline-only proofs and naming only the accounts a test uses; an honest cost range from the recorded runs. One change each, each measured on the benchmark.
6. **C9 · reuse sweep.** M. The rest of the Part 3/5 item (the hunter's heredoc draft check, deduping `drafts.leaks`, render once in reference mode, `_leaves_base` spellings and refusal reasons) and the `oracle.py` leftovers (one section parser, `scope.py`'s cuts, paths and warnings reused, the spec parsed once, criteria from the lock, the hunter brief from every story file, a bounded numstat walk).
7. **`/hunt` step 6: outside check.** Yours: filing 5–10 drafts upstream is outward-facing. The agent can prepare them; you file them and record each outcome.

## Rules for the week

- One change at a time, each through `/sdlc:start`.
- The high-risk ones (C5, C6, and later C3 and C7) stop for your approval before Build and for the review choice.
- Tick each todo item when its change merges (`sdlc:todo`).
- If a day overruns, the order above holds: C6's over-refusals are the first to slip, and C1, C2 and C5 never do.
