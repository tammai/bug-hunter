# Leak scan and masker tickets: the leaks first, then the over-refusals

## Why

**Request (verbatim):** Q-002 — Fix the open leak scan and masker tickets from 2026-11-22-m-leak-scan-limits, starting with the leaks (SR1-5, SR1-6, SR1-7, SR4-3) before the over-refusals.

Live hunts must never put the owner's dev or UAT host, or an account's login, into a public issue, and agents must never see them (C6 in [plan.md](../plan.md), high risk). [2026-11-22-m-leak-scan-limits](2026-11-22-m-leak-scan-limits.md) left these as tickets in `docs/sdlc/todo.md`. Its review reports were git-ignored and are no longer on disk, so each item below is read from its todo line and proven against today's code (Define ran each one; results under **Bug**).

**The user's words:** none asked; the owner approved the queue row (Q-002), which orders the leaks before the over-refusals.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| **One part, tasks ordered leaks first** (SR1-5, SR1-6, SR1-7, SR4-3, CR4-5, unquoted attributes, SR4-5; then CR4-3, the `news://` scheme, `password="" member`, the stack filter) | A backlog of two parts | Every item is a small edit in one of five modules; a second part would pay the whole loop again for no context gain |
| **SR1-5:** a target response over `MAX_BODY` (50 MB) is refused with a 502 ("over 50 MB, so it can't be checked for logins"), recorded like the compressed-body refusal, and nothing of it reaches the agent | Masking first, then cutting; masking with an overlap window at the cut | Cutting after masking still cuts a placeholder or listener URL in half, and an overlap window is a second masking rule to keep in step. A 50 MB page is no page a hunt needs |
| **SR1-6:** `scope._depends_on` (package.json) and `browser.detect` (package.json and lock files) skip a file when it or any folder between the repo and it is a link or junction, as `scope._any_matches` does. `browser.py` keeps its own copy of the check | `browser.py` importing `scope` | `browser.py` is fetched and run alone on the standard library (2026-11-22-m-leak-scan-limits H1) |
| **SR1-7:** `oracle.build` checks every folder on the spec's path **as written** (made absolute, `..` not collapsed), so a link inside the repo followed by `..` (`repo/link/../spec`, which the OS reads from the link's target) is refused like any linked spec folder | Refusing any `..` in the spec path | A relative `../spec` from a subfolder is an ordinary way to name the spec; only a link on the way makes `..` leave the repo |
| **SR4-3:** loopback is `localhost`, every address in 127.0.0.0/8 (each written padded or short, and as an IPv4-mapped IPv6 address, dotted or hex), `0.0.0.0`, `::1` and `::` (bracketed with a zone, or not). A short form (`127.1`, `0.0.0.0`) starts anywhere but inside a longer address, and also after an escape ending in a digit (`%20`, `\x20`, `\u0020`, `\040`), which the masker sees undecoded. One pattern for 127/8, not one per address, through the same `_loopback()` the scan, the masker and the link pattern share | Listing a few more addresses (127.0.0.2, 127.1.1.1) | Every 127/8 address reaches the same server on Linux; a list always misses one |
| **CR4-5:** after "is" or "was", a colon (and any markup after it: `**`, `_`) may be followed by one line break (LF or CRLF) and spaces before the value: `the password is:\nmember` and `**The password is:**\nmember` count | Any line break after "is" | Without the colon, a line break ends a sentence (`the token was\nmember of`): prose stays clean |
| **Unquoted HTML attributes:** up to three attributes with unquoted values (`type=text`) may stand between a login field's name, quoted or not, and its value, as the quoted ones do (`<input name=password type=text value=member>`, `<input name="password" type=text value=member>`) | Any number | Same bound as quoted attributes, so the scan stays linear |
| **SR4-5:** the link's userinfo look steps over a tab, LF or CR, which URL parsers drop: `http://localhost:5000\t@evil.test/` is not routed to the listener (its host is `evil.test`); the address is masked instead | — | Same reason as the other userinfo spellings |
| **CR4-3:** before the login checks, every account's placeholders exactly as drafts are told to write them (`$<NAME>_AUTH` or `${<NAME>_AUTH}` with the name upper-cased, and `ACCEPT_ACCOUNT_<NAME>`, case-sensitive) are blanked, for every account of the target, not only the one checked | Excluding only the checked account's placeholder (today); blanking them in any case or without the `$` | A draft is told to write those placeholders; an account whose login is another account's name (`ADMIN7`) or its own upper-cased name (`OPS42X`) must not make them refused. A field or cookie named like another account's placeholder (`user_auth=…`, `USER_AUTH=…`) is not a placeholder and keeps its value's context (the checked account's own name stays excluded as before: a ticket) |
| **`news://`:** a port-less loopback URL counts with the default-port schemes whatever is glued before the scheme (an undecoded `\n`, `%0A`, an ANSI code, `git+`), except the two schemes that end in `ws` without being ws: `news://` and `snews://` | Refusing any letter before `http`/`ws` (review r1 SR1-1, C1) | `news` ends in `ws`; a bare `localhost` gives nothing away. The masker doesn't decode, so an escape ending in a letter must never hide a URL |
| **`password="" member`:** an empty quoted pair (`""` or `''` with no quote beside it and no word after it) ends the login look, as the code's own comment already says | Stopping at any two quotes (review r1 SR1-2, C2) | The value there is empty; `member` is the next word, not the password. `"""member"""` and `''member''` are quoted values, not empty ones |
| **Stack filter:** `browser._lines` drops only stack frames of 300 characters or fewer: `at [async |new ]<name> (<where>)` or `at [async ]<where>`, where is a file's line, and column if any (a path with a slash or a file name with an extension), `native`, `<anonymous>` or a Promise index | Any line that starts with "at " (today) | An assertion's own line (`at least 3 rows expected`, `at 10:30:45`) is part of the error two runs are compared by. The length cap keeps the match cheap on an app's hostile error text |

