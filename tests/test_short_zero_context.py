from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:9"


def test_short_zero_form_after_a_bracket_comma_or_letter_is_ordinary_text():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for text in ("items[0:5000]", "{0:5000}", "(0:5000)", "a,0:5000", "x0:5000",
                 "Z0.0:5000", "items[0.0:5000]", "buf[0.0.0:5000]"):
        assert mask(text.encode()) == text.encode(), text
        assert leaks(text, target) == [], text


def test_short_zero_form_elsewhere_and_the_whole_form_are_still_masked():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for text in ("see 0:5000 end", "http://0:5000/", "@0.0:5000", "_0:5000", "\\400:5000",
                 "\"0:5000\"", "=0:5000", "items[0.0.0.0:5000]", "é0:5000",
                 # Letters re.I folds into ASCII, and single-letter escapes the scan decodes.
                 "\u212a0:5000", "ſ0:5000", "İ0:5000", "ı0:5000", "\\n0:5000", "\\t0:5000",
                 "\\r0:5000", '{"a":"x\\n0:5000"}',
                 # An entity without `;` and a terminal code, both ending in a letter.
                 "&amp0:5000", "&lt0:5000", "&nbsp0.0:5000", "&AMP0:5000", "&plusmn0:5000",
                 "\x1b[1m0:5000", "\x1b[38;5;196m0:5000", "\x1b[[0:5000",
                 '{"log":"\\u001b[32m0:5000"}'):
        out = mask(text.encode()).decode()
        assert "0:5000" not in out, (text, out)
        assert leaks(text, target), text
