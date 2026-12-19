import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from test_q2_leak_tickets import _target, _upstream

LISTENER = "http://127.0.0.1:9"


def test_an_escape_before_the_scheme_never_hides_a_default_port_url():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost", {})
    mask = _masker(target, LISTENER)
    for text in ('{"msg":"see\\nhttp://localhost/x"}', "see %0Ahttp://localhost/x",
                 "see \\x0Ahttp://localhost/x", "see \x1b[31mhttp://localhost/x",
                 "see \\u002Fhttp://localhost/x", "see \\rws://localhost/x"):
        assert leaks(text, target), text
        out = mask(text.encode())
        assert b"localhost" not in out, (text, out)
    for text in ("news://localhost/x", "snews://localhost/x", "NEWS://localhost/x"):
        assert leaks(text, target) == [], text


def test_only_an_empty_quoted_pair_ends_the_login_look():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('PASSWORD = """member"""', "password = '''member'''",
                 'password,"""member"""', "password=''member''"):
        assert leaks(text, target), text
    for text in ('password="" member', "password='' member", '"password": "", "x": "member"'):
        assert leaks(text, target) == [], text


def test_a_field_named_like_another_accounts_placeholder_still_counts():
    from drafts import leaks

    target = _target("http://localhost:5000", {
        "user": {"Authorization": "Bearer qwxzkvbnmtpl"},
        "member": {"Cookie": "user_auth=sunflower"}})
    for text in ('curl -b "user_auth=sunflower"', "USER_AUTH=sunflower", "user_auth: sunflower"):
        assert leaks(text, target), text
    assert leaks('curl -H "$USER_AUTH" -H "${MEMBER_AUTH}" "$BASE/x"', target) == []


def test_a_login_after_a_marked_up_is_colon_line_counts():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("**The password is:**\nmember", "_the token was:_ \n  member",
                 "the password is: **\nmember"):
        assert leaks(text, target), text
    assert leaks("**The token was** fine\nmember", target) == []


def test_unquoted_attributes_after_a_quoted_name():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('<input name="password" type=text value=member>',
                 "<input name='token' id=t value=\"member\">"):
        assert leaks(text, target), text
    assert leaks('<input name="role" type=text value=member>', target) == []


def test_short_loopback_forms_after_an_undecoded_escape_are_masked():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for text in ("a%20127.1:5000 b", "a\\x20127.0.1:5000 b", "a\\u0020127.2:5000 b",
                 "a\\040127.1:5000 b", "a%200.0.0.0:5000 b"):
        assert leaks(text, target), text
        out = mask(text.encode()).decode()
        assert "<target>" in out and ":5000" not in out, (text, out)
    for text in ("192.168.127.1:5000", "10.0.0.0:5000", "4127.1:5000"):
        assert leaks(text, target) == [], text


def test_a_response_exactly_at_the_cap_is_forwarded_and_one_byte_over_refused(monkeypatch,
                                                                             tmp_path):
    import live_proxy

    monkeypatch.setattr(live_proxy, "MAX_BODY", 1000)
    upstream = _upstream({"/at": b"a" * 1000, "/over": b"a" * 1001})
    target = {"url": f"http://127.0.0.1:{upstream.server_address[1]}", "accounts": {},
              "writes": False, "refresh": False}
    url = [""]
    handler = live_proxy._handler(target, tmp_path / "log.jsonl", 10, 1000.0,
                                  [time.monotonic(), 0], url)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url[0] = f"http://127.0.0.1:{proxy.server_address[1]}"
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    found = {}
    try:
        for path in ("/at", "/over"):
            try:
                with urllib.request.urlopen(url[0] + path, timeout=10) as resp:
                    found[path] = (resp.status, resp.read())
            except urllib.error.HTTPError as err:
                found[path] = (err.code, err.read())
    finally:
        for server in (proxy, upstream):
            server.shutdown()
            server.server_close()
    assert found["/at"] == (200, b"a" * 1000)
    assert found["/over"][0] == 502 and b"aaa" not in found["/over"][1]


def test_stack_frames_of_every_shape_are_dropped_and_error_text_kept():
    import browser

    frames = ["at Object.<anonymous> (/x/spec.js:4:5)", "at /x/spec.js:4:5",
              "at async /x/spec.js:4:5", "at async Promise.all (index 0)",
              "at new Foo (/x/a.js:1:2)", "at /my dir/spec.js:4:5",
              "at Object.foo [as bar] (/x/a.js:1:2)", "at <anonymous>",
              "at Array.forEach (<anonymous>)", "at process.processTicksAndRejections "
              "(node:internal/process/task_queues:95:5)", "at C:\\x\\spec.js:4:5"]
    kept = ["at least 3 rows expected", "at least (3)", "at 10:30:45",
            "at least 3 rows expected (got 2)"]
    out = browser._lines("\n".join(["Error: boom", *kept, *frames]))
    assert out == ["Error: boom", *kept], out


def test_hostile_error_lines_are_filtered_quickly():
    import browser

    # An app's error text is the target's: many lines shaped to make the frame match backtrack.
    for unit in ("at a (/", "at x (x/", " (/1:1", "x (/:1:", "a" * 7):
        line = ("at " + unit * 400)
        for text in ("\n".join([line[:300]] * 2_000), line * 50):
            start = time.monotonic()
            browser._lines(text)
            assert time.monotonic() - start < 5, unit