**Bug:** proven by Define on base `ed46292` (scratch probes, to become the tests):
- SR4-3: `leaks("curl http://127.0.0.2:5000/x", localhost:5000)`, `127.1.2.3:5000` and `http://[::]:5000/x` report nothing, and the masker leaves `http://127.0.0.2:5000/x` and `http://[::]:5000/x` as they are. Cause: `drafts.LOOPBACK` lists only 127.0.0.1, 0.0.0.0 and ::1.
- SR1-5: `live_proxy._send` reads `MAX_BODY + 1` bytes and keeps `[:MAX_BODY]`, then `mask` runs on the cut body, so a host or login across byte 50 MB leaves its prefix unmasked.
- SR1-6: `scope._depends_on` reads `root / manifest` with no link check; `browser.detect` checks `is_symlink()` on the file only, not the folders above it.
- SR1-7: `oracle.build` collapses `..` with `os.path.abspath` before walking the folders, so `repo/link/../spec` is checked as `repo/spec` while the OS reads `<link target>/../spec`.
- CR4-5: `the password is:\nmember` and `The token is:\n  member` report nothing.
- Unquoted attributes: `<input name=password type=text value=member>` reports nothing.
- CR4-3: account `ops42x` with `Bearer OPS42X` refuses its own `-H "$OPS42X_AUTH"` and `ACCEPT_ACCOUNT_OPS42X`; account `member` with `Bearer ADMIN7` refuses `-H "$ADMIN7_AUTH"` (another account's placeholder).
- `news://localhost/x` is refused for target `http://localhost`; `password="" member` is refused.

**Proposals not asked for:** none.

## Acceptance criteria

- **AC-001** (SR1-5) Given a target whose response body is over `MAX_BODY` (lowered in the test) with an account value and the target's host straddling the limit, when an agent requests it through the proxy, then it gets a 502 that names neither, and the request is logged as refused for size.
- **AC-002** (SR1-6) Given a repo whose `web` folder is a link to a folder outside it holding a `package.json` that lists the package and a lock file naming it, when `scope._depends_on` and `browser.detect` look at it, then neither reads it (no dependency found, browser mode unavailable); the same files in a plain folder are still found.
- **AC-003** (SR1-7) Given a repo with a folder `link` that is a link to a folder outside it, and a spec folder beside that target, when `oracle.build` is given `<repo>/link/../spec`, then it refuses it; `<repo>/sub/../spec` with no link on the way still builds.
- **AC-004** (SR4-3) Given a `localhost:5000` target, when a draft or response holds `127.0.0.2:5000`, `127.1.2.3:5000`, `0127.000.000.002:5000`, `127.2:5000`, `[::]:5000`, `[0:0::0]:5000`, `[::ffff:127.0.0.2]:5000` or `[::ffff:7f00:2]:5000`, then `leaks` reports the host and the masker hides it (an `http://` link of each goes to the listener); `128.0.0.1:5000`, `127.0.0.2:5001` and `std::vector` report nothing.
- **AC-005** (CR4-5) Given a word login `Bearer member`, `the password is:\nmember`, `The token was:\r\n  member` are reported; `the token was\nmember of the team` and `the password is fine.\nmember` report nothing.
- **AC-006** (unquoted attributes) Given a word login `Bearer member`, `<input name=password type=text value=member>` and `<input name=password id=pw autocomplete=off value=member>` are reported; `<input name=role type=text value=member>` reports nothing.
- **AC-007** (SR4-5) Given a `localhost:5000` target, when a response holds `http://localhost:5000\t@evil.test/`, `http://localhost:5000\n@evil.test/` or `http://localhost:5000\r@evil.test/`, then the masker doesn't route it to the listener and hides the address; `http://localhost:5000/x\tnext` still routes.
- **AC-008** (CR4-3) Given account `ops42x` with `Bearer OPS42X`, `-H "$OPS42X_AUTH"` and `ACCEPT_ACCOUNT_OPS42X` (replay) report nothing; given accounts `member` (`Bearer ADMIN7`) and `admin7`, `-H "$ADMIN7_AUTH"` reports nothing, while `OPS42X` and `ADMIN7` written alone are still reported.
- **AC-009** (`news://`) Given target `http://localhost`, `news://localhost/x` and `snews://localhost/x` report nothing, while `http://localhost/x`, `ws://localhost/x`, `git+http://localhost/x` and `-http://localhost/x` are reported.
- **AC-010** (`password="" member`) Given a word login `Bearer member`, `password="" member` and `"password": "", "role": "member"` report nothing; `password="member"` and `password = member` are reported.
- **AC-011** (stack filter) Given a Playwright error with `at least 3 rows expected` and stack lines `at Object.<anonymous> (/x/spec.js:4:5)`, `at /x/spec.js:4:5` and `at async Promise.all (index 0)`, when `browser._kept` reads it, then the first line is kept and the stack lines are dropped.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q2_leak_tickets.py › test_a_response_over_the_body_cap_is_refused_not_cut | `uv run pytest tests/test_q2_leak_tickets.py::test_a_response_over_the_body_cap_is_refused_not_cut` |
| AC-002 | tests/test_q2_leak_tickets.py › test_manifests_under_a_linked_folder_are_not_read | `uv run pytest tests/test_q2_leak_tickets.py::test_manifests_under_a_linked_folder_are_not_read` |
| AC-003 | tests/test_q2_leak_tickets.py › test_a_spec_path_through_a_link_and_dotdot_is_refused | `uv run pytest tests/test_q2_leak_tickets.py::test_a_spec_path_through_a_link_and_dotdot_is_refused` |
| AC-004 | tests/test_q2_leak_tickets.py › test_every_loopback_address_is_the_local_target | `uv run pytest tests/test_q2_leak_tickets.py::test_every_loopback_address_is_the_local_target` |
| AC-005 | tests/test_q2_leak_tickets.py › test_a_login_on_the_line_after_is_colon_counts | `uv run pytest tests/test_q2_leak_tickets.py::test_a_login_on_the_line_after_is_colon_counts` |
| AC-006 | tests/test_q2_leak_tickets.py › test_unquoted_attributes_between_name_and_value | `uv run pytest tests/test_q2_leak_tickets.py::test_unquoted_attributes_between_name_and_value` |
| AC-007 | tests/test_q2_leak_tickets.py › test_tab_or_line_break_before_userinfo_is_not_routed | `uv run pytest tests/test_q2_leak_tickets.py::test_tab_or_line_break_before_userinfo_is_not_routed` |
| AC-008 | tests/test_q2_leak_tickets.py › test_account_placeholders_are_never_a_login | `uv run pytest tests/test_q2_leak_tickets.py::test_account_placeholders_are_never_a_login` |
| AC-009 | tests/test_q2_leak_tickets.py › test_news_scheme_is_not_a_default_port_url | `uv run pytest tests/test_q2_leak_tickets.py::test_news_scheme_is_not_a_default_port_url` |
| AC-010 | tests/test_q2_leak_tickets.py › test_an_empty_value_ends_the_login_look | `uv run pytest tests/test_q2_leak_tickets.py::test_an_empty_value_ends_the_login_look` |
| AC-011 | tests/test_q2_leak_tickets.py › test_only_stack_frames_are_dropped_from_browser_errors | `uv run pytest tests/test_q2_leak_tickets.py::test_only_stack_frames_are_dropped_from_browser_errors` |

## Must never break

- Every earlier leak test keeps its result (`tests/test_drafts.py`, `tests/test_drafts_leak_spellings.py`, `tests/test_leak_scan_limits.py`, `tests/test_leak_scan_r1.py` to `r4`, `tests/test_live_proxy.py`): placeholders and allowed prose stay clean, `127.0.0.1:50003` (the proxy's own listener) is never the target, and the listener URLs the masker puts in are never masked again.
- The scan and the masker stay linear on hostile text: `tests/test_drafts_scan_time.py` gains the new shapes (long 127/8 dotted runs, `::` runs, unquoted attribute runs, `is:` followed by line breaks, tab runs in a link's authority), each under its bound.
- `leaks` and the masker never echo the host or a login in a message; the size refusal names neither.
- A response at or under `MAX_BODY` is forwarded, masked, exactly as today.
- `browser.py` still runs alone on the standard library (`test_browser_script_runs_alone_on_the_standard_library`).

## Failure modes

- Untrusted input (responses, drafts, repo files): every new pattern runs on hostile text → must-never-break (linear time); repo files and spec paths a hunted repo controls → AC-002, AC-003.
- Over-refusal: each widened rule has a clean counter-example in its AC (AC-004 `128.0.0.1`, AC-005 no colon, AC-006 `name=role`).
- Large inputs: a body over the cap is refused, not cut → AC-001.
- Concurrency, persisted data, deploy and rollback: none (pure functions and one refusal path; nothing stored changes).

## Out of scope

- **SR3-5** (a 9-group IPv6 followed by another port), **SR4-4** (some ordinary links masked, not routed), **L-3/SR2-5** (the non-session cookie rule's residual cases) and **L-4's comma after is/was**: their review reports are no longer on disk and the todo line doesn't say which text is wrong; for the comma, refusing (today) is the safe side. They stay as tickets in `docs/sdlc/todo.md`.
- Unquoted attributes before the field's name (`value=member name=password`) and more than three attributes between.
- Short IPv4 forms for non-loopback hosts, integer or hex IPv4, and unbracketed zones (unchanged known limits).
- Any change to `findings.py` (its citation reader already resolves and checks containment), `contracts/` or the masker's decoding.

## Review

- **Fired and chosen:** security (`Risk: high`) and code (L, `Risk: high`), run without asking as L does. No dependency audit: the project has no runtime dependencies (`dependencies = []`), and none changed.
- **Verdicts:**
  - r1: security → `.sdlc/.work/findings/2026-12-19-l-q2-leak-scan-tickets/security-r1.md` → FAIL (SR1-1 to SR1-6). Code → `code-reviewer-r1.md` → FAIL (C1 to C5).
  - r2 (closing check): security → `security-r2.md` → PASS. Code → `code-reviewer-r2.md` → PASS.
- **Fixed, each test first** (tests in `tests/test_q2_leak_tickets_r1.py` and `tests/test_q2_leak_tickets_r2.py`):
  - **SR1-1 / C1 (high):** the first `news://` rule refused any letter before `http`/`ws`. The masker doesn't decode, so an escape ending in a letter (`\n`, `%0A`, an ANSI code) hid a port-less target URL from agents. Now only `news://` and `snews://` are excluded.
  - **SR1-2 / C2 (high):** the empty-value rule stopped at any two quotes, so `"""member"""` was missed. Now only an empty pair stops it, with no quote beside it and no word after it. The round-2 regression this fix brought (SR2-1: the end of a `"""` before a line break) is fixed the same way.
  - **SR1-3 (high):** placeholders were blanked case-insensitively and without the `$`, which erased real fields named like them (`user_auth=sunflower`). Now only `$NAME_AUTH`, `${NAME_AUTH}` and `ACCEPT_ACCOUNT_NAME` are blanked, upper-cased and case-sensitive.
  - **SR1-4:** a login on the line after `is:` followed by markup (`**The password is:**`).
  - **SR1-5 / C3:** unquoted attributes after a quoted name.
  - **SR1-6 / C6:** a short loopback form or `0.0.0.0` after an undecoded escape ending in a digit (`%20`, `\x20`, `\u0020`, `\040`). The fix is one `SHORT_START` guard shared by 127/8 and `0.0.0.0`.
  - **C4:** the `MAX_BODY` boundary is pinned at 1000 and 1001 bytes.
  - **C5:** `browser.FRAME` covers every frame shape (`async`, paths with spaces, `[as x]`, `<anonymous>`, a missing column). It only looks at lines of 300 characters or fewer.
  - **C8, F1, F2:** the unreachable 127.0.0.1 short-form branch is removed, and a comment and the oracle message are corrected.
- **Tickets** (in `docs/sdlc/todo.md`):
  - **SR2-2 / C2-1:** the checked account's own placeholder exclusion inside `_holds_login` ignores case and needs no `$`, so `member_auth=sunflower` is missed for account `member`. This predates this change and is outside its lines.
  - **SR2-3:** the `Set before running:` line names `<NAME>_AUTH` without a `$`, so an account whose login is its own upper-cased name is still refused. Refusing is the safe side; whether to blank it there is the owner's call.
  - **SR2-4 / C2-3:** `FRAME` is cubic within its 300-character cap (unconfirmed; seconds over thousands of hostile lines), and a few shapes are still misread (`at 12/19/2026 10:30:45`, eval frames).
  - **SR2-5:** a boolean attribute (`required`) between name and value, an HTML tag after `is:`, and `is:\n1. member`.
  - **SR2-6 and SR1-6's class:** double-encoded or `\U` escapes before a short loopback form still pass the masker. This needs decoding in the masker.
  - **SR1-7:** `secrets_scan._text` reads through a linked folder (unconfirmed).
  - **SR1-8:** `\v`, `\f` and other whitespace in the userinfo look.
  - **SR1-9:** octal loopback (`0177.0.0.1`).
  - **SR1-10:** a HEAD reply's raw `Content-Length` (pre-existing).
  - **C7:** a target listed at `127.0.0.2` gets no loopback alias in `LOCAL_HOSTS` (unconfirmed).
  - **C9:** a drive-relative spec path on Windows (unconfirmed).
  - **C2-2:** a JSON-escaped empty pair (`\"\"`) is crossed (safe side).
- **Drift** (every line under the state file's `## Deviations`):
  - AC-001's under-cap expectation was corrected to `<redacted> at <target>`, with a fresh red at Base.
  - The round-1 and round-2 fixes above. This change file's Decisions rows for CR4-3, CR4-5, unquoted attributes, `news://`, the empty pair, SR4-3's short forms and the stack filter were reworded above this section to match them.
  - `docs/sdlc/todo.md`'s item now holds only the tickets left out of scope.
  - An untracked `.fake/` folder that something in the environment writes during `verify.py` runs was deleted each time and never committed.
- **Manual checks:** none. Every AC runs on macOS. AC-002 and AC-003 need symlinks and are skipped on Windows.
- **Lessons filed:** one line in [recurring-defects.md](../recurring-defects.md): a guard keyed on the character before a match, in a matcher that sees text undecoded.
