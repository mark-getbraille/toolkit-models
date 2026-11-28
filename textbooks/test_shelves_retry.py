"""run_gh repeats reads after GitHub's temporary errors, never writes."""
import subprocess

import shelves


class Done:
    def __init__(self, code, err=""):
        self.returncode, self.stdout, self.stderr = code, "ok" if not code else "", err


def test_a_read_is_repeated_after_a_504(monkeypatch):
    calls = []
    answers = [Done(1, "gh: We couldn't respond to your request in time. (HTTP 504)"), Done(0)]
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (calls.append(a), answers.pop(0))[1])
    code, out, _ = shelves.run_gh(["api", "repos/x/y/releases?per_page=30", "--paginate"], sleep=lambda s: None)
    assert code == 0 and out == "ok" and len(calls) == 2


def test_a_write_is_never_repeated(monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (calls.append(a), Done(1, "HTTP 504"))[1])
    code, _o, _e = shelves.run_gh(["api", "-X", "DELETE", "repos/x/y/releases/assets/1"], check=False,
                                  sleep=lambda s: None)
    assert code == 1 and len(calls) == 1
