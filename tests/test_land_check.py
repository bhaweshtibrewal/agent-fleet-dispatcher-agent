"""land_check.py on real temporary git repos."""
import contextlib
import importlib.util
import io
import os
import pathlib
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent.parent / "skills" / "agent-fleet-dispatcher-agent" / "scripts"
spec = importlib.util.spec_from_file_location("land_check", HERE / "land_check.py")
lc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lc)


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = lc.main([str(a) for a in args])
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue() + err.getvalue()


@contextlib.contextmanager
def repo(branches, base=None):
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp, "r")
        root.mkdir()

        def git(*a):
            subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t", "-c", "commit.gpgsign=false", *a], cwd=root, env=env, check=True, capture_output=True)

        def fill(files):
            for p, text in files.items():
                f = root / p
                f.parent.mkdir(parents=True, exist_ok=True)
                f.unlink() if text is None else f.write_text(text, encoding="utf-8")
            git("add", "-A")
            git("commit", "--allow-empty", "-m", "x")
        git("init", "-b", "main")
        fill(base or {"a.txt": "1\n2\n3\n4\n5\n6\n7\n8\n9\n"})
        for name, files in branches.items():
            git("checkout", "-b", name, "main")
            fill(files)
        git("checkout", "main")
        yield root, git


def snapshot(root):
    return sorted((str(p.relative_to(root)), p.stat().st_size) for p in root.rglob("*") if p.is_file())


def test_demo_finds_every_planted_mistake():
    rc, out = run("demo")
    assert rc == 1
    for kind in ("SAME NUMBER", "GONE", "VERSION", "CONFLICT", "TEST CUT", "WRITTEN TWICE"):
        assert kind in out, (kind, out)


def test_clean_branches_pass_and_the_repo_is_untouched():
    with repo({"one": {"b.txt": "b\n"}, "two": {"c.txt": "c\n"}}) as (root, _):
        before = snapshot(root)
        rc, out = run("--repo", root, "one", "two")
        assert rc == 0 and "0 STOP, 0 LOOK" in out and "tests were not run" in out, out
        assert snapshot(root) == before


def test_same_file_merges_or_conflicts():
    with repo({"one": {"a.txt": "x\n2\n3\n4\n5\n6\n7\n8\n9\n"}, "two": {"a.txt": "1\n2\n3\n4\n5\n6\n7\n8\ny\n"}, "three": {"a.txt": "z\n2\n3\n4\n5\n6\n7\n8\n9\n"}}) as (root, _):
        before = snapshot(root)
        rc, out = run("--repo", root, "one", "two")
        assert rc == 0 and "SAME FILE" in out, out
        rc, out = run("--repo", root, "one", "three")
        assert rc == 1 and "CONFLICT" in out and "SAME FILE" not in out, out
        assert snapshot(root) == before


def test_outside_the_write_paths():
    with repo({"one": {"web/x.ts": "1\n", "server/y.ts": "1\n"}, "two": {"docs/x.md": "1\n"}}) as (root, _):
        plan = root.parent / "plan.txt"
        plan.write_text("GOAL: a page\nT1 | owner: builder | writes: web/ | needs: - | done: web/x.ts exists\n"
                        "T2 | owner: writer | writes: docs/ | needs: - | done: docs/x.md exists\nGATES: none\n")
        rc, out = run("--repo", root, "--plan", plan, "T1=one", "T2=two")
        assert rc == 1 and out.count("OUTSIDE") == 1 and "server/y.ts" in out, out
        rc, out = run("--repo", root, "--plan", plan, "T2=two")
        assert rc == 3 and "T1: no branch was given" in out, out
        assert run("--repo", root, "--plan", plan, "one")[0] == 2
        plan.write_text("nothing\n")
        assert run("--repo", root, "--plan", plan, "T1=one")[0] == 2


def test_uncommitted_work_in_a_worktree_is_a_stop():
    with repo({"one": {"b.txt": "b\n"}}) as (root, git):
        wt = root.parent / "wt one"
        git("worktree", "add", str(wt), "one")
        assert run("--repo", root, "--worktrees")[0] == 0
        (wt / "forgotten, really.txt").write_text("x")
        rc, out = run("--repo", root, "--worktrees")
        assert rc == 1 and "NOT COMMITTED" in out and "forgotten, really.txt" in out, out


def test_renamed_python_module_still_imported():
    base = {"app/util.py": "def helper_one():\n    return 1\n" * 5, "app/main.py": "x = 1\n"}
    with repo({"one": {"app/util.py": None, "app/tools.py": base["app/util.py"]}, "two": {"app/main.py": "from app.util import helper_one\n"}}, base) as (root, _):
        rc, out = run("--repo", root, "one", "two")
        assert rc == 1 and "GONE" in out and "app/main.py" in out, out


def test_empty_branch_wrong_name_and_no_repo_are_never_a_pass():
    with repo({"one": {}}) as (root, _):
        rc, out = run("--repo", root, "one")
        assert rc == 3 and "never committed" in out, out
        assert run("--repo", root, "nope")[0] == 2
        assert run("--repo", root, "--base=nope", "one")[0] == 2
        assert run("--repo", root)[0] == 2
        assert run("--repo", root.parent, "one")[0] == 2


def test_versions_and_lock_files():
    base = {"requirements.txt": "flask==3.0.0\n", "package-lock.json": "{}\n"}
    with repo({"one": {"requirements.txt": "flask==3.1.0\n", "package-lock.json": '{"a":1}\n'}, "two": {"requirements.txt": "flask>=3.0,<4 # x\n", "package-lock.json": '{"b":1}\n'}}, base) as (root, _):
        rc, out = run("--repo", root, "one", "two")
        assert rc == 1 and "flask is ==3.1.0 in one and >=3.0,<4 in two" in out and "LOCK FILE" in out, out


def test_a_line_that_only_looks_like_a_file_name_does_not_break_the_reader():
    with repo({"one": {"b.txt": "++ b/x\n"}, "two": {"müll, 1.txt": "x\n"}}) as (root, _):
        assert run("--repo", root, "one", "two")[0] == 0
