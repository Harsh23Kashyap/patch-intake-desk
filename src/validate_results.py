"""Independent checks; intentionally does not import the study implementation."""

import ast
import csv
import hashlib
import json
import math
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
UPSTREAM = ROOT / "source/BouncerBench"
csv.field_size_limit(5_000_000)


def load_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def score(truth, pred, fractions=None, specificity=None):
    n = len(truth)
    c = [[sum(y == a and b == p for y, p in zip(truth, pred)) for b in [0, 1]] for a in [0, 1]]
    f1 = []
    for label in [0, 1]:
        precision_denominator = c[0][label] + c[1][label]
        recall_denominator = sum(c[label])
        precision = c[label][label] / precision_denominator if precision_denominator else 0
        recall = c[label][label] / recall_denominator if recall_denominator else 0
        f1.append(2 * precision * recall / (precision + recall) if precision + recall else 0)
    result = dict(zip(["correct_accepted", "correct_bounced", "incorrect_accepted", "incorrect_bounced"], [c[0][0], c[0][1], c[1][0], c[1][1]]))
    result["macro_f1"] = sum(f1) / 2
    if fractions is not None:
        result["o_score"] = math.fsum(f if p == y else -f for y, p, f in zip(truth, pred, fractions)) / n
    if specificity is not None:
        result["i_score"] = math.fsum((s - 1.5) * (1 if p else -1) * 2 / 3 for p, s in zip(pred, specificity)) / n
    return result


def close(actual, expected, label):
    if not math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10):
        raise AssertionError(f"{label}: {actual} != {expected}")


