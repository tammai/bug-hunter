# 2026-12-20-s-set-line-login-value
Status: done
Process: 3
Track: S   (footprint: 2 files)
Risk: high
Top model: opus
Base: c7bbd39
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: c7bbd39 tree 20b27b9cb82e14ed0d4ef11309d4a71b2f44f2cf
Current: Stage 4 – Ship

## Tasks
1. **Refuse a word-shaped login value on the Set line** — AC-001 AC-002
   - Files: `scripts/drafts.py`, `tests/test_set_line_login_value.py`

## Public Surface
- none

## Test lock
- `tests/test_set_line_login_value.py` sha256:bc102fd522e58a58b7657584c2e6d6049d217ff8cc6626adc7221f2fe12fb597

## Gate log
- 2026-12-20 Stage 1: pass
- 2026-12-20 Stage 2: pass — security r1 FAIL fixed, r2 PASS

## Deviations
- 2026-12-20 tests/test_set_line_login_value.py What: AC-002 (documented Set line still passes) became a Must-never-break line with its own test. Why: it passed before the code, so the red step refused it. Effect: the plan's task line still names AC-002.
- 2026-12-20 test-change tests/test_set_line_login_value.py What: AC-001 adds escaped line breaks glued to the value and non-ASCII letters beside it. Why: security r1 SEC-1 and SEC-2 showed both passed.
- 2026-12-20 test-change tests/test_set_line_login_value.py What: AC-001 adds a Set line that only a decoding shows, its value behind a second escaped break. Why: security r2 SEC2-1 (medium, local), fixed without another round.

## Open questions
-
