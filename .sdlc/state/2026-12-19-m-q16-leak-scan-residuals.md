# 2026-12-19-m-q16-leak-scan-residuals
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-19-m-q16-leak-scan-residuals.md   (this feature's record for people)
Track: M   (sized up because: —; footprint: 4 files)
Risk: high   (leaks of target hosts and logins into public drafts and to agents (secrets))
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-19
Base: 428c287
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 428c287 tree d8682ad20123114c4cee0aa676b92e32c0ce6157
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: one part, this session

## Handoff
- Probes that found each case: SR3-5, SR4-4, L-3 fail on 428c287 as the change file's Why shows; L-4 found nothing wrong
- V6_END refuses ':'+digit after any IPv6 spelling (scripts/drafts.py:470); closed spellings (8 groups, or a dotted tail) can take a port after them
- masker place() picks the listener URL per link group (scripts/live_proxy.py:437); listener URLs have no path
- cookie pieces are read in two places today: live_proxy._pieces (scripts/live_proxy.py:375) and drafts._holds_login (scripts/drafts.py:322, 345): one helper in live_proxy for both
- queue.md on this worktree also holds Q-020/Q-021 rows not on origin/main: commit only the Q-016 line

## Tasks
1. **Closed IPv6 spellings with any port** — AC-001 AC-002 AC-003
   - Files: `scripts/drafts.py`, `tests/test_q16_leak_residuals.py`, `tests/test_drafts_scan_time.py`
2. **Escaped and protocol-relative links routed** — AC-004 AC-005 AC-006
   - Files: `scripts/drafts.py`, `scripts/live_proxy.py`, `tests/test_q16_leak_residuals.py`, `tests/test_drafts_scan_time.py`
3. **Quoted cookie values read without quotes** — AC-007 AC-008
   - Files: `scripts/live_proxy.py`, `scripts/drafts.py`, `tests/test_q16_leak_residuals.py`

## Public Surface
- none

## Test lock
- `tests/test_q16_leak_residuals.py` sha256:cfd33ac67f25654e3636e4f98011d3fb1ca80f78a135984274cb458d7e340f8a

## Gate log
- 2026-12-19 Stage 1: pass — plan approved by the user (app)
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: fail — review r1: code FAIL C1-1 (high), security FAIL SR1-1; SR1-2 folded in
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: pass — review r2 PASS both; fixing medium C2-1 locally, test first
- 2026-12-19 Stage 2: pass — r2 C2-1 fixed locally, verify closes it
- 2026-12-19 Stage 3: pass

## Deviations
- 2026-12-19 change file What: a Must never break line names the device=desktop cookie rule instead of 'AC-010 of 2026-11-22-m-leak-scan-limits'; AC-006's test pairs each case with a routed protocol-relative link. Why: verify.py read the old wording as this change's AC-010; AC-006's guards held before the change, so the test needed a routed link beside them to fail first. Effect: wording only; no AC changed.
- 2026-12-19 review r1 fixes What: closed IPv6 spellings also take seven groups and a one-group :: (C1-1); _pieces reads cookies only through _cookies, so a quoted value is masked without its quotes and not refused anywhere for a word cookie (SR1-1); _host_patterns' at() takes JSON-escaped slashes, as _link_pattern does (SR1-2, folded in); _ip_spellings docstring (FP-1); timing runs extended. Why: review round 1. Effect: tests in tests/test_q16_leak_residuals_r1.py.
- 2026-12-19 review r2 fixes What: closed IPv6 spellings also take one ending in :: (2001:db8:::8080 for target [2001:db8::]) (C2-1, medium, local fix); comments for the closed spellings and at()'s escaped slashes (security r2 FP-1, FP-2). Why: review round 2, fixed without another round as a local correction with its test. Effect: test in tests/test_q16_leak_residuals_r2.py.

## Open questions
-