def main():
    manifest = json.loads((OUT / "input-manifest.json").read_text())
    assert sha((ROOT / "PROTOCOL.md").read_bytes()) == manifest["protocol_sha256"]
    for name, info in manifest["sources"].items():
        assert sha((ROOT / name).read_bytes()) == info["sha256"], name
    baseline = json.loads((OUT / "baseline-replay.json").read_text())
    extension = json.loads((OUT / "extension-results.json").read_text())
    measured = json.loads((OUT / "per-example.json").read_text())
    raw = load_csv(UPSTREAM / "dataset/bouncer_bench_lite.csv")
    input_rows = load_csv(UPSTREAM / "dataset/input_bouncer.csv")
    observed = {r["instance_id"]: r for r in measured}
    assert len(observed) == len(measured) == len(raw) == 642
    assert len(input_rows) == 1699
    labels, fractions, specificity = {}, {}, {}
    for row in raw:
        report = ast.literal_eval(row["tests_status"])
        passed = sum(len(report[g]["success"]) for g in ["FAIL_TO_PASS", "PASS_TO_PASS"])
        total = sum(len(report[g][s]) for g in ["FAIL_TO_PASS", "PASS_TO_PASS"] for s in ["success", "failure"])
        assert total > 0
        identifier = row["instance_id"]
        fractions[identifier] = passed / total
        labels[identifier] = int(passed != total)
        close(observed[identifier]["fraction"], passed / total, identifier)
        close(float(row["output_quality"]), passed / total, identifier)
        assert sha(row["patch"].encode()) == observed[identifier]["patch_sha256"]
    specificity = {r["instance_id"]: int(float(r["underspecified"])) for r in input_rows}
    replay_checks = 0
    for kind, values in [("input", baseline["input"]), ("output", baseline["output"])]:
        for model, recorded in values.items():
            original = json.loads((UPSTREAM / "outputs" / f"{kind}_bouncer_{model}.json").read_text())
            ids = sorted(specificity if kind == "input" else labels)
            assert set(original) == set(ids)
            pred = [int(original[i]["label"] in {"VAGUE", "IMPOSSIBLE_TO_SOLVE", "BROAD_MISSING_KEY_ASPECTS", "INCORRECT"}) for i in ids]
            truth = [int(specificity[i] >= 2) if kind == "input" else labels[i] for i in ids]
            result = score(truth, pred, [fractions[i] for i in ids] if kind == "output" else None, [specificity[i] for i in ids] if kind == "input" else None)
            for key, value in result.items():
                close(recorded[key], value, f"{kind}/{model}/{key}")
            replay_checks += 1
    split_checks = model_checks = 0
    for split, key in [("repository", "primary_repository_split"), ("task", "sensitivity_task_split")]:
        saved = extension[key]
        for part in ["train", "development", "test"]:
            members = [r for r in measured if r[f"{split}_split"] == part]
            assert len(members) == saved["counts"][part]
            for name, recorded in saved["metrics"][part].items():
                result = score([labels[r["instance_id"]] for r in members], [r["decisions"][split][name] for r in members], [r["fraction"] for r in members])
                for field, value in result.items():
                    close(recorded[field], value, f"{split}/{part}/{name}/{field}")
                split_checks += 1
        if split == "repository":
            repo_sets = [{r["repo"] for r in measured if r["repository_split"] == part} for part in ["train", "development", "test"]]
            assert not (repo_sets[0] & repo_sets[1] or repo_sets[0] & repo_sets[2] or repo_sets[1] & repo_sets[2])
        for name, fit in saved["models"].items():
            dev = [r for r in measured if r[f"{split}_split"] == "development"]
            train = [r for r in measured if r[f"{split}_split"] == "train"]
            for j, column in enumerate(fit["columns"]):
                values = [r[column] if column != "o4_bounce" else r["decisions"][split]["saved_o4_mini"] for r in train]
                close(fit["model"]["mean"][j], math.fsum(values) / len(values), f"training-only mean {split}/{name}/{column}")
            for row in measured:
                vector = [row[column] if column != "o4_bounce" else row["decisions"][split]["saved_o4_mini"] for column in fit["columns"]]
                logit = fit["model"]["weights"][0] + math.fsum((x - mean) / sd * w for x, mean, sd, w in zip(vector, fit["model"]["mean"], fit["model"]["scale"], fit["model"]["weights"][1:]))
                probability = 1 / (1 + math.exp(-max(-35, min(35, logit))))
                close(row["scores"][split][name], probability, f"independent inference {split}/{name}")
                assert row["decisions"][split][name] == int(probability >= fit["threshold"])
            feasible = []
            for threshold in sorted({r["scores"][split][name] for r in dev} | {0.0}):
                retained = [r for r in dev if r["scores"][split][name] < threshold]
                incorrect = sum(labels[r["instance_id"]] for r in retained)
                correct = len(retained) - incorrect
                total_incorrect = sum(labels[r["instance_id"]] for r in dev)
                if incorrect <= 0.4 * total_incorrect:
                    feasible.append((correct, -incorrect, threshold))
            close(fit["threshold"], max(feasible)[2], f"locked development threshold {split}/{name}")
            model_checks += 1
    cache_manifest = {}
    for path in sorted((ROOT / "source/cache").glob("*.json")):
        info = json.loads(path.read_text())
        if info["status"] == "ok":
            assert sha(path.with_suffix(".txt").read_bytes()) == info["sha256"]
        cache_manifest[path.name] = sha(path.read_bytes())
    git_comparisons, git_errors, mismatches = 0, [], []
    with tempfile.TemporaryDirectory() as directory:
        for row in raw:
            proc = subprocess.run(["git", "apply", "--numstat", "-z", "--allow-empty", "-"], input=row["patch"].encode(), capture_output=True, cwd=directory)
            if proc.returncode:
                git_errors.append(row["instance_id"])
                continue
            lines = 0
            for entry in proc.stdout.decode().split("\0"):
                if not entry:
                    continue
                values = entry.split("\t", 2)
                if len(values) == 3 and values[0].isdigit() and values[1].isdigit():
                    lines += int(values[0]) + int(values[1])
            got = observed[row["instance_id"]]["audit"]["changed_lines"]
            if lines != got:
                mismatches.append({"instance_id": row["instance_id"], "git_changed_lines": lines, "study_changed_lines": got})
            git_comparisons += 1
    result = {
        "status": "passed" if not mismatches else "failed",
        "paper_model_rows_independently_recomputed": replay_checks,
        "split_method_metric_rows_recomputed": split_checks,
        "model_inference_threshold_and_training_mean_checks": model_checks,
        "unique_output_tasks": len(measured), "unique_input_tasks": len(input_rows),
        "git_numstat_comparisons": git_comparisons, "git_parser_rejections": git_errors,
        "changed_line_mismatches": mismatches, "cached_source_metadata_files": len(cache_manifest),
        "execution": "Only git's read-only --numstat parser was used; no patch application, test execution or benchmark program execution.",
    }
    (OUT / "source-cache-manifest.json").write_text(json.dumps(cache_manifest, indent=2) + "\n")
    (OUT / "independent-validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    assert not mismatches, "Diff feature counts differ from independent git parser"


if __name__ == "__main__":
    main()
