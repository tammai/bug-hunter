# Leak scan and masker tickets from the q16 review

## Why

**Request (verbatim):** Q-022: "Fix the leak scan and masker tickets left by the review of 2026-12-19-m-q16-leak-scan-residuals (SR1-3, SR1-5/C2-3/SR2-2, SR2-1, C2-2, C2-4, SR2-3), starting with C2-2 where a JSON-escaped @ hides a dotless target from the masker, and leave SR1-4 (protocol-relative routing of //ref in prose) for anh to decide."

The live proxy's masker and the drafts leak scan must agree on what names the target. When they disagree, a hunter sees a host in a response that its own draft would then be refused for, or the proxy shows more than it should. The review of [2026-12-19-m-q16-leak-scan-residuals](2026-12-19-m-q16-leak-scan-residuals.md) (its `## Review`, Tickets) left seven tickets. This change closes six of them and leaves SR1-4, as the request says.

Each one was checked on `origin/main` (`47a5f27`) before writing this:

| Ticket | Input | Masker gives today |
|---|---|---|
| C2-2 | target `http://ref`, `https:\/\/user\u0040ref\/x` | unchanged: `ref` reaches the hunter, while `leaks` refuses the text |
| SR1-3 | target `http://localhost:5000`, `"http:\/\/localhost:5000\u003b@evil.test\/"`, `…\x40evil.test`, `…\u5931` | routed to the listener (`http:\/\/127.0.0.1:50003\u003b@evil.test\/`) |
| SR1-5, C2-3, SR2-2 | target `http://[2001:db8::1]:5000`, `2001:db8:0:0:0:0:0:1:5000`, `2001:db8:0:0:0:0::1:5000` | `<target>:5000`, while `2001:db8::1:5000` gives `<target>` |
| SR2-3 | target `http://[2001:db8::1:0]:5000`, `2001:db8:0:0:0:0:1:::8080` | `<target>:8080` (right; no test holds it) |
| SR2-1 | account `Cookie: sid="abcde"` | no warning; a value under 6 characters is never masked alone |
| C2-4 | `_holds_login` reads cookie names with its own `split(";")` | same names as `_cookies`; nothing differs |

**The user's words:** none asked. The queue row is the owner's approval of the scope.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| C2-2: `at()`'s userinfo may end in `@` or any `AT` form; `AT` reads an `@` written in up to two layers: one escape of `@` (`\u0040`, `\x40`, `%40`, an entity), and that escape's own `\`, `&` or `%` escaped once more (`%5Cu0040`, `\u0026#64;`, `&#92;u0040`, `&amp#64;` without its `;`, `&percnt;40`, `%2540` at any `%25` depth) | only `\u0040` and `\x40` (round 1, C1-1; round 2 added `&amp` and `&percnt;`, C2-2 and SR2-1) | the leak scan decodes every one of those, so the masker must read them the same way (recurring defect "two matchers for one value"). Round 1 showed the one-layer list leaves the class open; deeper mixed layers stay with Q-025's mixed-layer ticket |
| C2-2: the userinfo run is lazy and stops at whitespace or `/`, as it does today | a possessive run with escapes stepped over | it stays bounded by the authority, so a long hostile run is still linear (Must never break) |
| SR1-3: a link is routed only when what follows the host or port ends its authority: the end of the text, whitespace, `/` `?` `#`, a quote, `<` `>` a backtick, a closing bracket, a comma, `|`, `*`, `\/`, `\"`, JSON-escaped whitespace (`\n`, `\r`, `\t`) or an angle bracket or quote (`\u003c`, `\u003e`, `\u0022`), an `&`, or `.` `,` `;` `:` `!` before any of those. Past it, up to where the authority ends, the userinfo guard reads through entities and escaped whitespace, and any `%` or other backslash escape there (`&%40`, `,%25%34%30`, `&\u003b@`) also leaves the link unrouted (round 2, C2-1 and SR2-2). Anything else (`\u003b@`, `;\u003b@`, `%5C`, `&#92;`, `%40`) leaves the link unrouted, so the host pattern masks it as `<target>` | a guard on a literal backslash alone (round 1, C1-2 and C1-3 got past it) | an allowlist fails closed: whatever spelling of an escape stands there, the link is masked, not routed. `\"` ends a JSON-escaped string, so it ends the authority as a quote does |
| SR1-5/C2-3/SR2-2: in `_ip`, each spelling with the target's port comes before the spelling alone | a negative lookahead for the port in the closed entry | one ordering fix covers every spelling, the closed ones and the rest; the leak scan doesn't depend on the order, only the masker's replacement does |
| That ordering also makes an IPv4 target's own port masked with it (`10.0.0.1:5000` → `<target>`) | keeping IPv4 at `<target>:5000` | it's the same function; the target's own port is part of the target, and the masker then treats IPv4 and IPv6 alike (AC-006) |
| SR2-1: `_password_warnings` warns about a session or auth cookie (named as `drafts.SESSION_LIKE` reads names) whose value, quotes dropped, is 1 to 5 characters | warning on every short cookie; masking short values again | a cookie that isn't a session cookie (`lang=en`) holds no secret, so a warning there is noise; masking short values would mangle ordinary words, as `_secrets` says. Bringing back the quoted piece would reopen SR1-1 |
| The warning names the account and the cookie by its position in the header (`cookie 2`), never its name or value | printing the cookie's name (round 1, security SR1-1) | a minted account's header is a command's output, which the module never echoes: a malformed `TOKEN sid=ab` would print the token as the name, and a control character would reach the terminal (recurring defects "an error line that echoes the input" and "a warning line that prints untrusted text") |
| A JSON escape's letter after a link (`\/`, `\"`, `\n`, `\u003c`) is matched case-sensitively; the hex digits aren't | matching it under the masker's `re.I` (round 3, SR3-1) | JSON has no `\U`, `\N` or `\T`, and in JS they are just the letter, so `\U0022@evil.test` decodes to userinfo; JSON allows `\u003C` |
| The masker hides a protocol-relative link to a plain-name target (`//ref;jsessionid=1`) that it doesn't route, as `<target>`; the leak scan is unchanged | routing such links as main did, whatever follows (round 3, C3-1) | main hid the host by routing it; once the stricter routing turns a link down, the host patterns (a plain name only after a scheme or with its port) would leave it shown, so the masker would hide less than before. What `//ref` in prose should do stays SR1-4, anh's call |
| C2-4: `_holds_login` takes cookie names from `live_proxy._cookies` | leaving its own split | one reader of cookies, as the q16 decision says; no behaviour changes, so the existing `_holds_login` tests cover it, with no AC of its own |

