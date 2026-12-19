# The Part 3/5 tickets left by 2026-11-22-m-replay-departure-tickets

## Why

**Request (verbatim, queue row Q-003, source `todo:139843e48e`):** Fix the remaining Part 3/5 tickets from 2026-11-22-m-replay-departure-tickets, starting with a `\` or drive letter in a drafts folder part escaping `~/.bug-hunter` on Windows.

**The owner's words (2026-12-19):** "Bỏ L1 ra khỏi phạm vi vì đã xong ở PR #71. Làm các mục còn lại theo cỡ L, rủi ro cao: S2-6, CR-12, R2-13, L3-1, S2-4, L3-2, S2-5." For S2 (git stderr quoting a remote): confirm it first and report before fixing.

**What's already done:**
- L1, the Windows drafts-folder escape that the request starts with, merged in [2026-12-14-s-windows-drafts-escape](2026-12-14-s-windows-drafts-escape.md) (PR #71).
- S2 merged in [2026-12-14-s-git-stderr-remote](2026-12-14-s-git-stderr-remote.md) (PR #72, `dc4b034` on `main`). There is nothing left to confirm or fix here; its own security tickets are a separate todo item.

The tickets that are left come from [2026-11-22-m-replay-departure-tickets](2026-11-22-m-replay-departure-tickets.md)'s Out of scope and Review. Two of them are about what the live proxy lets through, which matters most:

- **L3-1 / S2-4: paths the proxy forwards but a lenient server reads as `..`.** `_leaves_base` (`scripts/live_proxy.py:270`) NFKC-normalizes each decode round before it looks for dot segments, but it decodes the next round from the bytes as they were before normalizing. The checks below all pass today and return `False`, so the proxy forwards the request:
  - `/%ef%bc%85%32%65%ef%bc%85%32%65/x` decodes to `/％2e％2e/x`. A server that normalizes and then decodes reads `/../x`.
  - `/..%e2%88%95x` uses the division slash `∕`, which NFKC leaves alone but IIS-style best-fit decoders read as `/`. `/..%e2%81%84x` (fraction slash `⁄`) and `/..%e2%a7%b8x` (big solidus `⧸`) behave the same way.
- **L3-2 / S2-5: legitimate paths the proxy refuses, without saying why.** Each of these gets a bare 400 "only paths on the target, like /api/orders, are allowed", so a hunter can't tell what to change:
  - `/x/.;v=1` and `/a/./b`: a single-dot segment can't climb, but `DOT_SEGMENT` matches it.
  - `/d/%25u0041`, which is data, and `/%u0041`: every `%u` escape is refused, whatever it encodes.

The other three are cleanups:

- **S2-6:** the hunter writes its finding-v1 draft through `cat > draft.md <<'BH_DRAFT_END'` (`agents/bug-hunter.md:99`). A draft line equal to `BH_DRAFT_END`, for example one pasted from a target's response, would cut the draft short, and its remaining lines would run as commands. Nothing checks for that line today. `drafts.py check` already refuses a stray `BH_TEST_END`.
- **CR-12:** `drafts.leaks` runs once per target. Each run decodes the same text into every spelling again (`_spellings`, up to 8 rounds and 256 spellings) and repeats the checks that don't depend on the target. With a reference, `drafts.py check` decodes the draft twice, and `finding_v1.py write` decodes each of its two texts twice.
- **R2-13:** in reference mode, `finding_v1.classified` renders the draft twice. `finding` renders it from the hunter's Observed block, then `with_reference` renders it again from the fresh results and throws the first render away.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| **S2-6:** `drafts.py check` reports a line that is `BH_DRAFT_END` once stripped of whitespace (problem: "a line equal to BH_DRAFT_END would end the hunter's heredoc early"). `bug-hunter.md` tells the hunter that `/hunt` refuses such a draft. | Giving the hunter the Write tool | `tests/test_plugin_files.py:38` enforces that no agent has `Edit`/`Write`; the agents are read-only by design. The ticket names the `drafts.py` check as the other option, and it mirrors the existing `BH_TEST_END` check. |
| **CR-12:** `leaks(text, targets, replay=False)` takes every `(target, variable)` at once. It decodes `text` once and runs the checks that don't depend on a target once. The per-target host and login checks run on those same spellings. `_live_problems` and `finding_v1.write` each call it once per text. | Caching `_spellings` | One call per text is the smaller change, and there is no state to invalidate. |
| **R2-13:** `finding(text, results=None)` renders from `results` when given. `classified` passes the fresh results, and `with_reference` keeps that render instead of making a second one. Reference-mode `write` and `classify` therefore no longer parse the hunter's Observed block. | Keeping a second render just to check that block | With results given, the block is replaced, never read. `/hunt` step 3.4 runs `render` (no results) first, which still checks it. |
| **L3-1:** each decode round checks every spelling and derives the next ones: `%xx` decoded, `%u` decoded to the character and to its low byte, and the NFKC form of the bytes read as UTF-8 and as Latin-1 (when NFKC changes them), so a `%` that only NFKC produces (`％2e`, `%²e`) is decoded too. Bounded: 10 rounds (still changing → refused, as today) and 64 spellings in all (more → refused with its own reason), checked in sorted order so a refusal's reason is the same in every run. | Refusing every non-ASCII byte in a decoded path | `/caf%C3%A9` and `/%E6%97%A5%E6%9C%AC` are real paths (`test_live_proxy.py:174`). |
| **S2-4 (round 1, fail closed):** a run of two or more dots is a dot segment unless a name character (a letter, digit, `_`, `-` or `~`) touches it on either side. So a slash or backslash lookalike (`∕`, `⁄`, `⧸`, `∖`, `⧹`, and the Yen and Won signs that Windows best-fit reads as `\`) ends it, without a list. | A list of separators (round 1's first build) | Security review r1 H-1 found the Yen and Won signs missing from the list; a list of separators stays one spelling behind. |
| **L3-2:** a segment counts as a dot segment only if it holds two or more dots and nothing but dots and whitespace (`..`, `...`, `. .`, `..;`). A single `.` with whitespace, `;`, `?` or `#` after it passes. | Keeping single dots refused | A single-dot segment means "this folder", however a server trims it, so it can't leave the base. `...` and `.. ` stay refused, because servers that trim trailing dots and spaces read them as `..` (S-1 of the earlier review). **This narrows a security check: owner's call at approval.** |
| **L3-2, `%u`:** a `%uXXXX` escape is decoded the way IIS does it, to that character's UTF-8, in the same round as `%xx`, and the result is checked like any other path. `%u0041` is `A` and passes; `%u002e%u002e` is `..` and is refused. A `%u` holding a surrogate (`%ud800`) is refused. | Refusing every `%u` (today) | The escape is only dangerous for what it decodes to, and decoding it lets the dot and slash checks see that. **Also narrows a check: owner's call.** |
| **S2-5:** `_leaves_base` returns the reason as text (`None` when the path stays in the base). The proxy's 400 `error` and its log entry's note name that reason, for example "a segment of only dots and spaces (`..`, `...`, `..;`) can climb out of the base path". | A separate error code per reason | The hunter reads the `error` text; one sentence per reason is what L1/S2-5 asked for. The only caller is `_forward` (`live_proxy.py:575`). |

