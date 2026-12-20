# Leak scan and masker tickets left by the review of 2026-12-19-l-q18-leak-masker-leftovers

## Why

**Request (verbatim):** Q-021 — Fix the leak scan and masker tickets left by the review of 2026-12-19-l-q18-leak-masker-leftovers (C2-3 to C2-8, SR1-5, SR1-6, C1-9, C1-11, C3-1), starting with the escapes that get past the masker (C2-4), and leave the two owner's-call tickets (SR2-2/C2-2, SR1-4/C1-6) for anh to decide.

The live proxy's masker (`live_proxy._masker`) hides a target's address and logins from hunting agents. The leak scan (`drafts.leaks`) refuses a draft that would put either into a public issue. The review of [2026-12-19-l-q18-leak-masker-leftovers](2026-12-19-l-q18-leak-masker-leftovers.md) (its `## Review`, "Tickets", and `docs/sdlc/todo.md`) left these cases. Most matter for leaks: an escape before a short loopback form that the masker doesn't see, a login after markup the scan doesn't see, a header value or a file read that gets around a check. A few over-refuse a good draft, and one makes the masker slow. The reports are in `.sdlc/.work/findings/2026-12-19-l-q18-leak-masker-leftovers/` (security-r1, security-r2, code-reviewer-r1 to r3). That folder is git-ignored, so each case is restated below with its input.

