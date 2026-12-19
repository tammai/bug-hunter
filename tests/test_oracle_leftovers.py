import json
import subprocess
from pathlib import Path

from conftest import git, run_script
from test_oracle import DRAFT, SPEC, TEXTS, commit, hunted_repo, scope, story

ROOT = Path(__file__).resolve().parent.parent


def part(out, feature):
    return next(p for p in out["parts"] if p["feature"] == feature)


def check(tmp_path, repo, expected, *args):
    draft = tmp_path / "draft.md"
    draft.write_text(DRAFT.format(header="", expected=expected), encoding="utf-8")
    return run_script("drafts", "check", draft, *args)


def test_a_draft_citing_another_features_criterion_fails_the_part_check(make_repo, tmp_path):
    repo = hunted_repo(make_repo)
    spec = ("--oracle", repo / "spec")
    other = check(tmp_path, repo, "Listed, per F-TSK-02.AC1.", *spec, "--feature", "F-TSK-01")
    assert other.returncode == 1 and "F-TSK-02.AC1" in other.stdout, other.stdout
    assert "Traceback" not in other.stdout + other.stderr
    own = check(tmp_path, repo, "400, per F-TSK-01.AC2.", *spec, "--feature", "F-TSK-01")
    assert own.returncode == 0, own.stdout
    # Without --feature, any criterion of the lock is still accepted.
    assert check(tmp_path, repo, "Listed, per F-TSK-02.AC1.", *spec).returncode == 0
    alone = check(tmp_path, repo, "400, per F-TSK-01.AC2.", "--feature", "F-TSK-01")
    assert alone.returncode == 1 and alone.stderr.strip() == "error: --feature needs --oracle"


def test_classify_reads_the_lock_and_domain_once(make_repo, monkeypatch):
    import finding_v1
    import oracle

    repo = hunted_repo(make_repo)
    calls = {"lock": 0, "domain": 0}
    load_lock, domain_headings = oracle.load_lock, oracle.domain_headings

    def counted_lock(spec):
        calls["lock"] += 1
        return load_lock(spec)

    def counted_domain(spec):
        calls["domain"] += 1
        return domain_headings(spec)

    monkeypatch.setattr(oracle, "load_lock", counted_lock)
    monkeypatch.setattr(oracle, "domain_headings", counted_domain)
    text = DRAFT.format(header="", expected="Only a member (domain.md §Roles), F-TSK-01.AC2.")
    record = finding_v1.classify_by_oracle({}, text, repo / "spec")
    assert record["criterion"] == "F-TSK-01.AC2"
    assert calls == {"lock": 1, "domain": 1}


def test_a_failure_modes_heading_with_a_colon_is_counted(make_repo):
    repo = hunted_repo(make_repo)
    text = story("F-TSK-03", [("F-TSK-03.AC1", TEXTS["F-TSK-03.AC1"])], ["One", "Two"])
    commit(repo, {"spec/features/F-TSK-03.md": text.replace(
        "## Failure modes\n", "## Failure modes:\n")}, "colon")
    result, out = scope(repo)
    assert result.returncode == 0, result.stderr
    assert part(out, "F-TSK-03")["failure_modes"] == 2


def test_every_section_reader_goes_through_drafts_sections():
    import drafts
    import finding_v1
    import oracle

    assert finding_v1.sections is drafts.sections
    assert oracle.sections is drafts.sections
    text = ("# T\n\n## Expected:\nfirst\n```\n## Root cause\n```\n## Other\nx\n"
            "## EXPECTED\nsecond\n")
    body = ["first", "```", "## Root cause", "```", "second"]
    assert drafts.sections(text)["expected"] == body
    assert drafts.expected_body(text) == "\n".join(body)
    assert finding_v1._sections(text)["expected"] == "\n".join(body)
    assert oracle._section(text, "Expected") == body


