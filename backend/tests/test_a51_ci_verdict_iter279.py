"""Audit A51: the in-app test runner is green only when the suite really ran tests and pytest itself said OK."""
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from ci import runner  # noqa: E402


def test_summary_counts_errors():
    assert runner._parse_summary("3 passed, 1 error in 2.0s") == (3, 0, 0, 2.0, 1)
    assert runner._parse_summary("ERROR tests/x.py - ImportError\n1 error in 0.3s")[4] == 1


def test_only_a_real_clean_run_is_green():
    assert runner.verdict(0, 10, 0, 0)[0] == "pass"
    assert runner.verdict(1, 9, 1, 0)[0] == "fail"           # one failure
    assert runner.verdict(5, 0, 0, 0)[0] == "no_tests"       # zero collected (pytest exit 5)
    assert runner.verdict(2, 0, 0, 1)[0] == "fail"           # collection error
    assert runner.verdict(4, 0, 0, 0)[0] == "no_tests"       # wrong path / usage error
    assert runner.verdict(3, 12, 0, 0)[0] == "fail"          # internal error after some passes (malformed run)


def test_missing_required_suite_turns_the_run_red(monkeypatch):
    monkeypatch.setattr(runner, "SUITES", [{"name": "Gone", "file": "tests/__no_such_suite__.py"}])
    report = runner.run_regression("test")
    assert report["status"] == "fail" and report["suites"][0]["status"] == "missing" and report["total_failed"] == 1
