# 2026-12-20-s-q19-git-stderr-leftovers
Status: done
Process: 3
Track: S   (footprint: 2 files)
Risk: high
Top model: opus
Base: 428c287
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: 428c287 tree c2575c8d08efd4b38a285a249544eb6209c17aa1
Current: Stage 4 – Ship

## Tasks
1. **Mask unconfigured hosts, server text and spaced or double-quoted URLs in git's error line** — AC-001, AC-002, AC-003
   - Files: `scripts/drafts.py`, `tests/test_q19_git_error_leftovers.py`

## Public Surface
- none

## Test lock
- `tests/test_q19_git_error_leftovers.py` sha256:f71cb5460ecefc1667e1b8843ce783e0928502b4a0e25d55d41a4fc67f5fec63

## Gate log
- 2026-12-20 Stage 1: pass
- 2026-12-20 Stage 2: pass — security r1 PASS, SEC-5 fixed, rest ticketed

## Deviations
- 2026-12-20 test-change tests/test_q19_git_error_leftovers.py What: AC-003 adds an unclosed single or double quote before a token. Why: found while building: text after an unclosed opening quote that starts with a space was kept.
- 2026-12-20 test-change tests/test_q19_git_error_leftovers.py What: the readable-error test adds 'unable to look up current user'. Why: security review r1 SEC-5 (the host-reason mask hit ordinary words after look up).

## Open questions
-