**How the build runs:** inline, in one part, test-first in a new `tests/test_q3_replay_leftovers.py`. The earlier test's `/.%20/x` moves from the refused list to the allowed list (L3-2).

**Proposals not asked for:** none. A random per-run heredoc delimiter for the hunter was considered and dropped: neither the ticket nor the request asks for it.

## Acceptance criteria

- **AC-001** (S2-6) Given a finding-v1 draft holding a line `BH_DRAFT_END` (with or without surrounding spaces), `drafts.py check` prints a problem line naming `BH_DRAFT_END` and exits 1. A draft where `BH_DRAFT_END` appears inside a longer line passes that check.
- **AC-002** (CR-12) `drafts.py check --target <t> --reference <r>` decodes the draft into its spellings once, not once per target, and prints the same problem lines as before for a draft leaking each target's host, each account's login and the account header.
- **AC-003** (CR-12) `finding_v1.py write` with both targets decodes each of its two texts (the observed text and the draft) once, and still refuses a finding that echoes either target's host.
- **AC-004** (R2-13) `finding_v1.py write` with `--rebuild` and `--reference` renders the draft once, and the written finding's `draft` is the same as before: Steps rendered from the fresh results, Observed holding them.
- **AC-005** (L3-1) Given a target whose base path is `/api` behind the proxy, a request path that climbs out only once NFKC has produced a `%` (`/%ef%bc%85%32%65%ef%bc%85%32%65/x`, and the same encoded once more) gets a 400 from the proxy, and the target receives no request.
- **AC-006** (S2-4) Paths that climb through a slash or backslash lookalike (`/..%e2%88%95x`, `/..%e2%81%84x`, `/..%e2%a7%b8x`, `/..%e2%88%96x`, `/..%e2%a7%b9x`, and `/a%e2%88%95..%e2%88%95..%e2%88%95x`) get a 400, and the target receives nothing. `/a%e2%88%95b` reaches the target.
- **AC-007** (L3-2) These paths reach the target: `/x/.;v=1`, `/a/./b`, `/a/.%20/b`, `/d/%25u0041` and `/%u0041`. These still get a 400: `/a/.../b`, `/..;/x`, `/..%20/x`, `/%u002e%u002e/x`, `/%25u002e%25u002e/x`, `/%u2215..%u2215x` and `/%ud800`.
- **AC-008** (S2-5) Each refusal by `_leaves_base` names its reason in the 400's JSON `error` and in the proxy log entry's note. There are three reasons: a dot segment, encoding deeper than 10 rounds, and a byte or escape no strict decoder accepts (NUL, overlong UTF-8, a surrogate `%u`). Each reason has its own sentence, and none of them quotes the path.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q3_replay_leftovers.py › test_a_draft_end_line_fails_the_check | `uv run pytest tests/test_q3_replay_leftovers.py -k test_a_draft_end_line_fails_the_check` |
| AC-002 | tests/test_q3_replay_leftovers.py › test_check_decodes_the_draft_once_for_both_targets | `uv run pytest tests/test_q3_replay_leftovers.py -k test_check_decodes_the_draft_once_for_both_targets` |
| AC-003 | tests/test_q3_replay_leftovers.py › test_write_decodes_each_text_once_for_both_targets | `uv run pytest tests/test_q3_replay_leftovers.py -k test_write_decodes_each_text_once_for_both_targets` |
| AC-004 | tests/test_q3_replay_leftovers.py › test_reference_mode_renders_the_draft_once | `uv run pytest tests/test_q3_replay_leftovers.py -k test_reference_mode_renders_the_draft_once` |
| AC-005 | tests/test_q3_replay_leftovers.py › test_a_percent_made_by_nfkc_is_decoded | `uv run pytest tests/test_q3_replay_leftovers.py -k test_a_percent_made_by_nfkc_is_decoded` |
| AC-006 | tests/test_q3_replay_leftovers.py › test_slash_lookalikes_end_a_segment | `uv run pytest tests/test_q3_replay_leftovers.py -k test_slash_lookalikes_end_a_segment` |
| AC-007 | tests/test_q3_replay_leftovers.py › test_single_dots_and_harmless_u_escapes_pass | `uv run pytest tests/test_q3_replay_leftovers.py -k test_single_dots_and_harmless_u_escapes_pass` |
| AC-008 | tests/test_q3_replay_leftovers.py › test_a_refusal_names_its_reason | `uv run pytest tests/test_q3_replay_leftovers.py -k test_a_refusal_names_its_reason` |

