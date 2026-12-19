# Leak scan and masker leftovers from the review of 2026-12-19-l-q2-leak-scan-tickets

## Why

**Request (verbatim):** Q-018 — Fix the leak scan and masker tickets left by the review of 2026-12-19-l-q2-leak-scan-tickets (SR2-2 to SR2-6, SR1-7 to SR1-10, C7, C9, C2-2), starting with the ones that let a login or loopback target slip past the masker.

The live proxy's masker (`live_proxy._masker`) hides a target's address and logins from hunting agents. The leak scan (`drafts.leaks`) refuses a draft that would put either into a public issue. The review of [2026-12-19-l-q2-leak-scan-tickets](2026-12-19-l-q2-leak-scan-tickets.md) (its `## Review`, "Tickets") left twelve cases where one of them is wrong. Most are leaks: a loopback target the masker shows to the agent, or a login the scan doesn't see. A few over-refuse a good draft. The reports they come from are in `.sdlc/.work/findings/2026-12-19-l-q2-leak-scan-tickets/` (security-r1, security-r2, code-reviewer-r1, code-reviewer-r2). They are git-ignored, so each case is restated below with its input.

**The user's words:** SR2-3 (owner's call, asked in Define): "Chọn A." On the `Set before running:` line only, the bare upper-case `NAME_AUTH` and `ACCEPT_ACCOUNT_NAME` of every account are blanked, case-sensitively, and `_holds_login` drops the checked account's own exclusion.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| **One part.** Tasks are ordered with the masker leaks first (SR2-6, SR1-9, C7, SR1-8, SR1-10), then the logins the scan misses (SR2-2, SR2-3, SR2-5), then the rest (C2-2, SR1-7, SR2-4, C9). | A backlog of parts | Each item is a small edit in one of five modules (`drafts.py`, `live_proxy.py`, `browser.py`, `secrets_scan.py`, `oracle.py`). A second part would pay the whole loop again for no gain in context. |
| **SR2-6:** `SHORT_START` also lets a short loopback form start after a repeated percent-encoding (`%25…25` then two hex digits), up to `MAX_DECODE_ROUNDS` layers deep, and after an 8-digit `\U` escape. Each alternative is a fixed-width lookbehind. | Decoding inside the masker | The masker rewrites the response in place. A match found in a decoded spelling has no position in the raw bytes, so it can only refuse the whole response. Running `_spellings` over a 50 MB body (up to 256 spellings) is also too costly. The leak scan already decodes, so drafts stay safe. Escapes mixed across layers (`%5Cx20`) stay a known limit. |
| **SR1-9:** the leading octet of a 127/8 form may also be written in octal (`0177.0.0.1`, `0177.1`). The short forms of 0.0.0.0 (`0:5000`, `0.0:5000`) count with the target's port, after `SHORT_START`. | Integer and hex forms (`2130706433`, `0x7f.1`) | These are already Out of scope as known limits. Octal and the short zero forms are what WHATWG, `inet_aton` and curl on Linux reach. |
| **C7:** a target whose host is any loopback address (127/8, `::1`) or an unspecified one (`0.0.0.0`, `::`) is treated like `localhost`, by the leak scan, the masker and `_place`. One helper in `drafts.py` makes that check for all three. | Adding addresses to `LOCAL_HOSTS` one by one | 127/8 has 16 million addresses, and the leak scan already uses this definition of loopback (`_loopback`). |
| **C7 doesn't touch** the rule at `live_proxy.py:98` (which URLs count as local without a `targets.json` entry). | Widening it the same way | That rule decides what may be reached, not what is masked. Changing it is a scope change of its own (constitution III). |
| **SR1-8:** the userinfo lookahead in `_link_pattern` stops only where an authority ends: a space and the delimiters it lists today. It steps over every other whitespace (`\v`, `\f`, `\x1c`–`\x1f`, U+0085, Unicode spaces), not just tab, LF and CR. | Listing more whitespace characters | A list leaves the next character out. Nothing of the host leaks either way: a link that is not routed is masked as `<target>`. |
| **SR1-10:** a HEAD reply's `Content-Length` is forwarded only when it is all ASCII digits, and is dropped otherwise. | Masking the value | A length is a number. Anything else is either broken or an attempt to smuggle text. |
| **SR2-3 (owner: A):** on the `Set before running:` line only, the bare `NAME_AUTH` and `ACCEPT_ACCOUNT_NAME` of every account are blanked. They are upper-case and matched case-sensitively, as the agent is told to write them (`agents/bug-hunter.md:53`). | B: blanking a backticked `NAME_AUTH` anywhere. C: refusing as today. | A is the one line drafts are told to write these names on. Elsewhere, a bare `OPS42X_AUTH` still counts, as `$`-less text did before. |
| **SR2-2:** `_holds_login` drops the checked account's own `<account>_AUTH` exclusion (`own`, in `lowered` and `named()`). `leaks`, its only caller, blanks the placeholders of every account before calling it. | Making `own` case-sensitive on the upper-case name | That would still miss `USER_AUTH=sunflower`. With the SR2-3 blanking, `own` has nothing left to do. |
| **SR2-5:** `bare` also steps over a boolean attribute name (`required`). The run after "is:" steps over one HTML tag (`<code>`, `<br>`, a closing tag) and a list number (`1.`). Each step is bounded and possessive. | A general HTML parse | The scan is a regex over untrusted text. Bounded runs keep it linear (the scan-time tests). |
| **C2-2:** a JSON-escaped empty pair (`\"\"`, `\'\'`) ends the login look, as a raw `""` does. | Leaving it | The decoded spelling is already clean, so the raw spelling refusing it makes no sense. |
| **SR2-4:** `FRAME` is rewritten so no two of its runs can trade characters (`[^()]*+` around the name and the path), with a cheap ending check before `fullmatch`. `WHERE`'s path branch no longer allows a space, so `at 12/19/2026 10:30:45` is kept as an error line. An eval frame (`at eval (eval at foo (file.js:1:1), <anonymous>:1:1)`) is dropped as a frame. | Raising or lowering `FRAME_MAX` | A cap bounds each line's cost but not its shape. Possessive, disjoint runs make the cost linear. |
| **SR1-7:** `secrets_scan._scan_file` skips a file when it or any folder between the repo and it is a link or junction, using `scope._linked`'s walk. | Resolving and comparing | That is the same rule `scope` and `browser` already follow. Whether `secrets_scan` imports `scope` or keeps a copy is a build detail; `scope` is in the same plugin. |
| **C9:** `oracle.build` makes a drive-relative spec path (`C:repo\link\..\spec`) absolute against that drive's own working folder (`os.path.abspath` on the drive alone), then joins the rest as written, so `..` is kept. | `os.path.abspath` on the whole path | That collapses `..`, which SR1-7 of Q-002 fixed on purpose. |

