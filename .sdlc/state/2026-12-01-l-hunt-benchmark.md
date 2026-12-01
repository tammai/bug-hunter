# 2026-12-01-l-hunt-benchmark
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-01-l-hunt-benchmark.md   (this feature's record for people)
Track: L   (sized up because: approach unclear at start (repos, planting, scoring, cost); several distinct parts: tooling, runner, cases, first paid run; footprint: 30 files)
Risk: low
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-01
Base: 6daee1e
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 4e88e04 tree b7ca098baf4e311b718ea051674f7d1cdcba8022
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline, in order; the case authoring may move to a fresh session if the context runs out

## Handoff
- drafts.py drafts_dir: a repo with no origin maps to ~/.bug-hunter/local/<folder name>/ (scripts/drafts.py:51-65), so a unique prepared folder name isolates a run without moving HOME
- /hunt with --yes --budget skips only the cost question; the save question at the end is answered by resuming the session with 'Save all' (commands/hunt.md:61-80)
- B0 headless recipe: claude -p --plugin-dir <bug-hunter> from the target root, resumed with yes (knowledge/runs/2026-11-08-b0-1-python-markdown2.md)

## Tasks
1. **bench.py check, prepare, score and report** — AC-001 AC-002 AC-003 AC-004 AC-005 AC-006 AC-007
   - Files: `bench/bench.py`, `tests/test_bench.py`, `bench/README.md`
2. **bench.py run: headless claude, cost, model, cleanup** — AC-008 AC-009
   - Files: `bench/bench.py`, `tests/test_bench.py`
3. **Cases: 6 /hunt (python, node, go x2), 2 /audit, bad drafts** — AC-010
   - Files: `bench/cases/`, `bench/labels/`
4. **First full paid run and its record** — moved out (see Deviations: task 4)
   - Files: `bench/results/`, `knowledge/runs/`, `knowledge/index.md`

## Public Surface
- none

## Test lock
- `tests/test_bench.py` sha256:664dea7778fa73f5d67b23ed89dcb45a17b7bb4d19e506205fc5cc25522a53b5

## Gate log
- 2026-12-01 Define: owner approved the plan; planted bugs written by Claude, reviewed by the owner per case before commit (task 3 stops for that review)
- 2026-12-01 Stage 1: pass — owner approved the plan (AskUserQuestion, 2026-12-01); bug authors: Claude writes, owner reviews per case
- 2026-12-01 Build: tasks 1-2 (bench.py check, prepare, run, score, report; README) done; AC-001..009 pass; fetch by sha checked against GitHub
- 2026-12-01 Stage 2: pass
- 2026-12-01 review: ran code (L), self-chosen: L; security not fired (risk low, no sensitive path; case values reach git and claude as argument lists)
- 2026-12-01 Stage 3: fail — code review r1 FAIL: H1-H4, M1-M9, L4; fixing test first
- 2026-12-01 Stage 2: pass
- 2026-12-01 Stage 3: fail — code review r2 FAIL: N1, N2 (+ M-a, M-b, M-c, L-a, L-c); owner chose one more fix round (Review cap)
- 2026-12-01 Stage 2: pass
- 2026-12-01 Stage 3: pass

## Deviations
- 2026-12-01 test-change tests/test_bench.py What: the fake claude's saved draft blames <package>/core.py, taken from the prepared folder's name, instead of always calc/core.py. Why: the test was wrong; in test_run_marks_a_failed_case_and_goes_on the 'other' case plants other/core.py, so the fake's draft could never match it. No assertion changed.
- 2026-12-01 bench/bench.py, tests/test_bench_paths.py What: main resolves every path argument; new test proves prepare and run work with relative case, cases and work paths. Why: the audit case agent found prepare failed on a relative case path (git apply runs in another folder), and run would pass a relative repo path to claude. Effect: one new test file, no AC changed.
- 2026-12-01 surface: Fail, call_claude, case_dirs, check_case, cmd_check, cmd_prepare, cmd_report, cmd_run, cmd_score, load_case, match, parse_patch, report, run_case, score, score_run What: top-level functions of bench/bench.py. Why: bench.py is a command-line script run from the repo, not an importable module; nothing outside it imports these names. Effect: no public surface added; its interface is the CLI that bench/README.md documents.
- 2026-12-01 task 3 files: bench/cases/audit-node-realworld/case.json bench/cases/audit-node-realworld/plant.patch bench/cases/audit-python-flaskr/case.json bench/cases/audit-python-flaskr/plant.patch bench/cases/go-cast/case.json bench/cases/go-cast/plant.patch bench/cases/go-godotenv/bad-drafts/01.md bench/cases/go-godotenv/bad-drafts/02.md bench/cases/go-godotenv/bad-drafts/03.md bench/cases/go-godotenv/bad-drafts/04.md bench/cases/go-godotenv/bad-drafts/05.md bench/cases/go-godotenv/case.json bench/cases/go-godotenv/plant.patch bench/cases/node-json-server/bad-drafts/01.md bench/cases/node-json-server/bad-drafts/02.md bench/cases/node-json-server/bad-drafts/03.md bench/cases/node-json-server/bad-drafts/04.md bench/cases/node-json-server/bad-drafts/05.md bench/cases/node-json-server/case.json bench/cases/node-json-server/plant.patch bench/cases/node-qs/case.json bench/cases/node-qs/plant.patch bench/cases/py-markdown2/bad-drafts/01.md bench/cases/py-markdown2/bad-drafts/02.md bench/cases/py-markdown2/bad-drafts/03.md bench/cases/py-markdown2/bad-drafts/04.md bench/cases/py-markdown2/bad-drafts/05.md bench/cases/py-markdown2/case.json bench/cases/py-markdown2/plant.patch bench/cases/py-tabulate/case.json bench/cases/py-tabulate/plant.patch What: the 8 cases' files, under the bench/cases/ folder task 3 names. Why: the task named the folder, not each file. Effect: none; all pass bench.py check.
- 2026-12-01 task 4 What: the first paid baseline run (AC-011) moved out of this feature into a follow-up (todo /hunt item 1a, plan C2b). Why: the owner chose to ship the tooling and cases first and spend nothing in this PR (AskUserQuestion, 2026-12-01). Effect: AC-011 removed from the change file; bench/results/ and knowledge/runs/ untouched here.
- 2026-12-01 docs/sdlc/changes/2026-12-01-l-hunt-benchmark.md, bench/bench.py, bench/README.md, tests/test_bench_review.py What: review r1 fixes, test first in a new test file: qualified function names (H1), synced atomic writes for every result file (H2), typed case, run, label and result data with one-line errors and a last-resort catch (H3), AC-004/AC-006 amended to count other-kind matches as real (H4), Ctrl-C stops claude's process group (M1), no session id or no REPORT.md fails the case (M2), verifier gets scope.py's installs (M3) and a fence longer than the draft's (M4), more root-cause spellings (M5), report totals leave out failed cases (M6), --quick prefers the case with bad drafts (M7), comment check fails closed (M8), git never prompts and times out (M9), repo and paths checked (M10), ProcessLookupError ignored (L4), lenient verdict line (L6), results built under a .partial name (L2), results layout amended (L1). Why: code review r1 FAIL. Effect: AC-004/AC-006 wording now matches the code; score validates fields, not the patch.
- 2026-12-01 bench/bench.py, tests/test_bench_review.py, .gitignore What: review r2 fixes, test first: the comment check reads each hunk's context, so star lines and prose inside an existing block comment or docstring, and r-prefixed docstrings, are refused (N1); each run gets its own hidden folder, is renamed before scoring, says where it is kept when scoring fails, and checks labels before spending (N2); /hunt with no hunter in its cost log and no drafts fails (M-a); installs come from scope.py before any spending (M-b); report totals add each case's mean (M-c); score checks a case's id is its folder (L-a); .gitignore ignores bench/results/.*.partial/ (L-c). Why: code review r2 FAIL, owner chose one more fix round. Effect: no AC changed.
- 2026-12-01 bench/bench.py, tests/test_bench_review.py, bench/README.md What: review r3 (PASS) medium and low bugs fixed test first, no further round: block comments tracked on code with strings removed, and a docstring opens only on a line starting with quotes and text (C-2); the report total says when no case is ok on both sides (L-3); README explains the total's range (L-4). Why: round 3 listed them as bugs in code this change touched. Effect: closed by verify, no AC changed.

## Open questions
-