## Must never break

- Every path that `test_every_spelling_of_a_dot_segment_leaves_the_base` refuses today is still refused, except `/.%20/x`, a single dot plus a space. Every path it allows is still allowed, including `/items/100%25`.
- `encoded(MAX_DECODES + 1)` is still refused. A path that stays the same after decoding passes in one round.
- `drafts.py check` prints the same problem lines for every draft that doesn't hold a `BH_DRAFT_END` line, and `finding_v1.py write` writes the same JSON for the existing fixtures (`tests/test_finding_v1.py`, `tests/test_reference.py`, `tests/test_departures.py` unchanged and passing).
- The header allow-list beside a second target and the one-target header pass-through are untouched.

## Failure modes

- **Untrusted input, the request path:** every new decoding (NFKC from UTF-8 and Latin-1, `%u` and its low byte) runs inside the same 10-round bound and a 64-spelling cap, both refusing when hit → AC-005, AC-007.
- **Untrusted input in the error text:** the reason is fixed text and never echoes the path → AC-008.
- **Untrusted input in drafts:** a target's response pasted into a draft can hold the heredoc's end line → AC-001.
- **Concurrency, persisted data, deploy and rollback:** none. The proxy keeps no new state, and the finding JSON doesn't change shape.

## Out of scope

- L1 (the drafts-folder escape) and S2 (git stderr): both already merged (see Why).
- Giving the hunter the Write tool (Decisions).
- The open tickets from 2026-12-14-s-windows-drafts-escape's and 2026-12-14-s-git-stderr-remote's security reviews: separate todo items.
- S2-7's private-runner half and contracts' departure-ID pattern: upstream.

