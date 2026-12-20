from test_q2_leak_tickets import _target
from test_q16_leak_residuals import LISTENER, _mask

LISTENER_HOST = LISTENER.removeprefix("http://")


def test_userinfo_at_in_any_two_layer_spelling_hides_a_dotless_target():
    from drafts import leaks

    url = "http://ref"
    ats = ("%40", "%2540", "%252540", "\\u0026#64;", "\\u0026#x40;", "%26#64;", "&amp;#64;",
           "&amp;commat;", "%5Cu0040", "%5cx40", "&#92;u0040", "&#x5c;x40", "&bsol;u0040",
           "\\u005cu0040", "\\x5cx40", "\\u002540", "&#37;40", "%5C%5Cu0040")
    for at in ats:
        for slashes in ("//", "\\/\\/"):
            text = f"see https:{slashes}user{at}ref/x now"
            assert leaks(text, _target(url, {})), text
            out = _mask(url, text)
            assert "<target>" in out, (text, out)
            assert not leaks(out, _target(url, {})), (text, out)


def test_a_link_is_routed_only_when_its_authority_ends_after_the_port():
    from drafts import leaks

    url = "http://localhost:5000"
    for after in (";\\u003b@evil.test\\/", "%5Cu0040evil.test", "&#92;u0040evil.test",
                  "&bsol;x40evil.test", "%40evil.test", "%2540evil.test", "\\u0026#64;evil.test",
                  ";;@evil.test", ";x\\x40evil.test", "!%40evil.test"):
        for slashes in ("//", "\\/\\/"):
            text = f'"http:{slashes}localhost:5000{after}"'
            out = _mask(url, text)
            assert LISTENER_HOST not in out, (text, out)
            assert "<target>" in out, (text, out)
            assert not leaks(out, _target(url, {})), (text, out)


def test_links_ending_in_ordinary_text_still_route():
    url = "http://localhost:5000"
    for text in ("go to http://localhost:5000.", "go to http://localhost:5000, then",
                 "(http://localhost:5000)", "[a](http://localhost:5000)", "'http://localhost:5000'",
                 "<a href=http://localhost:5000>", "http://localhost:5000?q=1",
                 "http://localhost:5000#top", "http://localhost:5000\n",
                 '<a href="http://localhost:5000&quot;>', "{\"u\":\"http:\\/\\/localhost:5000\"}",
                 "at http://localhost:5000; then", "http://localhost:5000"):
        out = _mask(url, text)
        assert LISTENER_HOST in out, (text, out)
        assert "localhost" not in out and "<target>" not in out, (text, out)
