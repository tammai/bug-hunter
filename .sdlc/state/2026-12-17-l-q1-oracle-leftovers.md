# 2026-12-17-l-q1-oracle-leftovers
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-17-l-q1-oracle-leftovers.md   (this feature's record for people)
Track: L   (sized up because: queue row sized L: six tickets across oracle, drafts, finding_v1 and scope; footprint: 8 files)
Risk: low
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-17
Base: e7476de
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: e7476de tree f0f0d1048ff0b6d13aa2bd9d34d793064e9a00a6
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline, one part

## Handoff
- oracle.py's _git error path differs on unmerged branch 2026-12-14-s-git-stderr-remote (imports REMOTE_CONFIG, _git_error): don't touch _git; expect a small import conflict when either merges
- contracts/v1 is vendored (test_contracts_vendor.py vendor-check): never edit it
- oracle._story must keep reading criteria via contracts._section/CRIT_LINE (hash must match the lock producer)
- all-history walk: scripts/oracle.py:347-348; cuts: scripts/oracle.py:432-470 vs scripts/scope.py:459-523; story brief: scripts/oracle.py:372-393

## Tasks
1. **Shared section reader drafts.sections** — AC-003 AC-004
   - Files: `scripts/drafts.py`, `scripts/finding_v1.py`, `scripts/oracle.py`, `tests/test_oracle_leftovers.py`
2. **One spec load per classify: oracle_problems returns problems, ids, rules** — AC-002
   - Files: `scripts/drafts.py`, `scripts/finding_v1.py`, `tests/test_oracle_leftovers.py`
3. **drafts.py check --feature** — AC-001
   - Files: `scripts/drafts.py`, `tests/test_oracle_leftovers.py`
4. **Cuts and their checks owned by scope.py** — AC-005
   - Files: `scripts/scope.py`, `scripts/oracle.py`, `tests/test_oracle_leftovers.py`
5. **Literal, split pathspecs for the all-history walk** — AC-006 AC-007
   - Files: `scripts/oracle.py`, `tests/test_oracle_leftovers.py`
6. **Every story file in the part's brief** — AC-008
   - Files: `scripts/oracle.py`, `tests/test_oracle_leftovers.py`
7. **Docs and todo** — AC-009
   - Files: `commands/hunt.md`, `README.md`, `docs/sdlc/todo.md`, `tests/test_oracle_leftovers.py`

## Public Surface
- command `drafts.py check --feature` — AC-001
- export `drafts.sections` — AC-004
- export `drafts.oracle_problems` — AC-002
- command `oracle.py scope stories` — AC-008

## Test lock
- `tests/test_oracle_leftovers.py` sha256:4779073db7832e2e2c571c4df5f0cffaf88ec56498936e7ca8ddc35a1520d791

## Gate log
- 2026-12-17 Stage 1: pass — plan self-approved (L): (1) each of the six requested tickets maps to AC-001..009 and back; (2) no open questions; (3) cited-criteria fix follows the earlier change's named preference, contracts left vendored, story kept + stories added to avoid breaking output; (4) nothing irreversible, no proposals kept
- 2026-12-17 Stage 2: pass
- 2026-12-17 review: ran code (L, Public Surface), self-chosen: L; security didn't fire (low risk, no areas.sensitive, names reach git as an argument list, no shell)
- 2026-12-17 Stage 3: fail — round 1: CR1-1..3 bugs; CR1-4, CR1-6, CR1-7, F-1, F-2 fixed in passing
- 2026-12-17 Stage 2: pass
- 2026-12-18 Stage 3: fail — round 2: R2-1 high, R2-2 bug; user chose one more fix round at the cap
- 2026-12-18 Stage 2: pass
- 2026-12-18 Stage 3: pass — review round 3 PASS

## Deviations
- 2026-12-17 sections What: drafts.sections added (listed in Public Surface as drafts.sections). Why: one section reader for drafts, finding_v1 and oracle (AC-004). Effect: none beyond the plan; the drift check reads the bare name.
- 2026-12-17 oracle_problems What: drafts.oracle_problems takes an optional feature and returns (problems, ids, rules) (listed in Public Surface as drafts.oracle_problems). Why: AC-001 and AC-002. Effect: its two callers, drafts._main and finding_v1.classify_by_oracle, updated.
- 2026-12-17 expected_body What: drafts.expected_body now reads through drafts.sections; same output. Why: AC-004. Effect: none for its callers.
- 2026-12-17 agents/bug-hunter.md What: the oracle brief says story files. Why: review r1 F-2, a part now has stories. Effect: wording only.
- 2026-12-17 tests/test_oracle_leftovers_r1.py What: tests for review r1's CR1-1, CR1-2/CR1-4, CR1-3, CR1-6 and CR1-7. Why: each round 1 fix test-first, in a new file so the locked AC tests stay unchanged. Effect: tests only.
- 2026-12-18 heading What: drafts.heading, one heading-name rule (trailing colon and spaces around it dropped, casefolded) used by drafts.sections, drafts.problems and finding_v1._headings; render/_replace_section raise BadDraft for a missing heading. Why: review r2 R2-1 (a traceback from two readers folding names differently) and R2-5 (problems' own copy of the section loop). Effect: drafts.py check, with or without --oracle, also accepts a heading spelled with a space before its colon (R2-3), the same rule the readers use.
- 2026-12-18 tests/test_oracle_leftovers_r2.py What: tests for review r2's R2-1, R2-2 (story identity by file, oracle._identity) and R2-4. Why: each round 2 fix test-first, in a new file so the locked tests stay unchanged. Effect: tests only; the case-variant test skips on a case-sensitive file system.

## Open questions
-
