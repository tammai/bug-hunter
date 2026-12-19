from test_q2_leak_tickets import _target


def test_the_end_of_a_triple_quote_is_no_empty_value():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('password = """\nmember\n"""', "token = ''' member '''",
                 'password = """ member """'):
        assert leaks(text, target), text
    for text in ('password="" member', '"password": "", "x": "member"'):
        assert leaks(text, target) == [], text