**The user's words:** None asked. The queue row says to start with C2-4 and to leave SR2-2/C2-2 and SR1-4/C1-6 to the owner.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| **One part, inline.** Tasks run in this order: the masker escapes (C2-4, SR2-4, SR2-5), then the cost (C2-3), then the other masker and proxy items (C2-6, SR1-5), then the leak scan (C2-7, C1-9, C2-5, C3-1), then `browser` (C2-8), then `secrets_scan` (SR1-6, C1-11). | A backlog of parts | Each item is a small edit in one of four modules, and most are in `drafts.py`. A second part would pay the whole loop again for nothing. |
| **C2-4 / SR2-4 / SR2-5: escapes are covered by kind, not one by one.** `SHORT_START` lets a short form (127.1, 0:5000) start after any of these: a backslash and 1 to 6 hex digits (CSS escapes, and JS octal `\40` since octal digits are hex digits); `\x` with 2 digits, `\u` with 4, `\U` with 8; `%u` with 4; `%` with 2; `%25` with 2; `2525` with 2; or a quoted-printable `=` with 2 hex digits. `2525hh` is the end of every `%25` layer from the second one on. So all depths of `%2520…` are covered by two lookbehinds, not 16, and the masker reaches as deep as the leak scan. | Decoding in the masker | That was ruled out in Q-018 and it still holds. A match in a decoded spelling has no position in the raw bytes, and decoding a 50 MB body into up to 256 spellings costs too much. |
| **Over-masking this accepts:** `=` and two hex digits before a short form (`?a=100:5000`, `x=20127.1:5000`) is masked as `<target>`, because it can't be told apart from quoted-printable. So is the text `2525` and two hex digits before one. | Leaving `=20` out | SR2-4: a mail-catcher target shows raw MIME, so `=20` is a real escape. Over-masking is the safe side (constitution: no output holds a secret), and this text is rare. |
| **C2-3: one `SHORT_START` before all short forms, behind a cheap gate.** The short 127/8 forms and the short and whole 0.0.0.0 forms become one alternative. A lookahead that only a `0` or `1` can pass comes first, so the lookbehinds run only where a short form can start. | Fewer escape kinds | The cost comes from running every lookbehind at every digit, four times over. Cutting escape kinds would bring the leaks back. |
| **C2-6: `_local` reads a dotted IPv4 host as the OS does.** A target host made only of digits and dots is loopback only when `socket.inet_aton` puts it in 127/8 or at 0.0.0.0. So `0127.0.0.1` (octal, 87.0.0.1) is not loopback, and `0177.0.0.1` and `127.1` still are. The leak scan's loopback spellings don't change. | Changing `_loopback_net`'s `0*+127` | That pattern scans text, where refusing too much is the safe side. `_local` decides what a target is, and the proxy connects to what the OS resolves. |
| **SR1-5: a HEAD reply's `Content-Length` goes through `mask()` first.** It is forwarded only if it is still all ASCII digits afterwards, and dropped otherwise. | Forwarding a number unmasked | An all-digit login (a numeric API key) can be echoed as a length. |
| **C2-5: placeholders that can't hold a value are blanked anywhere.** `${NAME_AUTH}` with an empty operand is blanked: `:?`, `:-`, `:=`, `:+`, `?`, `-`, `=` or `+`, followed directly by `}`. So is `${NAME_AUTH#<scheme> }` or `${NAME_AUTH##<scheme> }`, where `<scheme>` is that account's own auth scheme (`Bearer`). On the Set line, a name that isn't blanked (`` `OPS42X_AUTH`: a header… ``) is rewritten to `` `_AUTH` ``. It keeps a field's context, so a value after it still counts, but the account's name inside it no longer reads as the login. | Blanking every `${NAME_AUTH…}` | `${MEMBER_AUTH:-sunflower}` must keep its value's context (Q-018's must-never-break line). |
| **C3-1: the Set line's documented form may leave out the backticks.** `MEMBER_AUTH (member's login header)`, `MEMBER_AUTH,` and a bare name ending the line are blanked like the backticked form. A name followed by a dash (`` `MEMBER_AUTH` - … ``, `— …`) is still refused. | Accepting the dash too | A dash would widen SR2-2's open case (`MEMBER_AUTH - sunflower` passing), which is the owner's call. |
| **C1-9: an empty pair escaped any number of times ends the login look.** `""`, `\"\"`, `\\\"\\\"` and so on all count, as long as both quotes carry the same backslashes. | Only one escape level | A finding-v1 step can hold JSON inside JSON. |
| **C2-7 / SR2-3: the run after "is:" goes further, and stays bounded.** It may cross up to two line breaks (a blank line), and a list number on the same line. A tag's attribute run may hold quoted values with `>` in them. A tag right after "is:" may give its attribute value as the value (`<input value="member">`). The `name … value=` look inside one tag allows any number of attributes up to 512 characters, not only three. | A general HTML parse | The scan is a regex over untrusted text. Each run is bounded by length and can't cross `<` or `>` outside quotes, so the cost stays linear. |
| **C2-8: a frame's place needs a file at its end.** When the place in parentheses holds a space, its last path segment must look like a file name (`file.js`). So `at time (12/19/2026 10:30:45)` is kept. `eval at …` counts as a place only in V8's form `eval at <name> (<place>)`, where `<place>` passes the same check. So `at a (eval at <anything>)` is kept. | Raising `FRAME_MAX` or a general parse | A frame filter that drops an error line hides the error. The rule only gets stricter, so the cost stays the same. |
| **SR1-6: `secrets_scan` opens each folder through its parent's handle, with `O_NOFOLLOW`, and then opens the file the same way.** A link swapped in after a check is never followed. This is used where `os.open` takes `dir_fd` (`os.open in os.supports_dir_fd`). Elsewhere (Windows) the scan keeps today's check-then-read and its junction check. | Re-checking after the read | A second check still leaves a window open. The handle walk is what recurring defect 44 asks for. |
| **C1-11: `secrets_scan` imports `scope._linked` inside the function** (scope imports secrets_scan at module level) and drops its own copy. It is used only for the Windows fallback. | Keeping the copy | That is how `drafts` already imports `live_proxy`. |

**Bug:** each ticket is a bug with its failing input in its AC below, except C2-3, which is a cost. Root causes, in short:
- `SHORT_START` lists escapes one by one, at a fixed `%25` depth;
- it is inlined before each short form and runs at every digit;
- `_local` reads `0127` as decimal-padded;
- the HEAD relay checks a length for digits but doesn't mask it;
- `placeholder` blanks only `$NAME_AUTH` and a closed `${NAME_AUTH}`;
- the Set-line blanking needs backticks;
- `empty` allows one escape level;
- the "is:" run stops at a blank line, at a `>` in quotes, and at the fourth attribute;
- `_frame` accepts any place with a `/` and any text after `eval at `;
- `secrets_scan` checks a path, then opens it by path.

**Proposals not asked for:** None.

## Acceptance criteria