def test_oracle_cuts_are_scopes_cuts(make_repo, monkeypatch, capsys):
    import oracle
    import scope as scope_module

    repo = hunted_repo(make_repo)
    for flag in (("--budget", "1"), ("--max", "0")):
        mine = run_script("oracle", "scope", repo, "--oracle", repo / "spec", *flag)
        theirs = run_script("scope", repo, *flag)
        # argparse names each program before its `error:`.
        last = [r.stderr.splitlines()[-1] for r in (mine, theirs)]
        assert (mine.returncode, last[0][last[0].index("error:"):]) == \
            (theirs.returncode, last[1][last[1].index("error:"):]), flag

    seen = []
    cut = scope_module._cut

    def spied(parts, cap, budget):
        seen.append((len(parts), cap, budget))
        return cut(parts, cap, budget)

    monkeypatch.setattr(oracle.scope, "_cut", spied)
    budget = scope_module.WORST_CASE_PER_HUNTER * 2
    assert oracle._main(["scope", str(repo), "--oracle", str(repo / "spec"), "--max", "3",
                         "--budget", str(budget)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert len(seen) == 1 and seen[0][1:] == (3, budget)
    ranked = seen[0][0]
    assert out["hunters"] == len(out["parts"]) == 2
    assert len(out["parts"]) + len(out["skipped"]) == ranked
    assert out["est_tokens"] == 2 * scope_module.TOKENS_PER_HUNTER
    assert out["budget"] == {"tokens": budget, "per_hunter": scope_module.WORST_CASE_PER_HUNTER,
                             "left_out": 1}


def history_calls(monkeypatch):
    import oracle

    calls = []
    run = subprocess.run

    def spied(cmd, *args, **kwargs):
        if "--numstat" in cmd and "--stdin" not in cmd:
            calls.append(list(cmd))
        return run(cmd, *args, **kwargs)

    monkeypatch.setattr(oracle.subprocess, "run", spied)
    return calls


def test_history_walk_names_only_unnamed_files_literally(make_repo, monkeypatch):
    import oracle

    repo = make_repo({})
    lock = {"criteria": [{"id": "F-A-1.AC1", "feature": "F-A-1", "file": "features/a.md",
                          "level": 2, "text_sha256": None}]}
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock),
                  "spec/features/a.md": story("F-A-1", [("F-A-1.AC1", "Given a, then b.")]),
                  "src/[ab].py": "x = 1\ny = 2\n", "src/a.py": "a = 1\n" * 50,
                  ".sdlc/state/2026-01-01-m-a.md": (
                      "# a\n\n## Tasks\n1. **A** — AC-001\n   - Files: `src/[ab].py`\n\n"
                      "## Criteria\n- F-A-1.AC1\n")}, "base")
    git(repo, "checkout", "-q", "-b", "side")
    commit(repo, {"src/[ab].py": "x = 1\ny = 2\nz = 3\n"}, "side")
    git(repo, "checkout", "-q", "-")
    commit(repo, {"src/a.py": "a = 2\n"}, "main")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff",
        "-s", "ours", "-m", "merge side", "side")
    calls = history_calls(monkeypatch)
    out = oracle.build(str(repo), repo / "spec")
    assert len(calls) == 1
    cmd = calls[0]
    assert cmd[cmd.index("--") + 1:] == [":(literal)src/[ab].py"]
    # base +2, the side commit +1 that an `-s ours` merge leaves out of the tree.
    assert part(out, "F-A-1")["changed_lines"] == 3


def test_history_walk_splits_long_command_lines(make_repo, monkeypatch):
    import oracle

    names = [f"src/{'n' * 80}{i:03}.py" for i in range(400)]
    repo = make_repo({})
    lock = {"criteria": [{"id": "F-A-1.AC1", "feature": "F-A-1", "file": "features/a.md",
                          "level": 2, "text_sha256": None}]}
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock),
                  "spec/features/a.md": story("F-A-1", [("F-A-1.AC1", "Given a, then b.")]),
                  **{n: "x = 1\n" for n in names},
                  ".sdlc/state/2026-01-01-m-a.md": (
                      "# a\n\n## Tasks\n1. **A** — AC-001\n   - Files: "
                      + ", ".join(f"`{n}`" for n in names) + "\n\n## Criteria\n- F-A-1.AC1\n")},
           "base")
    commit(repo, {names[-1]: "x = 1\ny = 2\n"}, "more")
    calls = history_calls(monkeypatch)
    out = oracle.build(str(repo), repo / "spec")
    assert len(calls) > 1
    assert all(sum(len(a) + 1 for a in cmd) <= 30_000 for cmd in calls)
    named = [a for cmd in calls for a in cmd[cmd.index("--") + 1:]]
    assert sorted(named) == sorted(f":(literal){n}" for n in names)
    feature = part(out, "F-A-1")
    assert feature["files"][0] == names[-1]
    assert feature["changed_lines"] == 2 + 7 and len(feature["files_left_out"]) == 392


def test_a_feature_across_two_story_files_briefs_from_both(make_repo):
    repo = hunted_repo(make_repo)
    lock = json.loads(SPEC["spec/criteria.lock.json"])
    for c in lock["criteria"]:
        if c["id"] == "F-TSK-01.AC2":
            c["file"] = "features/F-TSK-01-b.md"
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock),
                  "spec/features/F-TSK-01.md": story(
                      "F-TSK-01", [("F-TSK-01.AC1", TEXTS["F-TSK-01.AC1"])], ["One"]),
                  "spec/features/F-TSK-01-b.md": story(
                      "F-TSK-01", [("F-TSK-01.AC2", TEXTS["F-TSK-01.AC2"])], ["Two", "Three"],
                      "Only domain.md §Roles may create.")}, "split")
    result, out = scope(repo)
    assert result.returncode == 0, result.stderr
    create = part(out, "F-TSK-01")
    assert create["story"] == "spec/features/F-TSK-01.md"
    assert create["stories"] == ["spec/features/F-TSK-01.md", "spec/features/F-TSK-01-b.md"]
    assert create["failure_modes"] == 3
    assert create["domain_rules"] == ["Roles"]
    single = part(out, "F-TSK-03")
    assert single["stories"] == [single["story"]]


def test_hunt_passes_the_feature_and_every_story():
    text = (ROOT / "commands" / "hunt.md").read_text(encoding="utf-8")
    oracle = text[text.index("## Spec oracle"):text.index("## Running reference")]
    draft_check = next(line for line in oracle.splitlines() if "**Draft check" in line)
    assert '--feature "<' in draft_check
    hunt = next(line for line in oracle.splitlines() if "**Hunt (step 3.2)" in line)
    assert "`stories`" in hunt