**Bug:** each row of the table under Why is the proof; the tests below fail on `origin/main` the same way. The root causes:

- C2-2: `at()`'s userinfo branch, `(?:[^\s/@]*@)?`, takes only a literal `@`.
- SR1-3: `_link_pattern`'s userinfo and non-ASCII guards look only at literal characters, and the userinfo look stops at a backslash.
- SR1-5: `_ip` lists the spellings alone before the spellings with a port. The masker's alternation is ordered, so the closed entry (`(?=:[0-9])`) wins before `tree + port` is tried.
- SR2-1: SR1-1 made the masker read cookies without their quotes, so a 4–5 character quoted value fell under the 6-character floor, and nothing tells the owner.

**Proposals not asked for:** none.

## Acceptance criteria

- **AC-001** (C2-2) Given target `http://ref`, when a response holds `https:\/\/user\u0040ref\/x` or `https://user\u0040ref/x`, then the masker's output names no target: `leaks` finds nothing in it, and it holds `<target>`.
- **AC-002** (C2-2) Given target `http://ref`, when a response holds `https://user\x40ref/x`, then the masker's output names no target, and `leaks` refuses the unmasked text.
- **AC-003** (SR1-3) Given target `http://localhost:5000`, when a response holds `"http:\/\/localhost:5000\u003b@evil.test\/"`, `"http:\/\/localhost:5000\x40evil.test"` or `"http:\/\/localhost:5000\u5931"`, then the link isn't routed: the output holds `<target>` and not the listener's address.
- **AC-004** (SR1-5, C2-3, SR2-2) Given target `http://[2001:db8::1]:5000`, when a response holds `2001:db8:0:0:0:0:0:1:5000`, `2001:db8:0:0:0:0::1:5000`, `2001:db8::0.0.0.1:5000` or `2001:db8::1:5000`, then each becomes `<target>`, with no `:5000` left.
- **AC-005** (SR2-3) Given target `http://[2001:db8::1:0]:5000`, when a text holds `2001:db8:0:0:0:0:1:::8080`, then `leaks` refuses it and the masker gives `<target>:8080`; and `2001:db8:0:0:0:0:1:::5000` gives `<target>`.
- **AC-006** Given target `http://10.0.0.1:5000`, when a response holds `10.0.0.1:5000`, then it becomes `<target>`; and `10.0.0.1:8080` becomes `<target>:8080`.
- **AC-007** (SR2-1) Given an account with `Cookie: sid="abcde"` or `Cookie: sid=abc`, when `live_proxy.py --check` reads it, then it prints a warning naming the account and the cookie by its position (`cookie 1`), and the warning holds neither the cookie's value nor its name. `lang=en` and a 6-character `sid` give no warning.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q22_leak_review_tickets.py › test_json_escaped_at_in_userinfo_hides_a_dotless_target | `uv run pytest tests/test_q22_leak_review_tickets.py::test_json_escaped_at_in_userinfo_hides_a_dotless_target` |
| AC-002 | tests/test_q22_leak_review_tickets.py › test_js_escaped_at_in_userinfo_hides_a_dotless_target | `uv run pytest tests/test_q22_leak_review_tickets.py::test_js_escaped_at_in_userinfo_hides_a_dotless_target` |
| AC-003 | tests/test_q22_leak_review_tickets.py › test_an_escape_after_a_link_host_is_masked_not_routed | `uv run pytest tests/test_q22_leak_review_tickets.py::test_an_escape_after_a_link_host_is_masked_not_routed` |
| AC-004 | tests/test_q22_leak_review_tickets.py › test_ipv6_target_with_its_own_port_is_masked_whole | `uv run pytest tests/test_q22_leak_review_tickets.py::test_ipv6_target_with_its_own_port_is_masked_whole` |
| AC-005 | tests/test_q22_leak_review_tickets.py › test_seven_groups_ending_in_a_compressed_run | `uv run pytest tests/test_q22_leak_review_tickets.py::test_seven_groups_ending_in_a_compressed_run` |
| AC-006 | tests/test_q22_leak_review_tickets.py › test_ipv4_target_with_its_own_port_is_masked_whole | `uv run pytest tests/test_q22_leak_review_tickets.py::test_ipv4_target_with_its_own_port_is_masked_whole` |
| AC-007 | tests/test_q22_leak_review_tickets.py › test_short_session_cookie_is_warned_without_its_value | `uv run pytest tests/test_q22_leak_review_tickets.py::test_short_session_cookie_is_warned_without_its_value` |