## Review

- **What fired:** a security review (`Risk: high`: request paths reach the proxy that holds account tokens) and a code review (track L, `Risk: high`, a Public Surface). The orchestrator ran both on `sdlc:code-reviewer` (opus), self-chosen as L. Reports are in `.sdlc/.work/findings/2026-12-19-l-q3-replay-departure-leftovers/`.
- **Verdicts:**
  - Round 1: security FAIL (H-1, M-1), code FAIL (M1, M2).
  - Round 2: security PASS, code PASS. Their medium and low bugs were fixed after that, each test first, and closed by `verify.py`.
- **High finding and its fix:**
  - **H-1:** the separator list missed the Yen and Won signs (and their fullwidth forms), which Windows best-fit reads as `\`. `/..%c2%a5x` was forwarded. `DOT_SEGMENT` now fails closed: a run of two or more dots counts unless a letter, digit, `_`, `-` or `~` touches it. The separator list is gone.
- **Medium and low bugs, fixed the same way:**
  - **Round 1:**
    - Security M-1 and code M3/M4: the spelling cap has its own reason and a test, and the Decisions state the real bound.
    - Code M1 and L2: `every_leak` returns one list per target, so `drafts.py check` and `write` keep their per-target order.
    - Code L1: spellings are checked in sorted order, so a refusal names the same reason in every run.
    - Security L-1 and L-2 (unconfirmed, then confirmed by their tests): `%u012e` (low byte) and `%25%b2e` (Latin-1, then NFKC) are spelled out and refused.
    - Code F1, F2, F4.
  - **Code M2:** reported as unconfirmed and not reproducible in origin form: http.server collapses a leading `//` first. A test pins the answer.
  - **Round 2:**
    - Code N1: the same crash was real in absolute form (`GET http://<proxy>//[/../x`). The proxy now collapses that path's leading `//` the same way.
    - Security M-3, code N2 and security L-4: the dot run is matched whole and read as UTF-8 only, so `wait...`, `/[...slug]`, `.. a` and `日本..` pass again.
    - Code N4: `write` with no targets decodes nothing.
    - FP2 and FP3: comment and reason wording.
- **Tickets** (left open in `docs/sdlc/todo.md`):
  - Security M-2 and code M5: the `BH_DRAFT_END` check runs after the hunter's heredoc has already run, so it drops a cut draft but can't undo commands. The structural fix is a random delimiter per run, or a `replay` that reads the draft from stdin.
  - Code N3 (unconfirmed): long non-ASCII paths behind a `%25` layer may take extra rounds through the Latin-1 child. The probe is 30 mixed CJK, Greek and accented characters, encoded once and then twice.
  - Security L-3: `every_leak` with no targets now returns `[]` (fixed by N4), so it doesn't apply.
- **Drift and manual checks:**
  - **Deviations** (each in the state file):
    - `leaks` kept its signature beside the new `every_leak`;
    - `/.%20/x` moved to the allowed list in `tests/test_live_proxy.py`;
    - round-1 and round-2 fixes;
    - AC-008's fourth reason (too many spellings);
    - `.fake/` files written by the SDLC Loop app, which are not committed.
  - **Not in this change:** L1 and S2 were already merged (#71, #72).
  - **Tests:** `verify.py` passes on tree `e764918ab82e5026169c3fe2a7399659e73de03f` (re-run after excluding `.fake/` locally), with the full `uv run pytest` and lint. AC-001 to AC-008 failed first, then passed.
- **Lessons filed:** two lines in [recurring-defects.md](../recurring-defects.md):
  - a separator list beside a `..` run;
  - a lookaround run check that starts or stops mid-run.