**Bug:** each ticket is a bug with its failing input stated in its AC below. The root causes are in the review reports named in Why. In short:
- the masker matches undecoded text with only one escape layer allowed before a short form;
- loopback is a three-name set;
- the userinfo look lists the whitespace it steps over;
- the HEAD relay copies a header raw;
- the login look has a per-account exclusion that ignores case;
- the run after "is:" stops at letters;
- `FRAME`'s three unbounded runs backtrack against each other;
- `_text` checks only the file for a link;
- `Path.cwd() / spec` keeps a drive-relative path relative.

**Proposals not asked for:** None.

## Acceptance criteria

- **AC-001** (SR2-6) Given a loopback target on port 5000, when its response holds `%2520127.1:5000`, `%252520127.1:5000` or `\U00000020127.1:5000`, then the masker hides the address, and the agent sees no `127.1:5000`. `192.168.127.1:5000` stays unmasked.
- **AC-002** (SR1-9) Given a loopback target on port 5000, when a response or a draft holds `0177.0.0.1:5000`, `0177.1:5000`, `0:5000` or `0.0:5000`, then the masker hides it and the leak scan refuses the draft. `10:5000` and `20.0:5000` are left alone.
- **AC-003** (C7) Given a target listed at `http://127.0.0.2:5000`, `http://0.0.0.0:5000` or `http://[::]:5000`, when a draft holds `localhost:5000`, then the leak scan refuses it, and the masker hides `localhost:5000` in a response.
- **AC-004** (SR1-8) Given a loopback target on port 5000, when a response holds `http://localhost:5000` followed by `\v`, `\f`, `\x1c` or U+00A0 and then `@evil.test/`, then the agent sees `<target>` there, never the proxy's listener URL. A plain `http://localhost:5000/x` is still routed to the listener.
- **AC-005** (SR1-10) Given a target that answers HEAD with `Content-Length: uat.acme.test`, when an agent sends HEAD through the proxy, then the reply has no `Content-Length` carrying that text. A numeric `Content-Length: 1234` is forwarded unchanged.
- **AC-006** (SR2-2) Given account `member` with `Cookie: member_auth=sunflower`, when a draft holds `curl -b "member_auth=sunflower"` or `MEMBER_AUTH=sunflower`, then the leak scan reports a login of account member.
- **AC-007** (SR2-3) Given account `ops42x` whose login is `Bearer OPS42X`, when a draft's `Set before running:` line names `` `OPS42X_AUTH` `` and its steps use `-H "$OPS42X_AUTH"`, then the leak scan passes it. The same draft with a bare `OPS42X_AUTH` in its steps is still refused, and so is the login `OPS42X` itself written on the Set line.
- **AC-008** (SR2-5) Given a word login `Bearer member`, when a draft holds `<input name="password" required value="member">`, `The password is: <code>member</code>`, `The password is:<br>\nmember` or `The password is:\n1. member`, then the leak scan reports it.
- **AC-009** (C2-2) Given a word login `Bearer member`, when a draft holds `{"cmd":"password=\"\" member"}`, then the leak scan reports nothing.
- **AC-010** (SR2-4) Given a browser test's error message, when its lines are filtered, then `at 12/19/2026 10:30:45` is kept and `at eval (eval at foo (file.js:1:1), <anonymous>:1:1)` is dropped. 2,000 lines of `"at a" + " (/" * 98` (298 characters, under the 300-character frame cap) are filtered in under one second.
- **AC-011** (SR1-7) Given a repo whose tracked `cfg/.env` lies in a folder `cfg` that is a link to a folder outside the repo, when `secrets_scan` scans it, then no value from that file appears in its output. The same file in a plain folder is still found.
- **AC-012** (C9) Given Windows, with the working folder on another drive, when `oracle.build` is given `C:repo\link\..\spec` and `link` is a junction inside the repo, then it refuses it.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q18_leak_masker.py › test_masker_hides_short_loopback_after_double_encoded_escapes | `uv run pytest tests/test_q18_leak_masker.py::test_masker_hides_short_loopback_after_double_encoded_escapes` |
| AC-002 | tests/test_q18_leak_masker.py › test_octal_and_short_zero_loopback_forms_are_masked_and_refused | `uv run pytest tests/test_q18_leak_masker.py::test_octal_and_short_zero_loopback_forms_are_masked_and_refused` |
| AC-003 | tests/test_q18_leak_masker.py › test_a_target_at_any_loopback_address_counts_as_localhost | `uv run pytest tests/test_q18_leak_masker.py::test_a_target_at_any_loopback_address_counts_as_localhost` |
| AC-004 | tests/test_q18_leak_masker.py › test_link_with_userinfo_after_other_whitespace_is_masked_not_routed | `uv run pytest tests/test_q18_leak_masker.py::test_link_with_userinfo_after_other_whitespace_is_masked_not_routed` |
| AC-005 | tests/test_q18_leak_masker.py › test_head_reply_forwards_only_a_numeric_content_length | `uv run pytest tests/test_q18_leak_masker.py::test_head_reply_forwards_only_a_numeric_content_length` |
| AC-006 | tests/test_q18_leak_masker.py › test_own_accounts_auth_named_field_keeps_its_context | `uv run pytest tests/test_q18_leak_masker.py::test_own_accounts_auth_named_field_keeps_its_context` |
| AC-007 | tests/test_q18_leak_masker.py › test_set_before_running_line_names_auth_variables_without_dollar | `uv run pytest tests/test_q18_leak_masker.py::test_set_before_running_line_names_auth_variables_without_dollar` |
| AC-008 | tests/test_q18_leak_masker.py › test_login_after_boolean_attribute_tag_or_list_number_is_found | `uv run pytest tests/test_q18_leak_masker.py::test_login_after_boolean_attribute_tag_or_list_number_is_found` |
| AC-009 | tests/test_q18_leak_masker.py › test_json_escaped_empty_pair_ends_the_login_look | `uv run pytest tests/test_q18_leak_masker.py::test_json_escaped_empty_pair_ends_the_login_look` |
| AC-010 | tests/test_q18_leak_masker.py › test_frame_filter_shapes_and_linear_cost | `uv run pytest tests/test_q18_leak_masker.py::test_frame_filter_shapes_and_linear_cost` |
| AC-011 | tests/test_q18_leak_masker.py › test_secrets_scan_never_reads_through_a_linked_folder | `uv run pytest tests/test_q18_leak_masker.py::test_secrets_scan_never_reads_through_a_linked_folder` |
| AC-012 | manual | Needs Windows with a second drive. The CI runs on ubuntu-latest and this machine is macOS. `tests/test_q18_leak_masker.py::test_drive_relative_spec_through_a_junction_is_refused` is written for it and is skipped off Windows. Review checks it by reading the code. |