## Must never break

- The masker never hides less than it did: every text that `leaks` refuses for a target is masked so that `leaks` finds nothing in the output (the existing leak and masker suites).
- A link to the target, written plainly or with JSON-escaped slashes, is still routed to the listener, so hunters can follow it: `http:\/\/localhost:5000\/x`, `"http:\/\/localhost:5000\"` (also inside JSON in JSON) and `http://localhost:5000/x` (tests/test_q22_leak_review_tickets.py › test_escaped_slash_and_quote_after_a_link_still_route, and the q16 tests).
- A 50,000-character hostile run in a URL's userinfo (`a\u0040`, `a\x40` or `\u0040` repeated, or escapes after a link's port) is scanned and masked in under 5 seconds for every URL in `tests/test_drafts_scan_time.py` (tests/test_q22_leak_review_tickets.py › test_hostile_userinfo_runs_stay_linear).
- No warning or error line prints a cookie's or password's value.
- The leak scan's refusals don't change: this change touches the masker's order and link guard, and `at()`'s userinfo, which only widens what both read.

## Failure modes

- Untrusted input (responses and drafts are hostile) with a long run inside the userinfo or after a link → Must never break (the linear-time line).
- A legitimate JSON string that ends right after a link (`…:5000\"`) → Must never break (the routing line).
- Concurrency, persisted data, I/O, deploy: none apply. The change is to pure pattern building and one warning.

## Out of scope

- SR1-4 (protocol-relative routing of `//ref` and `//localhost` in comments and prose), left for anh to decide, as the request says.
- A second escape layer on the escape's other characters (`%25%34%30`, `%4%30`, `&&num;64;`, `&#38;&#35;64;`): the masker misses them and a link before them still routes. The same holds on main; they join Q-025's mixed-layer ticket (rounds 2 and 3, C3-2 and SR3-2).
- Masking cookie values shorter than 6 characters: by design (`_secrets`), they would mangle ordinary words. AC-007 warns instead.

## Review

