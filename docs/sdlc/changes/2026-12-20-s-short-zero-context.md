# The short zero form after a bracket, comma or letter is ordinary text

## Why

Request (verbatim): "Sửa các vấn đề còn lại của T-031 (sdlc Q-018: …): … Owner's call: the short zero loopback form makes the masker hide ordinary text like items[0:5000]." The owner chose option 3a in the dashboard on 2026-12-20. The masker still hides the short zero form, except when an opening bracket, a brace, a parenthesis, a comma or a letter or digit stands right before it. So `items[0:5000]` is kept, while `http://0:5000` and a form after a space are still masked.

Proof: for a target at `http://localhost:5000`, the masker turns `items[0:5000]` into `items[<target>]`, and `drafts.leaks` refuses a draft quoting it. Root cause: `_loopback_net`'s short form `0++(?:\.0++){0,3}` starts after `SHORT_START`, which only rules out a digit or a dot before it.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| The short forms of 0.0.0.0 (`0`, `0.0`, `0.0.0`) start after `ZERO_START`. It is `SHORT_START` with ASCII letters, `[`, `{`, `(` and `,` also ruled out right before the form. The escape lookbehinds are kept, so `\400:5000` and `%200:5000` are still masked. | Dropping the short zero forms (3b); keeping them as they are (3c) | The owner chose 3a. |
| Letters are ASCII only. A letter of another script (`é0:5000`), `_`, `@`, `=`, `"` and `:` before the form still mask it. | Any Unicode letter | The masker's rule is that a letter of another script must never hide a host (`_host_patterns`). |
| `0.0.0.0` written whole, and 127's short forms (`127.1`), keep `SHORT_START`. | Applying the new start to them too | Neither shows up in ordinary text. The owner's call was about the short zero form only. |

## Acceptance criteria

- **AC-001** Given a loopback target on port 5000, when a response or a draft holds `items[0:5000]`, `{0:5000}`, `(0:5000)`, `a,0:5000`, `x0:5000`, `Z0.0:5000`, `items[0.0:5000]` or `buf[0.0.0:5000]`, then the masker leaves it as it is and the leak scan passes it.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_short_zero_context.py › test_short_zero_form_after_a_bracket_comma_or_letter_is_ordinary_text | `uv run pytest tests/test_short_zero_context.py::test_short_zero_form_after_a_bracket_comma_or_letter_is_ordinary_text` |

## Must never break

- These are still masked and refused: the short zero form after a space, `http://`, `@`, `_`, a quote or `=`; after an escape (`\400:5000`, `\n`, `&amp`, a terminal code); after a letter of another script (`é0:5000`, and the Kelvin sign, `ſ`, `İ`, `ı` that `re.I` folds into ASCII); and `0.0.0.0` whole after a bracket. Test: `tests/test_short_zero_context.py::test_short_zero_form_elsewhere_and_the_whole_form_are_still_masked`.
- Every earlier masker and leak-scan test passes, and the masker's cost on digit-dense bodies stays near a domain target's (`tests/test_q21_leak_masker.py`).

## Out of scope

- A short zero form glued to a letter that names a real host-port pair, such as curl's `-x0:5000`, is no longer masked. That is the owner's 3a trade.
- A terminal code with more than 16 parameter characters, or with an intermediate byte, before a short zero form: the masker shows the form and the leak scan refuses it. Fixed-width lookbehinds can't reach these codes (ticket).

## Review

- What fired: security review, because `Risk: high` (a target's host could leak). Code review didn't fire: no public surface changed.
- Security r1: FAIL.
  - SEC-1 (high): letters that `re.I` folds into ASCII (Kelvin sign, `ſ`, `İ`, `ı`) hid the form. Fixed test first: ASCII letters are now matched without `re.I`.
  - SEC-2 (medium): the masker showed a one-letter escape (`\n0:5000`) that the leak scan refuses. Fixed test first with `(?<=\\[a-z])`.
  - The fragile `removeprefix` now has an import-time assert.
  - SEC-3 (hex `0x0:5000`) is a ticket.
- Security r2: PASS. Two medium regressions from the same masker-versus-scan class were fixed test first without another round, inside `ZERO_START`:
  - SEC2-1: an HTML entity without its `;` (`&amp0:5000`).
  - SEC2-2: a terminal code ending in a letter, `[` or `{` (`\x1b[1m0:5000`), with up to 16 parameter characters.
  - Tickets in `docs/sdlc/todo.md`: SEC2-2's residual (longer codes), SEC2-3 (entities ending in a digit, which already failed on origin/main, `SHORT_START`) and SEC-3.
- Lessons filed: none.
