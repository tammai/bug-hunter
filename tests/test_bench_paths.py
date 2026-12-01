import os

from test_bench import P1, PLANTED_CORE, bench, fake_claude_env, make_case, make_upstream, patch_of


def test_relative_case_and_work_paths_work(tmp_path):
    repo, sha = make_upstream(tmp_path)
    make_case(tmp_path / "cases", "calc-hunt", repo, sha,
              patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])

    made = bench("prepare", os.path.join("cases", "calc-hunt"), "--work", "work", cwd=tmp_path)
    assert made.returncode == 0, made.stderr

    env, _home, log = fake_claude_env(tmp_path)
    run = bench("run", "calc-hunt", "--cases", "cases", "--labels", "labels", "--work", "work",
                "--out", "out", "--yes", env=env, cwd=tmp_path)
    assert run.returncode == 0, run.stderr
    assert all(os.path.isabs(line.split('"cwd": "')[1]) for line in
               log.read_text(encoding="utf-8").splitlines())