- **AC-001** (C2-4, SR2-4, SR2-5) Given a loopback target on port 5000, when a response holds `\40127.1:5000`, `\400:5000`, `=20127.1:5000`, `%` then `25` 16 times then `20127.1:5000`, or the same 30 layers deep, then the agent sees no `127.1:5000` or `0:5000` there, and the leak scan refuses each one in a draft. `10:5000`, `20.0:5000` and `192.168.127.1:5000` are left alone in a response.
- **AC-002** (C2-3) Given a loopback target, when the masker runs on 1 MB of random digits, dots and colons, then it takes at most 6 times as long as it does for a domain target (`http://uat.acme.test`) on the same body. Today it takes about 14 times as long.
- **AC-003** (C2-6) Given a target listed at `http://0127.0.0.1:5000`, when a draft holds `localhost:5000`, then the leak scan doesn't report the target's host. A draft holding `0127.0.0.1` is still refused. A target at `http://0177.0.0.1:5000` or `http://127.1:5000` still counts as loopback.
- **AC-004** (SR1-5) Given account `api` with `X-Api-Key: 48213977`, when the target answers HEAD with `Content-Length: 48213977`, then the agent never sees `48213977` in the reply. A target's `Content-Length: 1234` is forwarded unchanged.
- **AC-005** (C2-5) Given account `ops42x` whose login is `Bearer OPS42X`, when a draft's steps hold `${OPS42X_AUTH:?}`, `${OPS42X_AUTH:-}`, `${OPS42X_AUTH?}` or `${OPS42X_AUTH#Bearer }`, or its Set line holds `` `OPS42X_AUTH`: a header that logs in as ops42x ``, then the leak scan passes it. For account `member` with `Cookie: member_auth=sunflower`, `${MEMBER_AUTH:-sunflower}` and a Set line holding `` `MEMBER_AUTH`: sunflower `` are still refused.
- **AC-006** (C3-1) Given account `member` with word login `Bearer member`, when a draft's Set line is `` Set before running: `BASE`, MEMBER_AUTH (member's login header) ``, then the leak scan passes it. `MEMBER_AUTH=member` and `` `MEMBER_AUTH` - member's login header `` on the Set line are still refused.
- **AC-007** (C1-9) Given a word login `Bearer member`, when a draft holds `{"a":"password=\\\"\\\" member"}`, then the leak scan reports nothing. `{"a":"password=\\\"member\\\""}` is still refused.
- **AC-008** (C2-7, SR2-3) Given a word login `Bearer member`, when a draft holds `The password is:\n\n1. member`, `The password is: 1. member`, `The password is: <span title="a>b">member</span>`, `<input name="password" a b c d e value="member">` or `The password is: <input value="member">`, then the leak scan reports the login.
- **AC-009** (C2-8) Given a browser test's error message, when its lines are filtered, then `at time (12/19/2026 10:30:45)` and `at a (eval at <anything>)` are kept. `at eval (eval at foo (file.js:1:1), <anonymous>:1:1)` and `at foo (/Users/a b/file.js:1:1)` are dropped.
- **AC-010** (SR1-6, C1-11) Given a repo whose tracked `cfg/.env` holds a secret, and whose `cfg` is swapped for a link to an outside folder after the link check passed (the test makes the check report no link), when `secrets_scan` scans it, then no value from the outside file appears in its output. The same file in a plain folder is still found. This runs where `os.open` takes `dir_fd`, so it is skipped on Windows.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q21_leak_masker.py › test_escapes_of_any_kind_or_depth_before_a_short_loopback_form_are_masked | `uv run pytest tests/test_q21_leak_masker.py::test_escapes_of_any_kind_or_depth_before_a_short_loopback_form_are_masked` |
| AC-002 | tests/test_q21_leak_masker.py › test_masker_cost_on_digit_dense_bodies_stays_near_a_domain_targets | `uv run pytest tests/test_q21_leak_masker.py::test_masker_cost_on_digit_dense_bodies_stays_near_a_domain_targets` |
| AC-003 | tests/test_q21_leak_masker.py › test_octal_0127_target_is_not_loopback | `uv run pytest tests/test_q21_leak_masker.py::test_octal_0127_target_is_not_loopback` |
| AC-004 | tests/test_q21_leak_masker.py › test_head_content_length_equal_to_a_numeric_login_is_masked | `uv run pytest tests/test_q21_leak_masker.py::test_head_content_length_equal_to_a_numeric_login_is_masked` |
| AC-005 | tests/test_q21_leak_masker.py › test_valueless_placeholders_and_set_line_field_names_are_not_logins | `uv run pytest tests/test_q21_leak_masker.py::test_valueless_placeholders_and_set_line_field_names_are_not_logins` |
| AC-006 | tests/test_q21_leak_masker.py › test_set_line_name_without_backticks_in_documented_form_passes | `uv run pytest tests/test_q21_leak_masker.py::test_set_line_name_without_backticks_in_documented_form_passes` |
| AC-007 | tests/test_q21_leak_masker.py › test_doubly_json_escaped_empty_pair_ends_the_login_look | `uv run pytest tests/test_q21_leak_masker.py::test_doubly_json_escaped_empty_pair_ends_the_login_look` |
| AC-008 | tests/test_q21_leak_masker.py › test_login_after_blank_line_list_number_quoted_gt_many_attributes_or_input_value | `uv run pytest tests/test_q21_leak_masker.py::test_login_after_blank_line_list_number_quoted_gt_many_attributes_or_input_value` |
| AC-009 | tests/test_q21_leak_masker.py › test_frame_filter_keeps_dates_and_bare_eval_text | `uv run pytest tests/test_q21_leak_masker.py::test_frame_filter_keeps_dates_and_bare_eval_text` |
| AC-010 | tests/test_q21_leak_masker.py › test_secrets_scan_never_follows_a_folder_swapped_to_a_link | `uv run pytest tests/test_q21_leak_masker.py::test_secrets_scan_never_follows_a_folder_swapped_to_a_link` |

