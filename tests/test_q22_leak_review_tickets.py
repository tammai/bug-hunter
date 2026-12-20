import time

from test_drafts_scan_time import URLS
from test_q2_leak_tickets import _target
from test_q16_leak_residuals import LISTENER, _mask

LISTENER_HOST = LISTENER.removeprefix("http://")


def test_json_escaped_at_in_userinfo_hides_a_dotless_target():
    from drafts import leaks

    url = "http://ref"
    for text in (r"see https:\/\/user\u0040ref\/x now", r"see https://user\u0040ref/x now"):
        assert leaks(text, _target(url, {})), text
        out = _mask(url, text)
        assert "<target>" in out, (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_js_escaped_at_in_userinfo_hides_a_dotless_target():
    from drafts import leaks

    url = "http://ref"
    for text in (r"see https://user\x40ref/x now", r"see https:\/\/user\x40ref\/x now"):
        assert leaks(text, _target(url, {})), text
        out = _mask(url, text)
        assert "<target>" in out, (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_an_escape_after_a_link_host_is_masked_not_routed():
    from drafts import leaks

    url = "http://localhost:5000"
    for text in (r'"http:\/\/localhost:5000\u003b@evil.test\/"',
                 r'"http:\/\/localhost:5000\x40evil.test"',
                 r'"http:\/\/localhost:5000\u5931"',
                 r'"http:\/\/localhost:5000\\x"',
                 "http://localhost:5000\\u003b@evil.test/"):
        out = _mask(url, text)
        assert "<target>" in out, (text, out)
        assert LISTENER_HOST not in out, (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_escaped_slash_and_quote_after_a_link_still_route():
    url = "http://localhost:5000"
    for text in (r'"http:\/\/localhost:5000\/x"', r'"http:\/\/localhost:5000\"',
                 "http://localhost:5000/x", r'{"a":"{\"u\":\"http:\/\/localhost:5000\"}"}'):
        out = _mask(url, text)
        assert LISTENER_HOST in out, (text, out)
        assert "localhost" not in out and "<target>" not in out, (text, out)


def test_ipv6_target_with_its_own_port_is_masked_whole():
    url = "http://[2001:db8::1]:5000"
    for text in ("2001:db8:0:0:0:0:0:1:5000", "2001:db8:0:0:0:0::1:5000",
                 "2001:0db8:0000:0000:0000:0000:0000:0001:5000", "2001:db8::0.0.0.1:5000",
                 "2001:db8::1:5000", "[2001:db8::1]:5000"):
        assert _mask(url, f"at {text} now") == "at <target> now", text


def test_seven_groups_ending_in_a_compressed_run():
    from drafts import leaks

    url = "http://[2001:db8::1:0]:5000"
    assert leaks("at 2001:db8:0:0:0:0:1:::8080 now", _target(url, {}))
    assert _mask(url, "at 2001:db8:0:0:0:0:1:::8080 now") == "at <target>:8080 now"
    assert _mask(url, "at 2001:db8:0:0:0:0:1:::5000 now") == "at <target> now"


def test_ipv4_target_with_its_own_port_is_masked_whole():
    url = "http://10.0.0.1:5000"
    assert _mask(url, "at 10.0.0.1:5000 now") == "at <target> now"
    assert _mask(url, "at 10.0.0.1:8080 now") == "at <target>:8080 now"


def test_short_session_cookie_is_warned_without_its_value():
    from live_proxy import _password_warnings

    def warnings(cookie: str) -> list[str]:
        return _password_warnings({"url": "http://x", "accounts": {"member": {"Cookie": cookie}}})

    # The cookie is named by position: its name is header text, and a minted header's text may
    # hold a token or a control character.
    for cookie, value, position in (('sid="abcde"', "abcde", "cookie 1"),
                                    ("lang=en; sid=abc", "abc", "cookie 2"),
                                    ("\x1b[2JQWXZKV sid=ab", "QWXZKV", "cookie 1")):
        found = warnings(cookie)
        assert len(found) == 1, (cookie, found)
        assert "member" in found[0] and position in found[0], found
        assert value not in found[0] and "sid" not in found[0], found
        assert "\x1b" not in found[0], found
    assert warnings("lang=en") == []
    assert warnings("sid=abcdef") == []
    assert warnings('sid="abcdef"') == []


def test_hostile_userinfo_runs_stay_linear():
    from drafts import leaks
    from live_proxy import _masker

    runs = ["https://" + "a\\u0040" * 7_000, "https://" + "a\\x40" * 10_000,
            "https:\\/\\/" + "\\u0040" * 8_000, "http://localhost:5000" + "\\u0040" * 8_000,
            "https://" + "a" * 50_000 + "@"]
    for url in URLS:
        target = {"url": url, "accounts": {}}
        mask = _masker(target, LISTENER)
        for text in runs:
            start = time.monotonic()
            leaks(text, target)
            mask(text.encode())
            assert time.monotonic() - start < 5, (url, text[:12])
