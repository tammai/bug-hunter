from test_q2_leak_tickets import _target
from test_q16_leak_residuals import _mask


def test_ipv6_with_one_zero_group_compressed_and_another_port_is_the_target():
    from drafts import leaks

    for url, text in (("http://[2001:db8::1]:5000", "at 2001:db8:0:0:0:0::1:8080 now"),
                      ("http://[2001:db8::1]:5000", "at 2001:db8::0:0:0:0:1:8080 now"),
                      ("http://[2001:db8::1]:5000", "at 2001:db8:0:0::0:0:1:8080 now"),
                      ("http://10.0.0.1:5000", "at ::0:0:0:0:ffff:a00:1:8080 now")):
        assert leaks(text, _target(url, {})), text
        assert _mask(url, text) == "at <target>:8080 now", text
    assert not leaks("at 2001:db8:0:0:0::1:8080 now", _target("http://[2001:db8::1]:5000", {}))


def test_quoted_cookie_value_is_masked_without_eating_the_quotes():
    from drafts import leaks

    accounts = {"member": {"Cookie": 'sid="qwxzkvbnmt"; pref="sunflower"'}}
    assert _mask("http://localhost:5000", '{"sid":"qwxzkvbnmt"}', accounts) == \
        '{"sid":"<redacted>"}'
    # Quoted like a JSON string, the word value is still prose, as pref=sunflower's is.
    assert not leaks('the colour "sunflower" won', _target("http://localhost:5000", accounts))


def test_dotless_host_behind_escaped_slashes_is_masked():
    from drafts import leaks

    for text in ("https:\\/\\/ref\\/x", "ws:\\/\\/ref\\/x", "http:\\/\\/user@ref\\/x"):
        out = _mask("http://ref", text)
        assert "ref\\/" not in out and "<target>" in out, (text, out)
        assert leaks(text, _target("http://ref", {})), text