## Must never break

- Every address the leak scan refuses in a draft is hidden by the masker in a response. Both use the one pattern source (`_host_patterns`, `_link_pattern`, `SHORT_START`).
- The proxy's own listener (`127.0.0.1:<its port>`) is never masked as the target, and a link to the target is still routed to its listener.
- `$NAME_AUTH`, `${NAME_AUTH}` and `ACCEPT_ACCOUNT_NAME` in a draft never count as a login. A field or cookie named `<account>_auth` keeps the context of its value, and so does `${NAME_AUTH:-value}`.
- Every pattern stays linear on hostile input (`tests/test_drafts_scan_time.py`, `test_hostile_error_lines_are_filtered_quickly`, the q18 cost tests).
- `browser.py` and `secrets_scan.py` import only the standard library.
- No error or refusal line echoes a host or a login.
- `secrets_scan` still finds a secret in a plain tracked file, on every OS.

## Failure modes

- Untrusted input (target responses, agent drafts, browser error text) reaching a regex: a backtracking blow-up → AC-002, AC-008's bounded runs, and the scan-time must-never-break line.
- Over-masking ordinary response text (`10:5000`, `192.168.127.1`), which hunters would report as the target's bug → AC-001.
- A folder swapped for a link while the scan runs → AC-010.
- Windows, where `os.open` takes no `dir_fd`: the scan falls back to today's check-then-read → AC-010's skip, recorded in Out of scope.

## Out of scope

- SR2-2 / C2-2: a value in the Set line's description slot (`` `MEMBER_AUTH` (sunflower) ``). This is the owner's call and stays in `docs/sdlc/todo.md`.
- SR1-4 / C1-6: the short zero form masking `items[0:5000]`. This is the owner's call and stays in `docs/sdlc/todo.md`.
- Decoding in the masker, and escapes mixed across layers before a short form (`%5Cx20127.1`). Known limit, as in Q-018.
- Integer and hex IPv4 spellings (`2130706433`, `0x7f.1`), as before.
- The swap race in `secrets_scan` on Windows, where `os.open` takes no `dir_fd`. The junction check stays.
- The same race in `scope._linked`'s other callers (`scope`, `oracle`, `browser`). SR1-6 names `secrets_scan`.

## Review

