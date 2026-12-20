# 2026-12-20-l-q21-leak-masker-tickets
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-20-l-q21-leak-masker-tickets.md   (this feature's record for people)
Track: L   (sized up because: 11 review tickets across four modules; footprint: 6 files)
Risk: high   (masker and leak scan keep logins and target hosts out of agents and public drafts (secrets); untrusted input reaches regexes)
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-20
Base: 417ccca
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 417ccca tree e11057f9c82f66e9796fa28c18e09edc2e4567bb
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: this session builds it, one part

## Handoff
- Ticket inputs and reviewer probes: .sdlc/.work/findings/2026-12-19-l-q18-leak-masker-leftovers/ (security-r1/r2, code-reviewer-r1..r3)
- SHORT_START: scripts/drafts.py:482; used by _ip_spellings (0.0.0.0 guard, :523) and _loopback_net (:540-541)
- Masker cost today (1 MB, this Mac): loopback digits 0.51 s vs domain 0.035 s; prose 0.047 s
- HEAD Content-Length relay: scripts/live_proxy.py:707-711; mask is in scope there
- Set-line blanking: drafts.every_leak bare pattern and _setup_blanked (scripts/drafts.py:262-291); placeholder pattern :265
- Login look after is: — drafts._holds_login field/gap/attr/bare/empty (scripts/drafts.py:365-405)
- Frame filter: browser._frame and _location (scripts/browser.py:184-219)
- secrets_scan._scan_file and its copied _linked (scripts/secrets_scan.py:241-276); scope imports secrets_scan at module level

## Tasks
1. **Escapes by kind before a short form, one gated SHORT_START** — AC-001 AC-002
   - Files: `scripts/drafts.py`, `tests/test_q21_leak_masker.py`
2. **_local reads dotted IPv4 via inet_aton; HEAD Content-Length masked** — AC-003 AC-004
   - Files: `scripts/drafts.py`, `scripts/live_proxy.py`, `tests/test_q21_leak_masker.py`
3. **Leak scan: valueless placeholders, Set-line names, escaped empty pairs, the is: run** — AC-005 AC-006 AC-007 AC-008
   - Files: `scripts/drafts.py`, `tests/test_q21_leak_masker.py`
4. **Frame filter: dated places and bare eval text kept** — AC-009
   - Files: `scripts/browser.py`, `tests/test_q21_leak_masker.py`
5. **secrets_scan opens through folder handles with O_NOFOLLOW; scope._linked imported** — AC-010
   - Files: `scripts/secrets_scan.py`, `tests/test_q21_leak_masker.py`
6. **Tick the todo item's done tickets** — AC-001
   - Files: `docs/sdlc/todo.md`

## Public Surface
- none

## Test lock
- `tests/test_q21_leak_masker.py` sha256:573461ee7bd7311783dd7c5525944d0a8411782f2189263da633a75b8a61e7a3

## Gate log
- 2026-12-20 Stage 1: pass — plan self-approved (L): every ticket in the request maps to an AC (C1-11 under AC-010); no open questions; trade-offs settled by Q-018's out-of-scope and the owner's-call tickets left out; nothing irreversible
- 2026-12-20 Stage 2: pass
- 2026-12-20 review: ran security and code (Risk: high; L), self-chosen: L
- 2026-12-20 Stage 3: fail — code r1 FAIL: C1-1, C1-2 (high), C1-3..C1-7; security r1 pending
- 2026-12-20 Stage 2: pass — r1 findings fixed test first (tests/test_q21_leak_masker_r1.py)
- 2026-12-20 Stage 3: pass — security r2 PASS; SEC2-1 (medium, local) fixed test first; verify reruns in Build (Review's budget can't hold it)
- 2026-12-20 Stage 2: pass — r2 PASS both; SEC2-1, C2-1, C2-2, C2-3 fixed test first; verify PASS
- 2026-12-20 Stage 3: pass

## Deviations
- 2026-12-20 scripts/drafts.py What: C2-7's attribute run beside value= is bounded at 32 attributes, not 512 characters. Why: a count bound fits the existing attr/bare pieces without a second run shape, and stays linear. Effect: a 33rd attribute before value= is missed.
- 2026-12-20 scripts/drafts.py What: C2-5's Set-line rename lower-cases the account's name (OPS42X_AUTH -> ops42x_AUTH) instead of writing `_AUTH`. Why: `_AUTH` dropped the context a cookie named member_auth gives (test_q18_leak_masker_r2 caught MEMBER_AUTH is sunflower). Effect: none on the ACs.
- 2026-12-20 scripts/live_proxy.py What: the relayed status reason is masked, and a response header whose name masking would change is dropped (security r1 SEC-3, pre-existing). Why: the reason phrase and header names are the target's text, the same class as SR1-5. Effect: a header named after the target's host or a login no longer reaches the agent.
- 2026-12-20 tests/test_q21_leak_masker_r1.py What: a new test file for the review round 1 findings (C1-1 to C1-8, SEC-3). Why: the round's fixes are each proved test first, and the locked AC file stays unchanged. Effect: none on the ACs.
- 2026-12-20 scripts/drafts.py What: supersedes the lower-casing line above: the Set-line name that isn't blanked is now read as PASSWORD (code r1 C1-3). Why: lower-casing over-refused an account whose login is its lower-case name. Effect: none on the ACs.
- 2026-12-20 tests/test_q21_leak_masker_r2.py What: a new test file for security r2's SEC2-1 (a cookie pair taken as a placeholder's scheme). Why: the fix, local to the C1-8 lines, is proved test first. Effect: only a token-shaped scheme word of the account's own headers is stripped.

## Open questions
-
