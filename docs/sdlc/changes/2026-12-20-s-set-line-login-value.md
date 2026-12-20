# A login value on the Set line is refused

## Why

Request (verbatim): "Sửa các vấn đề còn lại của T-031 (sdlc Q-018: …): … Owner's call: `MEMBER_AUTH` (sunflower) in the Set line's description slot still passes the leak scan. …" The owner chose option 2a in the dashboard on 2026-12-20: refuse a draft when the account's real login value shows anywhere on the Set line, once the variable names are blanked. The documented form still passes because it holds no real value.

Proof: for account `member` with `Cookie: member_auth=sunflower`, `drafts.leaks` returns `[]` for ``Set before running: `BASE` (the dev URL), `MEMBER_AUTH` (sunflower)``. Root cause: on the Set line, `_setup_blanked` blanks the bare `MEMBER_AUTH`, so the description slot has no credential context left. A word-shaped login value (`sunflower`) counts only after a credential field, so it passes.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| On the first `Set before running:` line of every decoded spelling, a word-shaped login value of the account is refused as a whole word, in any case, wherever it stands on that line. Values that aren't word-shaped already count anywhere. | Requiring a field name before it (today's rule) | That rule is what lets the description slot through. |
| The check leaves out every account's name, and the word values of cookies that aren't session or auth cookies (`theme=normal`). | Checking every login piece | The documented description names the account (`logs in as member`). Non-session cookie words aren't secrets on their own. An account whose login is another account's name can't be told apart from the description. |

## Acceptance criteria

- **AC-001** Given account `member` with `Cookie: member_auth=sunflower`, when a draft's Set line holds `sunflower` in the description slot (`` `MEMBER_AUTH` (sunflower) ``, `` `MEMBER_AUTH`, sunflower ``, `MEMBER_AUTH (Sunflower)`, `(logs in with SUNFLOWER)`), then the leak scan reports a login value of account member.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_set_line_login_value.py › test_login_value_in_the_set_lines_description_slot_is_refused | `uv run pytest tests/test_set_line_login_value.py::test_login_value_in_the_set_lines_description_slot_is_refused` |

## Must never break

- The documented Set line (``(a header that logs in as member, a normal user)``) passes, `sunflower` in prose outside the Set line passes, and so does an account whose login value is another account's name, named in the description (`tests/test_set_line_login_value.py::test_documented_set_line_without_the_value_still_passes`).
- Every earlier leak-scan test (`tests/test_drafts.py`, `test_q2_*`, `test_q18_*`, `test_q21_*`): the documented Set line passes, and `` `MEMBER_AUTH`: sunflower `` and `${MEMBER_AUTH:-sunflower}` are still refused.
- The scan stays linear on hostile input: one search per account on one line.

## Out of scope

- A login value equal to an account's name (SR2-3's case): it can't be told from the description.
- A Set line that isn't the first one, or one that doesn't start its line: `_live_problems` reads only the first.

## Review

- What fired: security review, because `Risk: high` (a leak of logins). Code review didn't fire: no public surface changed.
- Security r1: FAIL. SEC-1 (medium): an escaped line break glued to the value (`x\nsunflower`, `%0A`, `\u2028`) hid it. SEC-2 (medium): a non-ASCII letter beside the value hid it. Both were fixed test first. The raw Set line is now decoded with line breaks read as spaces, and the edges are ASCII `WORD`.
- Security r2: PASS. SEC2-1 (medium, local): a Set line that only a decoding shows wasn't decoded again. It was fixed test first without another round: every distinct Set line is decoded, up to a bound, and past the bound the draft is refused. SEC2-2 (low) was fixed in passing: the Set line is decoded once per draft, not once per account, and only when an account has a word-shaped login. That also keeps `tests/test_q3_replay_leftovers.py`'s decode-once checks passing.
- Tickets in `docs/sdlc/todo.md`: SEC-2's class in `_holds_login` (not touched here), SEC-3 and SEC-6 (decisions), SEC-4, SEC-5 and SEC2-3.
- Lessons filed: none.
