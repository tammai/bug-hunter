from test_q2_leak_tickets import _target
from test_q16_leak_residuals import _mask


def test_ipv6_ending_in_a_compressed_run_with_another_port_is_the_target():
    from drafts import leaks

    url = "http://[2001:db8::]:5000"
    for text in ("at 2001:db8:::8080 now", "at 2001:db8:0:0:0:0:::8080 x"):
        assert leaks(text, _target(url, {})), text
    assert _mask(url, "at 2001:db8:::8080 now") == "at <target>:8080 now"
    assert not leaks("at 2001:db8::1:8080 now", _target(url, {}))
