"""Q-019: git's error line never names an unconfigured host or prints the server's own text."""

import pytest

SECRETS = ("secret-host", "QSECRET", "10.9.8.7")


def _error(stderr: str, remotes: str = "") -> str:
    from drafts import _git_error

    return _git_error(stderr, remotes)


@pytest.mark.parametrize("stderr", [
    # An earlier `error:` line named the host; the `fatal:` line after it is what's printed.
    "error: RPC failed; curl 6 Could not resolve host: secret-host.example\n"
    "fatal: expected flush after ref listing\n",
    "ssh: Could not resolve hostname secret-host.example: nodename nor servname provided\n"
    "fatal: Could not read from remote repository.\n",
    # With no `fatal:` line, the host named in curl's, ssh's or git's own reason is masked.
    "error: RPC failed; curl 6 Could not resolve host: secret-host.example\n",
    "error: RPC failed; curl 7 Failed to connect to secret-host.example port 443 after 3 ms\n",
    "error: RPC failed; curl 7 Failed to connect to 10.9.8.7 port 443: Connection refused\n",
    "error: RPC failed; curl 5 Could not resolve proxy: secret-host.example\n",
    "ssh: connect to host secret-host.example port 22: Connection refused\n",
    "fatal: unable to look up secret-host.example (port 9418) (nodename nor servname)\n",
    "fatal: unable to connect to secret-host.example:\n",
])
def test_an_unconfigured_host_in_a_git_error_is_masked(stderr):
    why = _error(stderr)
    for secret in SECRETS:
        assert secret not in why, why


def test_the_fatal_line_is_printed_before_an_earlier_error_line():
    why = _error("error: RPC failed; curl 6 Could not resolve host: secret-host.example\n"
                 "fatal: expected flush after ref listing\n")
    assert why == "fatal: expected flush after ref listing", why


@pytest.mark.parametrize("stderr", [
    "fatal: remote error: access denied for QSECRET on secret-host.example\n",
    "fatal: remote error: \x1b[31mQSECRET\x1b[0m\n",
    "remote: QSECRET lives at secret-host.example\nremote: more QSECRET\n",
    "remote: QSECRET lives at secret-host.example\nerror: remote error: QSECRET\n",
])
def test_the_server_text_in_a_git_error_is_never_printed(stderr):
    why = _error(stderr)
    for secret in SECRETS:
        assert secret not in why, why
    assert "\x1b" not in why, repr(why)


def test_a_remote_error_still_says_the_server_refused():
    why = _error("fatal: remote error: access denied for QSECRET\n")
    assert why.startswith("fatal: remote error:"), why


@pytest.mark.parametrize("stderr", [
    'fatal: unable to access "https://secret-host.example/a.git?private_token=QSECRET": x\n',
    'fatal: unable to access "https://secret-host.example/a b.git?private_token=QSECRET"\n',
    "fatal: unable to access https://secret-host.example/a b.git?private_token=QSECRET\n",
    "fatal: unable to access https://secret-host.example/a b.git?t=QSECRET: Failed\n",
    "fatal: repository https://secret-host.example/my repo?t=QSECRET not found\n",
    'fatal: could not read "https://u@secret-host.example/a b?t=QSECRET" now\n',
    # An unclosed quote: everything after it is masked.
    'fatal: could not read " QSECRET\n',
    "fatal: could not read ' QSECRET\n",
])
def test_a_double_quoted_or_spaced_url_in_a_git_error_is_masked(stderr):
    why = _error(stderr)
    for secret in SECRETS:
        assert secret not in why, why


def test_a_plain_git_error_stays_readable():
    assert _error("fatal: not a git repository (or any of the parent directories): .git\n") == (
        "fatal: not a git repository (or any of the parent directories): .git")
    assert _error("fatal: the remote end hung up unexpectedly\n") == (
        "fatal: the remote end hung up unexpectedly")
    assert _error("fatal: unable to look up current user in the passwd file: no such user\n") == (
        "fatal: unable to look up current user in the passwd file: no such user")