## Must never break

- Every address the leak scan refuses in a draft is hidden by the masker in a response. Both use the one pattern source (`_host_patterns`, `_link_pattern`).
- The proxy's own listener (`127.0.0.1:<its port>`) is never masked as the target, and a link to the target is still routed to its listener.
- `$NAME_AUTH`, `${NAME_AUTH}` and `ACCEPT_ACCOUNT_NAME` in a draft never count as a login. A field or cookie named `<account>_auth` keeps the context of its value.
- Every pattern stays linear on hostile input (`tests/test_drafts_scan_time.py`, `test_hostile_error_lines_are_filtered_quickly`).
- `browser.py` imports only the standard library.
- No error or refusal line echoes a host or a login.

## Failure modes

- Untrusted input (target responses, agent drafts, browser error text) reaching a regex: a backtracking blow-up → AC-010 and the scan-time must-never-break line.
- Over-masking ordinary response text (`10:5000`, `192.168.127.1`), which hunters would report as the target's bug → AC-001, AC-002.
- A link in a folder the scanner walks → AC-011.
- Windows path forms → AC-012.

## Out of scope

- Decoding in the masker, and escapes mixed across layers before a short form (`%5Cx20127.1`). Known limit; the leak scan decodes them.
- Integer and hex IPv4 spellings (`2130706433`, `0x7f.1`), as before.
- Which URLs count as local without a `targets.json` entry (`live_proxy.py:98`).
- `at notes.md:12` being dropped as a frame. It can't be told apart from a frame like `at helper.ts:3`, which `test_leak_scan_r2` keeps dropping.
- The other todo items (SR3-5, SR4-4, L-3/SR2-5's cookie residuals, L-4's comma), which are Q-016.

