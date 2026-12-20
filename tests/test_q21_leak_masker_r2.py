from test_q2_leak_tickets import _target


def test_only_a_token_shaped_scheme_of_the_accounts_own_headers_is_stripped():
    from drafts import leaks

    member = _target("http://localhost:5000",
                     {"member": {"Cookie": "member_auth=sunflower; theme=dark"}})
    assert leaks('echo "${MEMBER_AUTH#member_auth=sunflower;}"', member)
    both = _target("http://localhost:5000", {"ops42x": {"Authorization": "ApiKey OPS42X"},
                                             "bob": {"Authorization": "Bot OPS42Y1234"}})
    assert leaks('echo "${OPS42X_AUTH#ApiKey }"', both) == []
    other = _target("http://localhost:5000", {"ops42x": {"Authorization": "ApiKey OPS42X"},
                                              "bob": {"X-Key": "qwxzkvbnmtpl OPS42X"}})
    assert leaks('echo "${OPS42X_AUTH#qwxzkvbnmtpl }"', other)


def test_input_value_after_markup_newline_or_list_number_on_the_is_line_is_found():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('The password is: **<input value="member">**',
                 'The password is:\n<input value="member">',
                 'The password is: 1. <input value="member">'):
        assert leaks(text, target), text


def test_merged_escape_lookbehinds_dont_mask_plain_digits_or_percent_runs():
    from live_proxy import _masker

    mask = _masker(_target("http://localhost:5000", {}), "http://127.0.0.1:9")
    for text in (b"id 525100:5000 end", b"see %123450:5000 end"):
        assert mask(text) == text, text
    for text in (b"see %2520127.1:5000 end", b"see %25252520127.1:5000 end",
                 b"see %u0020127.1:5000 end", b"see \\020200:5000 end"):
        assert b"<target>" in mask(text), text
