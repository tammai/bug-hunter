import time

from test_drafts_scan_time import URLS
from test_q2_leak_tickets import _target
from test_q16_leak_residuals import LISTENER, _mask

LISTENER_HOST = LISTENER.removeprefix("http://")


def test_userinfo_at_behind_entities_without_a_semicolon_hides_a_dotless_target():
    from drafts import leaks

    url = "http://ref"
    for at in ("&amp#64;", "&AMP#64;", "&ampamp;#64;", "&percnt;40", "&amp#x40;"):
        text = f"see https://user{at}ref/x now"
        assert leaks(text, _target(url, {})), text
        out = _mask(url, text)
        assert "<target>" in out, (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_userinfo_after_a_link_is_read_through_every_escape():
    from drafts import leaks

    url = "http://localhost:5000"
    for after in ("&%40evil.test", ",%2540evil.test", ")%5Cu0040evil.test", "&\\u003b@evil.test",
                  "&amp#64;evil.test", "&percnt;40evil.test", "'\\t@evil.test",
                  "&\\\\u0040evil.test",
                  "}%25%34%30evil.test", "]a%40evil.test"):
        for slashes in ("//", "\\/\\/"):
            text = f'"http:{slashes}localhost:5000{after}"'
            out = _mask(url, text)
            assert LISTENER_HOST not in out, (text, out)
            assert not leaks(out, _target(url, {})), (text, out)


def test_links_before_json_escapes_and_markup_still_route():
    url = "http://localhost:5000"
    for text in ('{"msg":"Open http://localhost:5000\\nthen"}', '{"m":"http://localhost:5000\\t"}',
                 '{"m":"<a>http://localhost:5000\\u003c/a>"}', "(see http://localhost:5000.)",
                 "|http://localhost:5000|", "**http://localhost:5000**",
                 '{"m":"go http://localhost:5000\\r\\n"}'):
        out = _mask(url, text)
        assert LISTENER_HOST in out, (text, out)
        assert "localhost" not in out and "<target>" not in out, (text, out)


def test_hostile_escape_runs_stay_linear():
    from drafts import leaks
    from live_proxy import _masker

    runs = ["https://" + "%25" * 16_000 + "40", "https://" + "&amp" * 12_000 + "#64;",
            "https://" + "&ampamp;" * 6_000, "http://localhost:5000&" + "%" * 50_000,
            "http://localhost:5000&" + "\\" * 50_000, "http://localhost:5000," + "%2" * 25_000,
            "https://" + "&percnt;" * 6_000]
    for url in URLS:
        target = {"url": url, "accounts": {}}
        mask = _masker(target, LISTENER)
        for text in runs:
            start = time.monotonic()
            leaks(text, target)
            mask(text.encode())
            assert time.monotonic() - start < 5, (url, text[:12])