## Review

- **Fired and chosen:** security (`Risk: high`) and code (L, `Risk: high`), run without asking as L does. No dependency audit: the project has no runtime dependencies, and none changed.
- **Verdicts** (reports in `.sdlc/.work/findings/2026-12-19-l-q18-leak-masker-leftovers/`):
  - r1: security → `security-r1.md` → FAIL (SR1-1, SR1-2, SR1-3). Code → `code-reviewer-r1.md` → FAIL (C1-1 to C1-4).
  - r2 (closing check): security → `security-r2.md` → FAIL (SR2-1). Code → `code-reviewer-r2.md` → FAIL (C2-1). Both are one finding, in the same class as SR1-1. The code reviewer's own write was blocked by the review-cap hook, so the orchestrator saved its hand-back as the report. The owner chose one more fix round (`Review cap`).
  - r3 (closing check): security → `security-r3.md` → PASS. Code → `code-reviewer-r3.md` → PASS. Both read the code only: the review-cap hook blocked their commands. The fix's full suite ran in `verify.py` afterwards.
- **Fixed, each test first** (tests in `tests/test_q18_leak_masker_r1.py` and `tests/test_q18_leak_masker_r2.py`):
  - **SR1-1 / C1-1, then SR2-1 / C2-1, then SR3-1 (high, then medium): a `<account>_AUTH` name lost its value's context on the Set line.**
    - Blanking the name also removed what made the value after it a credential. So `MEMBER_AUTH=sunflower`, `**MEMBER_AUTH**: sunflower`, `MEMBER_AUTH is sunflower` and `${MEMBER_AUTH:-sunflower}` passed.
    - First fix (r1): a lookahead listing what may follow the name. That list missed markup spellings, which r2 found.
    - Fix that closed it (r3): an allowlist. Only the documented form is blanked: a backticked `` `NAME_AUTH` ``, followed by its description, a comma or the line end, on the first Set line as `_live_problems` finds it (`_setup_blanked`, split by `splitlines`). A `${NAME_AUTH` placeholder is blanked only when closed.
    - The r3 fix brought one regression (SR3-1): a value on the next line (`: sunflower`). A name ending its line is now kept when the next line opens with `:` or `=`.
  - **SR1-2 / C1-7 (high):** `%u0020` and CSS's `\000020` before a short loopback form went past the masker. `SHORT_START` now covers them, and `%25` repeated up to twice `MAX_DECODE_ROUNDS` layers.
  - **SR1-3 / C1-10 / C1-12:** a target listed at `127.1`, `0`, `0177.0.0.1`, `::ffff:127.0.0.1` or `localhost.` wasn't treated as loopback. `_local` now matches the host against `_loopback()`, the one source of loopback spellings, and `_place` reads `_host(url)`.
  - **C1-2 (high):** AC-010's timing input was 301 characters, over `FRAME_MAX`, so it proved nothing. It is now 298, and the AC says so.
  - **C1-3 (high):** a root-relative Windows spec path (`\repo\spec`) crashed `oracle.build`. `oracle._absolute` now uses the path's anchor. Its Windows forms are tested with `PureWindowsPath` on every OS.
  - **C1-4:** an HTML tag with attributes after "is:" (`<span class=x>`).
  - **C1-8:** `at new Foo (bar) (file.js:1:1)` was kept as an error line. `_frame` now tries each ` (`, and finds the line number once.
  - **C1-5:** AC-007's and AC-010's wording now match their tests. The owner accepted both (`Trust anchor`).
