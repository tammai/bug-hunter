from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:50003"


def _mask(url: str, text: str, accounts: dict | None = None) -> str:
    from live_proxy import _masker

    return _masker(_target(url, accounts or {}), LISTENER)(text.encode()).decode()


def test_full_ipv6_with_another_port_is_the_target():
    from drafts import leaks

    target = _target("http://[2001:db8::1]:5000", {})
    for text in ("at 2001:db8:0:0:0:0:0:1:8080 now",
                 "at 2001:0db8:0000:0000:0000:0000:0000:0001:8080 now",
                 "at 2001:db8::0.0.0.1:8080 now"):
        assert leaks(text, target), text
    for text in ("at 2001:db8::1:8080 now", "at 2001:db8::1:5 now"):
        assert not leaks(text, target), text


def test_mapped_ipv4_with_another_port_is_the_target():
    from drafts import leaks

    target = _target("http://10.0.0.1:5000", {})
    for text in ("at 0:0:0:0:0:ffff:a00:1:8080 now", "at ::ffff:10.0.0.1:8080 now"):
        assert leaks(text, target), text


def test_masker_hides_a_full_ipv6_with_another_port():
    from drafts import leaks

    for url, text in (("http://[2001:db8::1]:5000", "at 2001:db8:0:0:0:0:0:1:8080 now"),
                      ("http://[2001:db8::1]:5000", "at 2001:db8::0.0.0.1:8080 now"),
                      ("http://10.0.0.1:5000", "at 0:0:0:0:0:ffff:a00:1:8080 now")):
        out = _mask(url, text)
        assert out == "at <target>:8080 now", (text, out)
        assert not leaks(out, _target(url, {})), out


def test_links_with_escaped_slashes_go_to_the_listener():
    for url, link in (("http://localhost:5000", "http:\\/\\/localhost:5000\\/x"),
                      ("http://localhost:5000", "http:\\/\\/127.1:5000\\/x"),
                      ("http://uat.acme.test", "http:\\/\\/uat.acme.test\\/x"),
                      ("http://[2001:db8::1]:5000", "http:\\/\\/[2001:db8::1]:5000\\/x")):
        out = _mask(url, f'{{"next":"{link}"}}')
        assert out == '{"next":"http:\\/\\/127.0.0.1:50003\\/x"}', (link, out)


def test_protocol_relative_links_go_to_the_listener():
    for url, text, expected in (
            ("http://uat.acme.test", 'src="//uat.acme.test/a.js"', 'src="//127.0.0.1:50003/a.js"'),
            ("http://localhost:5000", '<a href="//localhost:5000/x">',
             '<a href="//127.0.0.1:50003/x">'),
            ("http://localhost:5000", '{"u":"\\/\\/localhost:5000\\/x"}',
             '{"u":"\\/\\/127.0.0.1:50003\\/x"}'),
            ("http://[2001:db8::1]:5000", "(//[2001:db8::1]:5000/x)", "(//127.0.0.1:50003/x)")):
        out = _mask(url, text)
        assert out == expected, (text, out)


def test_other_schemes_and_userinfo_are_still_masked():
    from drafts import leaks

    # Each beside a link that is routed, so the new link forms are known to be on.
    url = "http://localhost:5000"
    for text in ("ws://localhost:5000/x", "https://localhost:5000/x", "x//localhost:5000/y",
                 "///localhost:5000/y", "//localhost:5000@evil.test/",
                 "http:\\/\\/localhost:5000\\u0040evil.test", "//localhost:5000失"):
        out = _mask(url, f"{text} and //localhost:5000/ok")
        assert out.endswith(" and //127.0.0.1:50003/ok"), (text, out)
        out = out.removesuffix(" and //127.0.0.1:50003/ok")
        assert "50003" not in out and "<target>" in out, (text, out)
        assert not leaks(out, _target(url, {})), out


def test_quoted_cookie_value_is_read_without_its_quotes():
    from drafts import leaks

    accounts = {"member": {"Cookie": 'sid="qwxzkvbnmt"'}}
    target = _target("http://localhost:5000", accounts)
    assert leaks("the page showed qwxzkvbnmt", target)
    assert _mask("http://localhost:5000", "id qwxzkvbnmt end", accounts) == "id <redacted> end"


def test_quoted_word_cookie_counts_only_as_a_credential():
    from drafts import leaks

    target = _target("http://localhost:5000", {"member": {"Cookie": 'pref="sunflower"'}})
    assert leaks("sent pref=sunflower", target)
    assert not leaks("I like sunflower seeds", target)


def test_a_comma_after_is_refuses_only_right_before_the_login():
    from drafts import leaks

    target = _target("http://localhost:5000")
    assert leaks("The password is, member", target)
    assert not leaks("The token was, as expected, member", target)
