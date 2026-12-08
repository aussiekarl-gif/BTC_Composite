"""The matched ASX:IBIT paper benchmark refresh is scheduled and read-only."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/research_forward_ibit_matched_benchmark.yml"


class ForwardIbitBenchmarkWorkflowTests(unittest.TestCase):
    def test_weekday_refresh_runs_after_sydney_asx_close(self):
        y = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("cron: '0 10 * * 1-5'", y)
        self.assertIn("21:00 Sydney AEDT / 20:00 AEST", y)
        self.assertIn("workflow_dispatch:", y)

    def test_benchmark_is_read_only_and_never_changes_source_tapes(self):
        y = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("permissions:\n  contents: read", y)
        self.assertIn("git diff --exit-code -- data/research_forward_validation/", y)
        self.assertNotIn("git push", y)
        self.assertNotIn("ntfy.sh", y)
        self.assertNotIn("send_to_broker", y)
        self.assertIn("actions/upload-artifact@v4", y)

    def test_workflow_runs_this_regression_test_on_pr_and_main_push(self):
        y = WORKFLOW.read_text(encoding="utf-8")
        pull = y[y.index("  pull_request:"):y.index("  push:")]
        push = y[y.index("  push:"):y.index("  workflow_dispatch:")]
        self.assertIn("'tests/test_forward_ibit_benchmark_workflow.py'", pull)
        self.assertIn("'tests/test_forward_ibit_benchmark_workflow.py'", push)
        self.assertIn("python -m unittest discover -s tests -p 'test_forward_ibit_benchmark_workflow.py' -v", y)


if __name__ == "__main__":
    unittest.main()