- **Tickets** (in `docs/sdlc/todo.md`):
  - **SR2-2 / C2-2 (owner's call):** on the Set line, a value in the description slot (`` `MEMBER_AUTH` (sunflower) ``, `` `MEMBER_AUTH`, sunflower ``) passes. It has the documented shape. Refusing it would refuse the format drafts are told to write.
  - **SR1-4 / C1-6 (owner's call):** the short zero form masks ordinary text (`items[0:5000]`, `{0:5000}`, `buf[0:80]` for a default-port target) and refuses drafts that quote it.
  - **C2-3:** the masker is 2.6 to 3.7 times slower on digit-dense bodies (22 lookbehinds in `SHORT_START`, inlined four times). It is still linear. Fix: one `SHORT_START` before all short forms, and a cheap gate before the `%25` depths.
  - **C2-4 / SR2-4 / SR2-5 (unconfirmed):** escapes are still listed one by one before a short form. A JS `\40`, a quoted-printable `=20`, and `%25` layers 16 or more deep go past the masker. The structural fix is a guard against a longer address only, or decoding in the masker.
  - **C2-5:** `${OPS42X_AUTH:?}` and `` `OPS42X_AUTH`: a header… `` are over-refused for an account whose login is its upper-cased name. This is not a regression.
  - **C2-6 / SR2-6 (unconfirmed):** `_local` treats `0127.0.0.1` (octal 87.0.0.1) as loopback.
  - **C2-7 / SR2-3:** a blank line before `1. member`, `is: 1. member`, `>` inside a quoted attribute, more than three boolean attributes, and `<input value="member">` after "is:".
  - **C2-8:** `at time (12/19/2026 10:30:45)` and `at a (eval at <anything>)` are dropped as frames, as before.
  - **C3-1:** a Set line off the documented form (an unbackticked `MEMBER_AUTH (…)`, `` `MEMBER_AUTH` - … ``) is refused again, which is the safe side.
  - **SR1-5 (unconfirmed):** a numeric `Content-Length` equal to an all-digit login.
  - **SR1-6 (unconfirmed):** `secrets_scan` checks for links, then reads, in two steps.
  - **C1-9:** a doubly JSON-escaped empty pair is refused.
  - **C1-11:** a third copy of the `_linked` walk.
- **Drift** (every line under the state file's `## Deviations`):
  - Test changes, each with a fresh red at Base:
    - AC-011's test reused one `make_repo` folder.
    - AC-007's last case was impossible.
    - Imports were sorted.
    - AC-010's input is now 298 characters.
  - `secrets_scan.py` copies `scope._linked`'s walk, because `scope` imports `secrets_scan`.
  - `browser.py`'s frame filter is string steps, not one regex. An absolute path may hold a space at the top level, as `test_q2_leak_tickets_r1` pins.
  - `tests/test_drafts.py`: the bare `` `MEMBER_AUTH` `` mention moved onto a Set line, by the owner's choice (asked in the dashboard). The deviation is recorded twice, once with an Effect line.
  - `oracle._absolute` was added for C1-3.
  - The r1, r2 and r3 fixes above. The r2 fix narrowed SR2-3's blanking to the backticked form.
- **Manual checks:** AC-012 (C9) needs Windows with a second drive. All three code reviews and the r1 and r3 security reviews checked it by reading. `_absolute`'s Windows forms are also tested with `PureWindowsPath`. The junction case itself has not run on Windows.
- **Lessons filed:** two lines in [recurring-defects.md](../recurring-defects.md):
  - blanking a name that also gives the next value its context;
  - a cost test whose input is over the code's own length cap.
