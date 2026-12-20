from test_q2_leak_tickets import _target
from test_q16_leak_residuals import LISTENER, _mask

LISTENER_HOST = LISTENER.removeprefix("http://")


def test_an_uppercase_escape_letter_after_a_link_is_not_routed():
    url = "http://localhost:5000"
    for after in ("\\U0022@evil.test\\/", "\\U003c@evil.test", "\\U003E@evil.test", "\\N@evil.test",
                  "&\\T@evil.test"):
        text = f'"http:\\/\\/localhost:5000{after}"'
        out = _mask(url, text)
        assert LISTENER_HOST not in out, (text, out)


def test_json_escapes_with_uppercase_hex_after_a_link_still_route():
    url = "http://localhost:5000"
    for text in ('{"m":"<a>http://localhost:5000\\u003C/a>"}', '{"m":"http://localhost:5000\\u003E"}'):
        out = _mask(url, text)
        assert LISTENER_HOST in out, (text, out)


def test_an_unrouted_protocol_relative_link_to_a_dotless_target_is_masked():
    from drafts import leaks

    url = "http://ref"
    for text in ("<a href=//ref;jsessionid=1>", '"//ref\\u0026x"', '"//ref=1"', '"//ref\\n100%"',
                 '"\\/\\/ref;x"', "<a href=//REF;x>"):
        out = _mask(url, text)
        assert "ref" not in out.lower().replace("href", ""), (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_protocol_relative_dotless_mask_keeps_longer_names():
    url = "http://ref"
    for text in ("<a href=//refs;x>", "<a href=//ref.example.test;x>", "<a href=//ref-a;x>",
                 "see a//ref;x", "see a/\\/ref;x", "see a\\//ref;x", "see a\\/\\/ref;x"):
        assert _mask(url, text) == text, text
