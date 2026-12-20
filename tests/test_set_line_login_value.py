from test_q2_leak_tickets import _target


def _member():
    return _target("http://localhost:5000",
                   {"member": {"Cookie": "member_auth=sunflower; theme=normal"}})


def test_login_value_in_the_set_lines_description_slot_is_refused():
    from drafts import leaks

    member = _member()
    for text in ("Set before running: `BASE` (the dev URL), `MEMBER_AUTH` (sunflower)\n",
                 "Set before running: `BASE`, `MEMBER_AUTH`, sunflower\n",
                 "Set before running: `BASE`, MEMBER_AUTH (Sunflower)\n",
                 "Title\nSet before running: `BASE`, `MEMBER_AUTH` (logs in with SUNFLOWER)\n"):
        found = leaks(text, member)
        assert any("login value of account member" in f for f in found), (text, found)
    # An escaped line break glued to the value, or a letter of another script beside it.
    setup = "Set before running: `BASE`, `MEMBER_AUTH` "
    for slot in ("(x\\nsunflower)", "(x%0Asunflower)", "(x%0Dsunflower)", "(x\\x0asunflower)",
                 "(x\\u2028sunflower)", "(xin chào\\r\\nsunflower)", "(密码sunflower)",
                 "(sunflower失败)", "(sunflowerñ)", "(ésunflower)"):
        found = leaks(setup + slot + "\n", member)
        assert any("login value of account member" in f for f in found), (slot, found)
    # A Set line that only a decoding shows, its value behind a second escaped break.
    for brk, esc in (("\\n", "\\\\n"), ("%0A", "%250A")):
        text = (f"# Bug{brk}{setup}(x{esc}sunflower)\n"
                f"{setup}(a header that logs in as member)\nbody\n")
        found = leaks(text, member)
        assert any("login value of account member" in f for f in found), (brk, found)


def test_documented_set_line_without_the_value_still_passes():
    from drafts import leaks

    member = _member()
    # The account's name and a non-session cookie's word value (theme=normal) aren't logins.
    text = ("Set before running: `BASE` (the dev or UAT URL), `MEMBER_AUTH` "
            "(a header that logs in as member, a normal user)\n")
    assert leaks(text, member) == []
    # The value outside the Set line, as prose, still counts only as a credential.
    assert leaks("The sunflower fields are nice\n", member) == []
    # An account whose login is its own name: the documented line names it, so it passes.
    bob = _target("http://localhost:5000", {"bob": {"Cookie": "session_auth=bobbie"},
                                            "bobbie": {"Cookie": "session_auth=xkq7Zt9Pw2"}})
    assert leaks("Set before running: `BASE`, `BOB_AUTH` (a header that logs in as bobbie)\n",
                 bob) == []
