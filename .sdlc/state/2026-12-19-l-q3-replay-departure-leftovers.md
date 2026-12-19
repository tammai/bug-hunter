# 2026-12-19-l-q3-replay-departure-leftovers
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-19-l-q3-replay-departure-leftovers.md   (this feature's record for people)
Track: L   (sized up because: queue row sized L: four tickets across three scripts; footprint: 8 files)
Risk: high   (untrusted request paths reach the proxy that holds account tokens; narrows two path checks)
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-19
Base: dc4b034
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: dc4b034 tree 08d426fe075ab8625e47b42b2aae70b2d927e204
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: this session builds it, one part

## Handoff
- _leaves_base's only caller: _forward, scripts/live_proxy.py:575; its 400 goes through _reply, which doesn't log: use _refuse for the note
- tests/test_plugin_files.py:38 forbids Write/Edit on every agent: S2-6 is a drafts.py check, never a tool
- drafts.problems' BH_TEST_END check (scripts/drafts.py:173) is the pattern for BH_DRAFT_END
- leaks callers: drafts._live_problems (drafts.py:194, called twice from _main at :728) and finding_v1.write (finding_v1.py:634, :639)
- render twice: finding() at finding_v1.py:290 and with_reference at :582; render command (:704) must keep rendering without results
- the raw request path is ASCII-only (live_proxy.py:557), so non-ASCII spellings only appear after a decode round

## Tasks
1. **S2-6 draft end-line check** — AC-001
   - Files: `scripts/drafts.py`, `agents/bug-hunter.md`
2. **CR-12 one decode per text across targets** — AC-002 AC-003
   - Files: `scripts/drafts.py`, `scripts/finding_v1.py`
3. **R2-13 render once in reference mode** — AC-004
   - Files: `scripts/finding_v1.py`
4. **L3-1 S2-4 L3-2 S2-5 path check: NFKC percent, slash lookalikes, single dots, %u decoding, reasons** — AC-005 AC-006 AC-007 AC-008
   - Files: `scripts/live_proxy.py`, `tests/test_live_proxy.py`
5. **Tests, changelog and todo** — AC-001 AC-002 AC-003 AC-004 AC-005 AC-006 AC-007 AC-008
   - Files: `tests/test_q3_replay_leftovers.py`, `CHANGELOG.md`, `docs/sdlc/todo.md`

## Public Surface

- export `every_leak` — AC-002
- export `finding` — AC-004

## Test lock
- `tests/test_q3_replay_leftovers.py` sha256:a7059de5159616d2e360f77dad2ae534719959974d2de52fb93e8f47e572fd2d

## Gate log
- 2026-12-19 Stage 1: pass — plan approved by the owner in SDLC Loop (L3-2 narrowing accepted)
- 2026-12-19 Stage 2: pass
- 2026-12-19 review: ran security and code (Risk: high; L), self-chosen: L
- 2026-12-19 Stage 3: fail — round 1: security FAIL (H-1, M-1), code FAIL (M1, M2); fixing all bugs test-first
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: pass — round 2: both PASS; fixing round-2 medium/low bugs locally, test first (security M-3/L-4, code N1, N2, N4)
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: pass — re-verify after excluding .fake/ locally (owner's OK); no code change
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: pass

## Deviations
- 2026-12-19 test-change tests/test_live_proxy.py What: /.%20/x moves from the refused to the allowed list of test_every_spelling_of_a_dot_segment_leaves_the_base. Why: L3-2, approved in the plan: a single-dot segment can't climb out of the base.
- 2026-12-19 scripts/drafts.py What: leaks(text, target, variable, replay) keeps its signature and calls a new every_leak(text, targets, replay); _live_problems and finding_v1.write call every_leak. Why: about 20 tests call leaks directly; keeping it avoids churn. Effect: one more function in drafts.py; behaviour as planned.
- 2026-12-19 .fake/log What: untracked file written by the SDLC Loop app, there before this change started. Why: not this change's work. Effect: never staged or committed.
- 2026-12-19 .fake/received What: untracked file written by the SDLC Loop app, there before this change started. Why: not this change's work. Effect: never staged or committed.
- 2026-12-19 .fake/session-start What: untracked file written by the SDLC Loop app, there before this change started. Why: not this change's work. Effect: never staged or committed.
- 2026-12-19 review r1 fixes scripts/live_proxy.py What: DOT_SEGMENT fails closed (a dot run counts unless a name character touches it), replacing the separator list; spellings add %u low byte and Latin-1 NFKC; a 64-spelling cap with its own reason; sorted iteration. Why: security r1 H-1, M-1, L-1, L-2; code r1 M3, M4, L1. Effect: more paths refused (any dot run beside a symbol); AC-006's lookalikes still refused.
- 2026-12-19 review r1 fixes scripts/drafts.py scripts/finding_v1.py What: every_leak returns one problem list per target, so drafts.py check and finding_v1.py write keep their per-target order. Why: code r1 M1 and L2. Effect: same lines and order as before this change; one decode per text kept.
- 2026-12-19 tests/test_q3_replay_leftovers_r1.py What: new file of round-1 fix tests. Why: each round-1 finding fixed test first. Effect: none on the AC tests.
- 2026-12-19 review r2 fixes scripts/live_proxy.py scripts/drafts.py tests/test_q3_replay_leftovers_r2.py What: DOT_SEGMENT matches a whole dot run (possessive, no start mid-run) and only on the UTF-8 reading; an absolute-form path's leading // collapsed as http.server does; every_leak returns [] with no targets. Why: security r2 M-3, L-4; code r2 N1, N2, N4, FP2, FP3; each test first. Effect: names ending in dots pass again; //[ in absolute form gets its 400.
- 2026-12-19 AC-008 What: _leaves_base now has a fourth reason, too many spellings (SPELLINGS_REASON), beside the three AC-008 names. Why: round-1 cap fix (security M-1, code M3). Effect: AC-008's test still proves three distinct reasons; the fourth is proved by test_too_many_spellings_has_its_own_reason.

## Open questions
-
