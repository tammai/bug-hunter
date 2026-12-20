# 2026-12-20-m-q22-leak-scan-review-tickets
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-20-m-q22-leak-scan-review-tickets.md   (this feature's record for people)
Track: M   (sized up because: —; footprint: 3 files)
Risk: high   (untrusted responses reach the masker; a missed mask leaks the target host (security))
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-20
Base: 47a5f27
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 47a5f27 tree 9ca73fdaf2fdfc2c083a90d04cd71c23e84e4f66
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: this session builds it, one part

## Handoff
- at() userinfo: scripts/drafts.py:693; AT: scripts/drafts.py:561 (also used by _link_pattern's guard)
- _link_pattern's tail guards: scripts/drafts.py:758-761
- _ip order: scripts/drafts.py:674-677; the masker keeps hosts in that order (live_proxy.py:444-446, stable sort by size)
- _password_warnings: scripts/live_proxy.py:403; printed by --check at live_proxy.py:812; SESSION_LIKE: scripts/drafts.py:384
- C2-4: _holds_login names at scripts/drafts.py:431-432

## Tasks
1. **Escaped @ in a URL's userinfo, and cookie names read once** — AC-001 AC-002 AC-009
   - Files: `scripts/drafts.py`, `tests/test_q22_leak_review_tickets.py`
2. **An escape after a routed link's host** — AC-003 AC-004
   - Files: `scripts/drafts.py`, `tests/test_q22_leak_review_tickets.py`
3. **The target's own port masked with its address** — AC-005 AC-006 AC-007
   - Files: `scripts/drafts.py`, `tests/test_q22_leak_review_tickets.py`
4. **Short session cookie warning** — AC-008
   - Files: `scripts/live_proxy.py`, `tests/test_q22_leak_review_tickets.py`

## Public Surface
- none

## Test lock
- `tests/test_q22_leak_review_tickets.py` sha256:3ffc9840dd63ec3f666ead7a8b61aea20f91b51a11d1f114edfcfbaab7f83761

## Gate log
- 2026-12-20 Stage 1: pass — plan approved by the user (app)
- 2026-12-20 Stage 2: pass
- 2026-12-20 review: security + code (rows Security and Code fired on Risk: high), chosen by the user
- 2026-12-20 Stage 3: fail — round 1: code C1-1..C1-3 high, security SR1-1 high; back to Build
- 2026-12-20 Stage 2: pass — round 1 fixes verified
- 2026-12-20 Stage 3: fail — round 2: security SR2-1 SR2-2, code C2-1 C2-2 high; user chose one more fix round (Review cap)
- 2026-12-20 Stage 2: pass — round 2 fixes verified; round 3 granted by the user
- 2026-12-20 Stage 3: fail — round 3: security SR3-1 high, code C3-1 rated high (masker hides less than main); user chose one more fix round (Review cap)
- 2026-12-20 Stage 2: pass — round 3 fixes verified; round 4 granted by the user
- 2026-12-20 Stage 3: fail — round 4: security SR4-1 high (mixed slash forms past the fallback), code PASS; user chose one more fix round (Review cap)
- 2026-12-20 Stage 2: pass — round 4 fix verified; round 5 granted by the user (security only: code r4 passed)
- 2026-12-20 Stage 3: pass — round 5 PASS; SR5-1 test-only fix
- 2026-12-20 Stage 2: pass — SR5-1/SR5-2 test-only fixes verified; round 5 stands
- 2026-12-20 Stage 3: pass

## Deviations
- 2026-12-20 docs/sdlc/changes/2026-12-20-m-q22-leak-scan-review-tickets.md What: the routing criterion (old AC-004) and the linear-time criterion (old AC-009) became Must never break lines; AC-005–AC-008 renumbered AC-004–AC-007. Why: both tests pass before the change (they guard behaviour that holds today), so no red step can record them. Effect: both tests stay in tests/test_q22_leak_review_tickets.py and run in the full suite; the plan's task AC lists keep the old numbers (task 2: AC-003; task 3: AC-004–AC-006; task 4: AC-007).
- 2026-12-20 test-change tests/test_q22_leak_review_tickets.py What: AC-007's test expects the cookie named by position (cookie 1, cookie 2) and checks the warning holds neither the cookie's name nor its value, adding a header with a control character and a token before the name. Why: security review r1 SR1-1 (a minted header's text must never be echoed); AC-007 reworded to match.
- 2026-12-20 tests/test_q22_leak_review_tickets_r1.py What: round 1's fix tests (two-layer @ spellings in userinfo; a link routed only when its authority ends after the port; links ending in ordinary text still route). Why: code review r1 C1-1, C1-2, C1-3 and security r1 SR1-3, each written failing first. Effect: a new test file, no AC of its own; it runs in the full suite.
- 2026-12-20 tests/test_q22_leak_review_tickets_r2.py What: round 2's fix tests (&amp without ; and &percnt; in userinfo; the userinfo after a link read through every % and backslash escape; links before JSON escapes and markup still route; linear time on the new runs). Why: security r2 SR2-1 to SR2-4 and code r2 C2-1 to C2-3, after the user chose one more fix round at the review cap; each written failing first. Effect: a new test file, no AC of its own.
- 2026-12-20 tests/test_q22_leak_review_tickets_r3.py What: round 3's fix tests (an uppercase escape letter after a link is not routed; uppercase hex still routes; an unrouted //ref link to a plain-name target is masked, longer names untouched). Why: security r3 SR3-1 and code r3 C3-1 (rated high), after the user chose one more fix round at the review cap; written failing first. Effect: a new test file, no AC of its own; drafts._relative_name added for the masker's fallback.
- 2026-12-20 tests/test_q22_leak_review_tickets_r4.py What: round 4's fix tests (an unrouted link to a plain-name target is masked in every slash form //, \/\/, /\/, \//; such a link still routes in every form). Why: security r4 SR4-1 and code r4 C4-1, after the user chose one more fix round at the review cap; written failing first. Effect: a new test file, no AC of its own.

## Open questions
-