- **Recommended and chosen:** security and code, because `Risk: high` (both rows fire on it); chosen by the user.
- **Verdicts:** reports in `.sdlc/.work/findings/2026-12-20-m-q22-leak-scan-review-tickets/`.
  - r1: code (built-in `code-review high`) → `code-reviewer-r1.md` → FAIL: C1-1, C1-2, C1-3 (rated high: C1-1 broke Must never break line 1, C1-2/C1-3 are AC-003's class), C1-4 low. Security → `security-r1.md` → FAIL: SR1-1 high, SR1-2 and SR1-3 low.
  - r2: security → `security-r2.md` → FAIL: SR2-1, SR2-2 high, SR2-3 medium, SR2-4 low, SR2-5 low. Code (`sdlc:code-reviewer`) → `code-reviewer-r2.md` → FAIL: C2-1, C2-2 high, C2-3 medium, C2-4 low. At the review cap, the user chose one more fix round.
  - r3: security → `security-r3.md` → FAIL: SR3-1 high. Code → `code-reviewer-r3.md` → PASS, but its C3-1 (medium) was rated high here, since the masker hid less than main. The user chose one more round.
  - r4: code → `code-reviewer-r4.md` → PASS. Security → `security-r4.md` → FAIL: SR4-1 high. The user chose one more round.
  - r5: security → `security-r5.md` → PASS (SR5-1 low, SR5-2 a test nit, both fixed test-only).
- **Fixed** (each test first):
  - **SR1-1:** the short-cookie warning names a cookie by position (`cookie 2`), never by its name, because a minted header's text is a command's output. AC-007 was reworded and its test changed (deviation recorded; red again at Base).
  - **C1-1, SR1-3, SR2-1, C2-2:** `AT` reads an `@` escaped in up to two layers. That is one escape of `@` (including `%40`), or the lead `&`, `\` or `%` of that escape escaped again: `&amp#64;` with or without `;`, `&percnt;40`, `%2540` at any depth, `\u0026#64;`, `%5Cu0040`, `&#92;u0040`. See `tests/test_q22_leak_review_tickets_r1.py` and `_r2.py`.
  - **C1-2, C1-3, SR2-2, C2-1:** a link is routed only when `LINK_END` follows the host or port. Past it, the userinfo look reads through entities and escaped whitespace, and any `%` or other backslash escape leaves the link unrouted (`_r1.py`, `_r2.py`).
  - **SR2-3, C2-3:** links followed by JSON-escaped whitespace, `\u003c`/`\u003e`, `|`, `*` or punctuation before those still route (`_r2.py`).
  - **SR2-4:** linear-time runs for the new patterns (`_r2.py`).
  - **SR3-1:** the escape letter after a link is matched case-sensitively, so `\U0022@` isn't read as a JSON end (`_r3.py`).
  - **C3-1 and SR4-1:** `drafts._relative_name` gives the masker alone a fallback that hides an unrouted protocol-relative link to a plain-name target in each of the four slash forms (`_r3.py`, `_r4.py`).
  - **SR5-1, SR5-2:** the "keeps longer names" test covers each slash form after a path, and an assert was split.
  - **Fix in passing:** C3-5, SR3-4 and C4-2 (comments).
- **Tickets** (in `docs/sdlc/todo.md`):
  - **SR1-2, SR3-3, C3-4:** `\"@`, `\u0022@`, `\u003c@` or `\u003e@` after a link's port still routes. These decode to a quote or angle bracket in userinfo before `@evil.test`. No target name leaks, and the same holds for the literal `"@` on main.
  - **C3-2, SR3-2:** two-layer escapes of the escape's other characters (`%25%34%30`, `&&num;64;`) are named in Out of scope and join Q-025's mixed-layer ticket.
  - **C3-3** (decision): a `%` or backslash escape later in the same authority run (`http://localhost:5000\t95%`, `\n100% done`) leaves a link masked instead of routed. It fails closed.
  - **SR4-2** (with SR1-4): for a plain-name target with a port, the fallback also masks `//ref` in prose.
  - **SR2-5:** the cookie warning, like the password one, prints a minted account's name.
  - **C1-4:** a short secret in a cookie that isn't session-like, or in a non-Cookie header, gets no warning.
  - **C2-4:** the cookie position counts only `name=value` pairs, and two Cookie headers can share one warning.
  - **C4-1:** covered by `_r4.py`'s routing test.
  - **SR1-4:** stays anh's call, as the request says.
- **Drift and manual checks:** the state file's Deviations.
  - The routing and linear-time criteria (old AC-004, AC-009) became Must never break lines because both held before the change; the ACs were renumbered.
  - AC-007's test changed after SR1-1.
  - Four new test files hold the review rounds' fixes, and `drafts._relative_name` is new.
  - No `manual` AC.
- **Security:** no high finding open after round 5. No secrets in the diff. No dependency changed (standard library only), so no dependency audit ran.
- **Lessons filed:** [recurring-defects.md](../recurring-defects.md) gets two lines:
  - an escape letter matched under `re.I`;
  - a stricter route-or-mask rule that leaves no fallback, so the masker hides less than before.
