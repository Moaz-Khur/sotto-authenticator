"""Tests for run_phase in check-ios-revocation-relaunch.py. They mock xcodebuild, so no Xcode is needed.

Run from the repository root: python3 -m unittest discover -s scripts -p 'test_*.py'
"""

import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import unittest
from unittest import mock

SCRIPT = Path(__file__).with_name("check-ios-revocation-relaunch.py")
spec = importlib.util.spec_from_file_location("check_ios_revocation_relaunch", SCRIPT)
relaunch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relaunch)

TEST = "writesCheckpointBeforeAppRelaunch"


def marker(pid, test=TEST):
    return f"Sotto revocation relaunch {test}() pid={pid}"


class RunPhaseTests(unittest.TestCase):
    def run_phase(self, returncode, stdout):
        result = subprocess.CompletedProcess([], returncode, stdout=stdout)
        printed = io.StringIO()
        with mock.patch.object(relaunch.subprocess, "run", return_value=result), \
                contextlib.redirect_stdout(printed):
            try:
                return relaunch.run_phase(Path("/tmp/run.xctestrun"), "platform=iOS Simulator", TEST), printed.getvalue()
            except SystemExit as error:
                return error, printed.getvalue()

    def test_a_failed_xcodebuild_reports_its_exit_status(self):
        output = f"{marker(101)}\n** TEST FAILED **"
        error, printed = self.run_phase(65, output)
        self.assertIsInstance(error, SystemExit)
        self.assertIn(TEST, str(error))
        self.assertIn("exited with status 65", str(error))
        self.assertIn(output, printed)

    def test_a_passing_run_without_a_marker_says_so(self):
        error, printed = self.run_phase(0, "** TEST SUCCEEDED **")
        self.assertIsInstance(error, SystemExit)
        self.assertIn("printed no app process marker", str(error))
        self.assertIn("** TEST SUCCEEDED **", printed)

    def test_two_distinct_processes_are_named(self):
        output = f"{marker(101)}\n{marker(202)}"
        error, printed = self.run_phase(0, output)
        self.assertIsInstance(error, SystemExit)
        self.assertIn("observed 2", str(error))
        self.assertIn("pid=101", str(error))
        self.assertIn("pid=202", str(error))
        self.assertIn(output, printed)

    def test_the_three_failures_give_different_messages(self):
        messages = {str(self.run_phase(code, out)[0]) for code, out in
                    [(65, marker(101)), (0, ""), (0, f"{marker(101)}\n{marker(202)}")]}
        self.assertEqual(len(messages), 3)

    def test_repeated_copies_of_one_marker_count_once(self):
        pid, printed = self.run_phase(0, f"{marker(101)}\n{marker(101)}")
        self.assertEqual(pid, "101")
        self.assertIn("passed in app process 101", printed)

    def test_one_marker_returns_its_pid(self):
        pid, _ = self.run_phase(0, marker(101))
        self.assertEqual(pid, "101")

    def test_a_marker_from_another_test_is_reported(self):
        error, _ = self.run_phase(0, marker(101, test="readsCheckpointAfterAppRelaunch"))
        self.assertEqual(str(error), f"Expected {TEST} but ran readsCheckpointAfterAppRelaunch.")


if __name__ == "__main__":
    unittest.main()
