# 2026-12-14-s-windows-drafts-escape
Status: done
Process: 3
Track: S   (footprint: 2 files)
Risk: high
Top model: opus
Base: e7476de
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: e7476de tree f6dff51c540b64cdd80441d8fbeb4652745cf03d
Current: Stage 4 – Ship

## Tasks
1. **Refuse origin parts with a backslash, a colon or only dots and spaces** — AC-001
   - Files: `scripts/drafts.py`, `tests/test_drafts.py`

## Public Surface
- none

## Test lock
- `tests/test_drafts.py` sha256:8352e5bfe171ca896a48ab937551146ccdf4c3b626980deae00ef451d08c99c8

## Gate log
- 2026-12-14 Stage 1: pass
- 2026-12-14 Stage 2: pass — security r1 FAIL (test gaps fixed), r2 PASS

## Deviations
- 2026-12-14 test-change tests/test_drafts.py What: the AC-001 test asserts the exact refusal line and removes its repo in a finally. Why: security review r1 S2 (an error echoing a part of the URL would have passed).

## Open questions
-
