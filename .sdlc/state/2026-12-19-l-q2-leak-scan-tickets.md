# 2026-12-19-l-q2-leak-scan-tickets
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-19-l-q2-leak-scan-tickets.md   (this feature's record for people)
Track: L   (sized up because: queue row sized L: tickets across five modules; footprint: 9 files)
Risk: high   (untrusted input; hosts and logins into public issues and to agents)
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-19
Base: ed46292
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: ed46292 tree 132a40217e22540701be9b5ae0d1a2616dedb641
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline, one part; tasks in order, leaks first

## Handoff
- SR1-5: live_proxy._send keeps [:MAX_BODY] at scripts/live_proxy.py:669; refuse before mask, like the compressed-body 502 at :617
- SR1-6: scope._depends_on scripts/scope.py:274 reads package.json unguarded; browser.detect scripts/browser.py:96,105 checks is_symlink on the file only; browser.py must not import scope (runs alone)
- SR1-7: oracle.build scripts/oracle.py:334 walks os.path.abspath(spec), which collapses .. before the link check
- SR4-3: drafts.LOOPBACK scripts/drafts.py:357 and _loopback() :394 are shared by _host_patterns and _link_pattern (scan and masker)
- CR4-3: _holds_login blanks only the checked account's placeholders (own, scripts/drafts.py:~240); leaks() loops accounts at :182; _forms check is case-sensitive substring
- news://: at('(?:(?<=http)|(?<=ws))') in _host_patterns matches the tail of news
- Stack filter: browser._lines scripts/browser.py:166
- Scratch probes for every bug: /private/tmp/claude-501/s/690722242346/scratchpad/probe*.py

## Tasks
1. **Refuse an over-cap response before masking** — AC-001
   - Files: `scripts/live_proxy.py`, `tests/test_q2_leak_tickets.py`
2. **Folder-link guard for package.json and lock-file readers** — AC-002
   - Files: `scripts/scope.py`, `scripts/browser.py`, `tests/test_q2_leak_tickets.py`
3. **Walk the spec path as written** — AC-003
   - Files: `scripts/oracle.py`, `tests/test_q2_leak_tickets.py`
4. **Every 127/8 address and :: as loopback** — AC-004
   - Files: `scripts/drafts.py`, `tests/test_q2_leak_tickets.py`, `tests/test_drafts_scan_time.py`
5. **Login after is-colon line break, unquoted attributes, empty value ends the look** — AC-005 AC-006 AC-010
   - Files: `scripts/drafts.py`, `tests/test_q2_leak_tickets.py`, `tests/test_drafts_scan_time.py`
6. **Userinfo look steps over tab, LF, CR; news:// is no default-port scheme** — AC-007 AC-009
   - Files: `scripts/drafts.py`, `tests/test_q2_leak_tickets.py`
7. **Every account's placeholders blanked before login checks** — AC-008
   - Files: `scripts/drafts.py`, `tests/test_q2_leak_tickets.py`
8. **Drop only stack frames from browser errors** — AC-011
   - Files: `scripts/browser.py`, `tests/test_q2_leak_tickets.py`
9. **Leave the out-of-scope tickets in the todo** — AC-001
   - Files: `docs/sdlc/todo.md`

## Public Surface
- none

## Test lock
- `tests/test_q2_leak_tickets.py` sha256:b9c23b443ee57162e725b45dd8795cbf1c02299e29279207d7481e38a648b7fd

## Gate log
- 2026-12-19 Define: plan written; L self-check: (1) every named ticket maps to an AC or Out of scope with reason, (2) open questions: one, (3) security decisions need the owner per the queue row -> doubt, (4) nothing irreversible. Waiting for the owner's approval in the control app.
- 2026-12-19 Stage 1: pass — plan approved by the owner in SDLC Loop (L, self-check doubt on check 3: security decisions)
- 2026-12-19 Stage 2: pass — verify PASS; Security (risk high) and Code (L, risk high) fire
- 2026-12-19 review: ran security (Risk: high) and code (L, Risk: high), self-chosen: L
- 2026-12-19 Stage 3: fail — review r1 FAIL: security SR1-1..SR1-6, code C1..C5; fixing test first
- 2026-12-19 Stage 2: pass — r1 fixes verified; round 2 closing check: security and code
- 2026-12-19 Stage 3: pass — r2 PASS both; SR2-1 fixed test first, verify reruns in Build (Review's command budget killed it)
- 2026-12-19 Stage 2: pass — SR2-1 fixed and verified; round 2 PASS for security and code
- 2026-12-19 Stage 3: pass

## Deviations
- 2026-12-19 test-change tests/test_q2_leak_tickets.py What: AC-001's under-cap check expects '<redacted> at <target>', not 'Bearer <redacted> at <target>'. Why: the masker hides the account's whole header value (Bearer and token) before its parts, as it always has; the test's expectation was wrong, not weakened. Effect: none on the code.
- 2026-12-19 review r1 fixes What: news:// excluded only as news/snews, so an undecoded escape before http/ws never hides a URL (SR1-1, C1); only an empty quoted pair ends the login look (SR1-2, C2); placeholders blanked case-sensitively and only as $NAME_AUTH, ${NAME_AUTH} and ACCEPT_ACCOUNT_NAME (SR1-3); a login after is: plus markup on the next line (SR1-4); unquoted attribute values after a quoted name (SR1-5, C3); SHORT_START lets short IPv4 forms start after an escape ending in a digit, shared by 127/8 and 0.0.0.0, and the unreachable 127.0.0.1 short-form branch removed (SR1-6, C6, C8); browser FRAME covers every frame shape and only lines of 300 characters or fewer (C5); comment and message fixes (F1, F2). Why: review round 1. Effect: tests in tests/test_q2_leak_tickets_r1.py (MAX_BODY boundary pinned, C4); change file Decisions reworded above Review for these rows; timings linear.
- 2026-12-19 review r2 fix What: an empty quoted pair counts only with no quote before it, so the end of a triple quote before a line break or space is no empty value (SR2-1, a regression from r1's empty rule); change file's empty-pair and CR4-3 rows reworded to match the code (own account's placeholder exclusion unchanged, ticket SR2-2/C2-1). Why: review round 2, a local correction inside lines this change touches. Effect: test in tests/test_q2_leak_tickets_r2.py; no further review round.
- 2026-12-19 .fake/log .fake/received .fake/session-start What: an untracked .fake/ folder appears in the repo root during verify.py runs (and the reviewers' runs); it holds 'started' lines and empty marker files. Why: no tracked file, test or plugin script names it, and a plain 'uv run pytest' (750 passed) and each test file run alone leave nothing, so something in the environment writes it; not part of this change. Effect: deleted after each run, never staged or committed.

## Open questions
