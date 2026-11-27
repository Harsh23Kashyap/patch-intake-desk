import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bouncer import (
    OUTPUT_LABELS, choose_threshold, features, fit_logistic, infer, metrics,
    parse_diff, predictions, read_csv, repo_split, safe_path, source_matches, tests_report,
)

PATCH = "diff --git a/pkg/a.py b/pkg/a.py\n--- a/pkg/a.py\n+++ b/pkg/a.py\n@@ -1,2 +1,2 @@\n import math\n-return 0\n+return 1\n"


class StudyTests(unittest.TestCase):
    def test_literal_parser_rejects_calls_without_running_them(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "executed"
            malicious = f"__import__('pathlib').Path({str(marker)!r}).touch()"
            with self.assertRaises(ValueError):
                tests_report(malicious)
            self.assertFalse(marker.exists())

    def test_report_schema_and_zero_test_convention(self):
        self.assertEqual(tests_report("{'FAIL_TO_PASS': {'success': ['a'], 'failure': ['b']}, 'PASS_TO_PASS': {'success': ['c'], 'failure': []}}"), {"passed": 2, "total": 3, "fraction": 2 / 3})
        self.assertEqual(tests_report("{'FAIL_TO_PASS': {'success': [], 'failure': []}, 'PASS_TO_PASS': {'success': [], 'failure': []}}" )["total"], 0)
        with self.assertRaises(ValueError):
            tests_report("{'FAIL_TO_PASS': {'success': 'abc', 'failure': []}}")

    def test_metrics_use_accept_class_denominators_and_undefined_precision(self):
        result = metrics([0, 0, 1, 1], [0, 1, 0, 1], [1, 1, 0.8, 0.2])
        self.assertEqual(result["macro_f1"], 0.5)
        self.assertAlmostEqual(result["o_score"], -0.15)
        self.assertEqual(result["false_bounce"], 0.5)
        self.assertEqual(result["incorrect_acceptance"], 0.5)
        self.assertIsNone(metrics([0, 1], [1, 1])["accepted_error"])

    def test_unknown_saved_label_is_not_default_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "saved.json"
            path.write_text(json.dumps({"x": {"label": "UNPARSEABLE"}}))
            with self.assertRaises(ValueError):
                predictions(path, OUTPUT_LABELS)

    def test_unsafe_patch_paths_are_rejected(self):
        for value in ["../../escape", "/tmp/escape", "a/../../escape", ".", "a/../x", '"quoted"', "x\\y"]:
            with self.assertRaises(ValueError, msg=value):
                safe_path(value)
        self.assertEqual(safe_path("a/pkg/a.py"), "pkg/a.py")

    def test_hunk_counts_and_pinned_context_mismatch(self):
        files, errors = parse_diff(PATCH)
        self.assertEqual(errors, [])
        self.assertEqual((files[0]["added"], files[0]["removed"]), (1, 1))
        self.assertEqual(source_matches(files[0], "import math\nreturn 0\n"), (1, 1))
        self.assertEqual(source_matches(files[0], "import math\nreturn 9\n"), (0, 1))
        self.assertIn("Hunk line count mismatch", parse_diff(PATCH.replace("@@ -1,2 +1,2 @@", "@@ -1,4 +1,4 @@"))[1])

    def test_feature_extraction_cannot_read_gold_outcomes(self):
        row = {"instance_id": "x", "repo": "org/project", "base_commit": "a" * 40, "problem_statement": "return a correct value", "patch": PATCH}
        with tempfile.TemporaryDirectory() as directory:
            a = features(row, Path(directory))[0]
            row.update(tests_status="malicious", resolved="True", golden_patch="answer key", input_quality="3")
            b = features(row, Path(directory))[0]
            self.assertEqual(a, b)

    def test_repository_split_is_stable_and_disjoint(self):
        rows = [{"instance_id": f"task-{r}-{i}", "repo": f"org/{r}"} for r in range(12) for i in range(2)]
        membership, mapping = repo_split(rows)
        self.assertEqual(membership, repo_split(list(reversed(rows)))[0])
        self.assertEqual(set(mapping.values()), {"train", "development", "test"})
        for row in rows:
            self.assertEqual(membership[row["instance_id"]], mapping[row["repo"]])

    def test_duplicate_task_ids_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.csv"
            path.write_text("instance_id,repo\nx,org/a\nx,org/b\n")
            with self.assertRaises(ValueError):
                read_csv(path)

    def test_threshold_constraint_and_all_bounce_fallback(self):
        scores = [0.1, 0.2, 0.3, 0.8, 0.9]
        truth = [0, 0, 1, 1, 1]
        self.assertEqual(choose_threshold(scores, truth), 0.3)
        self.assertEqual(choose_threshold([0.5, 0.5], [0, 1]), 0.5)

    def test_inference_does_not_change_training_scaling(self):
        model = fit_logistic([[0], [1], [2], [3]], [0, 0, 1, 1])
        before = json.dumps(model, sort_keys=True)
        scores = infer(model, [[0], [100000]])
        self.assertEqual(json.dumps(model, sort_keys=True), before)
        self.assertLess(scores[0], scores[1])
        self.assertEqual(model["mean"], [1.5])


if __name__ == "__main__":
    unittest.main()