- **Fired and chosen:** security (`Risk: high`) and code (L, `Risk: high`), run without asking as L does. No dependency audit: the project has no runtime dependencies, and none changed.
- **Verdicts** (reports in `.sdlc/.work/findings/2026-12-20-l-q21-leak-masker-tickets/`):
  - r1: security → `security-r1.md` → FAIL (SEC-1, SEC-2, SEC-3, SEC-5). Code → `code-reviewer-r1.md` → FAIL (C1-1 to C1-7).
  - r2 (closing check): security → `security-r2.md` → PASS, one medium (SEC2-1). Code → `code-reviewer-r2.md` → PASS, one medium (C2-1) and two lows (C2-2, C2-3). Each was fixed test first inside the lines the change touches, and verify passed after.
- **Fixed, each test first** (tests in `tests/test_q21_leak_masker_r1.py` and `tests/test_q21_leak_masker_r2.py`):
  - **C1-1 / SEC-2 (high, regression):** the gate placed before `SHORT_START` scanned the whole zero run at every position, so a run of `0`s was quadratic (80k zeros: 1.5 s). The gate is now one character, `(?=[01])`, so inside a run `SHORT_START`'s first lookbehind fails at once. 1 MB of zeros takes about 0.2 s, and the test checks that 4× the input costs about 4× the time.
  - **C1-2 / SEC-1 (high, regression):** `inet_aton` read `2130706433` and `017700000001` as loopback, but no loopback pattern spells them, so a target listed that way lost its own mask. `_local` now needs both the patterns and `inet_aton` to agree.
  - **SEC-3 (high, from before this change):** the relayed status reason and header names weren't masked (`401 Invalid token 48213977`). The reason is now masked, and a header whose name masking would change is dropped.
  - **C1-3:** lower-casing the Set-line name over-refused an account whose login is its own lower-case name. The name is now read as `PASSWORD`.
  - **C1-4, C2-1:** a list number or `<input value=…>` after markup or a line break following "is:" was missed.
  - **C1-5, C1-6:** nested eval frames, and spaced absolute frame paths, were kept as error lines.
  - **C1-7 / SEC-5:** the no-`dir_fd` fallback in `secrets_scan` is now tested.
  - **C1-8, SEC2-1 / C2-3:** a placeholder's stripped scheme now comes only from that account's own headers, and only when it is token-shaped. Before, a cookie pair (`${MEMBER_AUTH#member_auth=sunflower;}`) could hide a login.
  - **C2-2:** merging the `SHORT_START` lookbehinds had widened over-masking (`525100:5000`, `%12345` before a zero form). They are split back.
- **Tickets** (in `docs/sdlc/todo.md`):
  - **SEC-4 (owner's call, added to SR2-2):** since C3-1, `MEMBER_AUTH (sunflower)` without backticks passes on the Set line, like the backticked form.
  - **C1-9:** `${X_AUTH#* }`, `${#X_AUTH}`, `${!X_AUTH}` are still over-refused.
  - **C1-10:** escapes mixed across layers. `\u002520127.1:5000` is refused by the leak scan but not masked; `=2520127.1:5000` is caught by neither. This is the known limit in Out of scope.
  - **SEC-6 (unconfirmed):** a `0127.0.0.1` target is masked as written, never as `87.0.0.1`.
  - **SEC-7 (unconfirmed):** `_read` would follow a `..` part in a crafted index name.
  - The owner's calls SR2-2 / C2-2 and SR1-4 / C1-6 stay open, as the request said.
- **Drift** (every line under the state file's `## Deviations`):
  - The attribute run beside `value=` is bounded at 32 attributes, not 512 characters.
  - The Set-line name: first lower-cased, then (after C1-3) read as `PASSWORD`.
  - `live_proxy.py`: the status reason and header names are masked (SEC-3).
  - Two new test files, one for each review round's fixes.
  - The zero-run cost test compares 1 MB with 250 KB instead of against a domain target. 1 MB of zeros at about 0.2 s is linear, and about 4× faster than at Base.
- **Manual checks:** none. AC-010 is skipped where `os.open` takes no `dir_fd` (Windows); there the fallback is covered by `test_secrets_scan_without_dir_fd_finds_plain_files_and_skips_linked_folders`.
- **Lessons filed:** two lines in [recurring-defects.md](../recurring-defects.md): a lookahead gate that scans a run before the boundary check, and a parser wider than the patterns deciding what a target is.
