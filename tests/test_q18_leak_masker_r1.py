import os
from pathlib import Path, PureWindowsPath

import pytest
from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:9"


def test_a_value_after_an_auth_name_on_the_set_line_still_counts():
    from drafts import leaks

    target = _target("http://localhost:5000", {"member": {"Cookie": "member_auth=sunflower"}})
    for text in ("Set before running: `BASE`, MEMBER_AUTH=sunflower\n",
                 "Set before running: `BASE`, `MEMBER_AUTH`: sunflower\n",
                 'curl -H "${MEMBER_AUTH:-sunflower}" "$BASE/x"',
                 'curl -H "${MEMBER_AUTH:=sunflower}" "$BASE/x"'):
        assert leaks(text, target), text
    worded = _target("http://localhost:5000")  # Bearer member
    for text in ("Set before running: `BASE`\u2028`MEMBER_AUTH` member\n",
                 "Set before running: `BASE`\x85`MEMBER_AUTH` member\n",
                 "Set before running: `BASE`\nSet before running: `MEMBER_AUTH` member\n"):
        assert leaks(text, worded), text
    for text in ("Set before running: `BASE`, `MEMBER_AUTH` (member's login header)\n",
                 'curl -H "${MEMBER_AUTH}" "$BASE/x"'):
        assert leaks(text, worded) == [], text


@pytest.mark.parametrize("before", ["%u0020", "\\000020", "%" + "25" * 8 + "20",
                                    "%" + "25" * 15 + "20", "%20", "\\x20", "\\u0020",
                                    "\\U00000020", "\\040", " ", "_", "失", "\n"])
def test_short_loopback_after_any_escape_ending_in_a_digit(before):
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for form in ("127.1:5000", "0177.1:5000", "0:5000"):
        text = f"see {before}{form} end"
        out = mask(text.encode()).decode("utf-8")
        assert form not in out and "<target>" in out, (text, out)
        assert leaks(text, target), text


@pytest.mark.parametrize("url", ["http://127.1:5000", "http://0:5000", "http://0177.0.0.1:5000",
                                 "http://[::ffff:127.0.0.1]:5000", "http://localhost.:5000"])
def test_a_target_at_a_short_octal_or_mapped_loopback_spelling_counts_as_localhost(url):
    from drafts import leaks
    from live_proxy import _masker, _place

    target = _target(url, {})
    assert leaks("see localhost:5000 end", target), url
    mask = _masker(target, LISTENER)
    out = mask(b"see localhost:5000 and 127.0.0.1:5000 end")
    assert b"localhost" not in out and b"127.0.0.1:5000" not in out, (url, out)
    assert mask(b"see 192.168.127.1:5000 end") == b"see 192.168.127.1:5000 end"
    assert _place(target) == _place(_target("http://localhost:5000", {}))


def test_a_login_after_a_tag_with_attributes_is_found():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("The password is: <span class=x>member</span>",
                 'The password is: <code class="a b">member</code>',
                 "The password is:<br />\nmember"):
        assert leaks(text, target), text


def test_a_frame_with_parentheses_in_its_name_is_dropped():
    import browser

    frames = ["at new Foo (bar) (file.js:1:1)", "at Foo (bar) (/x/a.js:1:2)",
              "at eval (eval at foo (file.js:1:1), <anonymous>:1:1)"]
    kept = ["at least (3)", "at least 3 rows expected (got 2)", "at 12/19/2026 10:30:45"]
    assert browser._lines("\n".join(["Error: boom", *kept, *frames])) == ["Error: boom", *kept]


def test_a_root_relative_windows_spec_path_keeps_its_drive_and_dotdot():
    import oracle

    # \repo\spec has no drive but a root: it is absolute to the working folder's drive.
    spec = PureWindowsPath("\\repo\\link\\..\\spec")
    assert oracle._absolute(spec, lambda part: "D:\\" if part in ("\\", "") else part) == \
        PureWindowsPath("D:\\repo\\link\\..\\spec")
    drive = PureWindowsPath("C:repo\\link\\..\\spec")
    assert oracle._absolute(drive, lambda part: "C:\\work" if part == "C:" else part) == \
        PureWindowsPath("C:\\work\\repo\\link\\..\\spec")
    here = Path("sub/../spec")
    assert oracle._absolute(here) == Path(os.getcwd()) / "sub/../spec"
