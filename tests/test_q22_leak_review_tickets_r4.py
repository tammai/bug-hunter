from test_q2_leak_tickets import _target
from test_q16_leak_residuals import LISTENER, _mask

LISTENER_HOST = LISTENER.removeprefix("http://")


def test_an_unrouted_link_in_every_slash_form_to_a_dotless_target_is_masked():
    from drafts import leaks

    url = "http://ref"
    for slashes in ("//", "\\/\\/", "/\\/", "\\//"):
        text = f'"{slashes}ref;x"'
        out = _mask(url, text)
        assert "ref" not in out, (text, out)
        assert not leaks(out, _target(url, {})), (text, out)


def test_a_link_in_every_slash_form_to_a_dotless_target_still_routes():
    url = "http://ref"
    for slashes in ("//", "\\/\\/", "/\\/", "\\//"):
        text = f'<a href="{slashes}ref/x">'
        out = _mask(url, text)
        assert LISTENER_HOST in out, (text, out)
        assert "ref/x" not in out.replace("href", ""), (text, out)
