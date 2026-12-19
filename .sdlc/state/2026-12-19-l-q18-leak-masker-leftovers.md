# 2026-12-19-l-q18-leak-masker-leftovers
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-19-l-q18-leak-masker-leftovers.md   (this feature's record for people)
Track: L   (sized up because: twelve tickets across five modules; footprint: 7 files)
Risk: high   (secrets: logins and target hosts reaching agents and public drafts; untrusted input to regexes)
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-19
Base: 5e2096e
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 5e2096e tree fd7263d846f7cc2e170d0b53eed79b5fcfa977a8
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: this session builds it, one part

## Handoff
- Masker and leak scan share _host_patterns/_link_pattern (drafts.py:506,556); SHORT_START at drafts.py:438
- LOCAL_HOSTS membership: drafts.py:520,561 and live_proxy.py:285 (_place); leave live_proxy.py:98 alone
- HEAD Content-Length relay: live_proxy.py:686-689
- _holds_login own/named: drafts.py:311-333; placeholder blanking in every_leak drafts.py:246-251; Set line found at drafts.py:203
- browser FRAME/WHERE: browser.py:175-181; secrets_scan._text/_scan_file: secrets_scan.py:242,267; oracle spec_abs: oracle.py:335
- Review reports with every input: .sdlc/.work/findings/2026-12-19-l-q2-leak-scan-tickets/

## Tasks
1. **Masker short forms after layered escapes (SHORT_START)** — AC-001
   - Files: `scripts/drafts.py`, `tests/test_q18_leak_masker.py`
2. **Octal and short-zero loopback forms** — AC-002
   - Files: `scripts/drafts.py`
3. **Any loopback or unspecified address target counts as localhost** — AC-003
   - Files: `scripts/drafts.py`, `scripts/live_proxy.py`
4. **Userinfo look stops only where an authority ends** — AC-004
   - Files: `scripts/drafts.py`
5. **HEAD Content-Length forwarded only when numeric** — AC-005
   - Files: `scripts/live_proxy.py`
6. **Drop the own-account exclusion; blank bare placeholders on the Set line** — AC-006 AC-007
   - Files: `scripts/drafts.py`
7. **Boolean attribute, tag and list number before a login** — AC-008
   - Files: `scripts/drafts.py`
8. **JSON-escaped empty pair** — AC-009
   - Files: `scripts/drafts.py`
9. **FRAME linear and its shapes** — AC-010
   - Files: `scripts/browser.py`
10. **secrets_scan never reads through a linked folder** — AC-011
   - Files: `scripts/secrets_scan.py`
11. **Drive-relative spec path on Windows** — AC-012
   - Files: `scripts/oracle.py`

## Public Surface
- none

## Test lock
- `tests/test_q18_leak_masker.py` sha256:922357641db34f3e084aebaae5702aadc047139fecf34c15020ee589438b6dd6

## Gate log
- 2026-12-19 Stage 1: pass — owner approved the plan in the dashboard (SR2-6 by SHORT_START, not masker decoding; C7 leaves live_proxy.py:98)
- 2026-12-19 Stage 2: pass
- 2026-12-19 review: ran security and code (Risk: high; L), self-chosen: L; no dependency audit: no runtime dependencies, none changed
- 2026-12-19 Stage 3: fail — round 1: security FAIL (SR1-1, SR1-2, SR1-3), code FAIL (C1-1 to C1-4); fixing those plus C1-5, C1-7, C1-8, C1-10, C1-12 (bugs in touched code)
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: fail — round 2: security FAIL (SR2-1), code FAIL (C2-1), one class; owner chose one more fix round (Review cap): Set-line blanking becomes an allowlist of the documented form
- 2026-12-19 Stage 2: pass
- 2026-12-19 Stage 3: pass — round 3 PASS (security, code); SR3-1 (medium, regression from the round-3 fix) fixed test-first; back for verify, which Review's budget can't hold
- 2026-12-19 Stage 2: pass — SR3-1 fixed; verify PASS; round 3 reports stand
- 2026-12-19 Stage 3: pass

## Deviations
- 2026-12-19 test-change tests/test_q18_leak_masker.py What: AC-011's test made a second repo with make_repo, which reuses one folder (FileExistsError); it now scans one repo, then moves cfg out and links it back. Why: it failed for the wrong reason at the red step.
- 2026-12-19 test-change tests/test_q18_leak_masker.py What: AC-007's last refusal case was a lower-case ops42x_auth on the Set line; it is now the login OPS42X itself written on that line. Why: the login is OPS42X, and lower-case text never held it, so that case could not be refused by any correct scan.
- 2026-12-19 scripts/secrets_scan.py What: a copy of scope._linked's walk instead of importing it. Why: scope imports secrets_scan, so the import would be circular. Effect: two copies of the walk, like browser.py's.
- 2026-12-19 scripts/browser.py What: the frame filter is plain string steps (_frame) and one anchored search, not one FRAME regex. An absolute path may hold a space at the top level. Why: test_q2_leak_tickets_r1 pins 'at /my dir/spec.js:4:5' as a frame. Effect: 'at 12/19/2026 10:30:45' is kept, and 2,000 hostile lines take milliseconds.
- 2026-12-19 test-change tests/test_q18_leak_masker.py What: imports sorted by ruff (I001). Why: lint. No assertion changed.
- 2026-12-19 tests/test_drafts.py What: test_login_value_that_is_a_common_word_only_counts_as_a_credential's bare `MEMBER_AUTH` (member's login header) mention moves onto a 'Set before running:' line, where it must still be clean; the prose part is unchanged. Why: with the owner's SR2-3 choice A, a bare MEMBER_AUTH counts as a field name outside that line. The owner chose this in the dashboard.
- 2026-12-19 tests/test_drafts.py What: the bare `MEMBER_AUTH` mention in test_login_value_that_is_a_common_word_only_counts_as_a_credential moves onto a 'Set before running:' line. Why: owner's SR2-3 choice A (asked in the dashboard). Effect: a bare MEMBER_AUTH outside that line now counts as a field name; the prose part is still clean.
- 2026-12-19 test-change tests/test_q18_leak_masker.py What: AC-010's hostile line is " (/" * 98 (298 characters), not * 99. Why: review r1 C1-2: 301 characters is over FRAME_MAX, so neither old nor new code ever matched it and the timing went unproven. Effect: the AC-010 text says 98 too.
- 2026-12-19 tests/test_q18_leak_masker_r1.py What: a new test file for the round-1 fixes (SR1-1/C1-1, SR1-2, C1-7, SR1-3/C1-10/C1-12, C1-4, C1-8, C1-3). Why: review round 1. Effect: none beyond those tests.
- 2026-12-19 scripts/oracle.py What: a small _absolute(spec, abspath) helper makes a relative spec path absolute from its anchor. Why: review r1 C1-3: a root-relative Windows path (\repo\spec) crashed relative_to(drive); the helper's abspath argument lets the Windows forms be tested with PureWindowsPath on any OS. Effect: AC-012's logic now has a test that runs everywhere; the junction case is still manual.
- 2026-12-19 docs/sdlc/changes/2026-12-19-l-q18-leak-masker-leftovers.md What: AC-007's last refusal case reads 'the login OPS42X itself written on the Set line' (was a lower-case ops42x_auth), and AC-010 says * 98. Why: review r1 C1-5: the ACs must say what their tests prove. Effect: wording only.
- 2026-12-19 scripts/drafts.py tests/test_q18_leak_masker_r2.py What: on the Set line only the documented form is blanked, a backticked `NAME_AUTH` followed by its description, a comma or the line end; a new test file pins it. Why: review r2 SR2-1/C2-1 (same class as r1's SR1-1): a lookahead listing what may follow let **NAME_AUTH**=…, NAME_AUTH is … and other spellings lose their value's context; the owner chose one more fix round. Effect: an unbackticked NAME_AUTH on the Set line counts as a field again (the safe side); bug-hunter.md's format is unchanged.
- 2026-12-19 scripts/drafts.py tests/test_q18_leak_masker_r2.py What: _setup_blanked keeps a backticked NAME_AUTH that ends the Set line when the next line opens with a colon or equals sign (VALUE_NEXT); the lookahead's dead CR branch is gone. Why: review r3 SR3-1 (medium, a regression from the round-3 fix) and C3's nit; a local correction inside lines this change touches, closed by verify. Effect: a line-ending MEMBER_AUTH followed by ': sunflower' on the next line is refused again.

## Open questions
-
