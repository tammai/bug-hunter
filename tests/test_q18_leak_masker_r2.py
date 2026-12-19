from test_q2_leak_tickets import _target


def test_only_the_documented_name_form_is_blanked_on_the_set_line():
    from drafts import leaks

    target = _target("http://localhost:5000", {"member": {"Cookie": "member_auth=sunflower"}})
    for named in ("**MEMBER_AUTH**=sunflower", "``MEMBER_AUTH``=sunflower",
                  "*MEMBER_AUTH*: sunflower", "MEMBER_AUTH is sunflower",
                  "[MEMBER_AUTH]: sunflower", "(MEMBER_AUTH): sunflower",
                  "<MEMBER_AUTH>=sunflower", "_MEMBER_AUTH_: sunflower",
                  "`MEMBER_AUTH`=sunflower", "`MEMBER_AUTH`: sunflower"):
        text = f"Set before running: `BASE`, {named}\n"
        assert leaks(text, target), text
    for text in ("Set before running: `BASE`, `MEMBER_AUTH`\n: sunflower\n",
                 "Set before running: `BASE`, `MEMBER_AUTH`\r\n  = sunflower\n",
                 "Set before running: `BASE`, `MEMBER_AUTH`\n**:** sunflower\n"):
        assert leaks(text, target), text
    worded = _target("http://localhost:5000")  # Bearer member
    for text in ("Set before running: `BASE`, `MEMBER_AUTH` (member's login header)\n",
                 "Set before running: `BASE`, `MEMBER_AUTH`\r\n",
                 "Set before running: `MEMBER_AUTH`, `BASE` (the dev URL)\n"):
        assert leaks(text, worded) == [], text
