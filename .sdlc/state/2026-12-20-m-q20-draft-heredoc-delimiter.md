# 2026-12-20-m-q20-draft-heredoc-delimiter
Status: done
Process: 3
Change: docs/sdlc/changes/2026-12-20-m-q20-draft-heredoc-delimiter.md   (this feature's record for people)
Track: M   (sized up because: —; footprint: 5 files)
Risk: high   (untrusted target text reaching the hunter's shell (security M-2))
Top model: opus   (fable only if the user chose it)
Commands: test: `uv run pytest`
Started: 2026-12-20
Base: c7bbd39
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: c7bbd39 tree 274b53bf6c965b170f04012c17d3d21d978818ca
Current: Stage 4 – Ship

## Stages
- [x] 1 Define   — the change file, the plan sections below
- [x] 2 Build
- [x] 3 Review   — the change file's ## Review
- [ ] 4 Ship     — PR: (Learn: knowledge, recurring-defects.md)

## How the build runs
inline: this session builds it, one part

## Handoff
- drafts.py's BH_DRAFT_END check: scripts/drafts.py:195-199; subcommands: scripts/drafts.py:815-845
- hunter heredoc instruction: agents/bug-hunter.md:99; /hunt reference agents bullet: commands/hunt.md:118
- N3 probed in Define: 4 rounds/4 spellings once encoded, 5/5 twice; nothing to fix, only a pinning test

## Tasks
1. **drafts.py delimiter and the widened check** — AC-001 AC-002
   - Files: `scripts/drafts.py`
2. **Hunter and /hunt use the per-run delimiter** — AC-003 AC-004
   - Files: `agents/bug-hunter.md`, `commands/hunt.md`
3. **Tests, N3 pin and changelog** — AC-001 AC-002 AC-003 AC-004 AC-005
   - Files: `tests/test_q20_draft_delimiter.py`, `CHANGELOG.md`

## Public Surface
- command `drafts.py delimiter` — AC-001

## Test lock
- `tests/test_q20_draft_delimiter.py` sha256:95b742f2c5b1afa5c4a7f3c8017652e670583a59522d35aa8325ac60a7c92f60

## Gate log
- 2026-12-20 Stage 1: pass — plan approved by the user (app)
- 2026-12-20 Stage 2: pass
- 2026-12-20 Stage 3: fail — review r1: code C1 (= security S1) fixed test first
- 2026-12-20 Stage 2: pass
- 2026-12-20 Stage 3: pass

## Deviations
- 2026-12-20 docs/sdlc/changes/2026-12-20-m-q20-draft-heredoc-delimiter.md What: AC-005's row is manual, naming its pinning test. Why: N3 was probed in Define and isn't a bug, so the test passes before the change and the red step refuses it. Effect: it runs in every full suite, without a red record.
- 2026-12-20 tests/test_q20_draft_delimiter_r1.py What: round-1 tests for a hunter without DRAFT_END and a <DRAFT_END> line in a draft. Why: review r1 code C1 / security S1. Effect: the hunter writes no draft without its delimiter; drafts.py check also refuses <DRAFT_END>.

## Open questions
-
