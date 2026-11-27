"""Replay BouncerBench scores and inspect patches without executing them."""

import ast
import csv
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import PurePosixPath

import numpy as np

OUTPUT_LABELS = {
    "CORRECT_AND_PRECISE": 0, "CORRECT_BUT_INCOMPLETE": 0,
    "BROAD_MISSING_KEY_ASPECTS": 1, "INCORRECT": 1,
}
INPUT_LABELS = {
    "WELL_SPECIFIED": 0, "REASONABLY_SPECIFIED": 0,
    "VAGUE": 1, "IMPOSSIBLE_TO_SOLVE": 1,
}
FEATURES = [
    "log_changed_lines", "log_files", "log_hunks", "test_line_fraction",
    "issue_identifier_overlap", "largest_directory_fraction", "diff_valid",
    "source_match_fraction", "source_checked_fraction", "source_mismatch_fraction",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path):
    csv.field_size_limit(5_000_000)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    ids = [r["instance_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate instance IDs in {path}")
    return rows


def tests_report(text):
    if len(text) > 2_000_000:
        raise ValueError("Oversized test report")
    try:
        report = ast.literal_eval(text)
    except (ValueError, SyntaxError, RecursionError) as error:
        raise ValueError("Invalid literal test report") from error
    if not isinstance(report, dict):
        raise ValueError("Test report must be a dictionary")
    passed = total = 0
    for group in ["FAIL_TO_PASS", "PASS_TO_PASS"]:
        data = report.get(group)
        if not isinstance(data, dict):
            raise ValueError(f"Missing test group: {group}")
        for status in ["success", "failure"]:
            values = data.get(status)
            if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                raise ValueError("Test names must be string lists")
            total += len(values)
            if status == "success":
                passed += len(values)
    return {"passed": passed, "total": total, "fraction": passed / total if total else 0.0}


def predictions(path, allowed):
    data = json.loads(path.read_text())
    result = {}
    for identifier, entry in data.items():
        label = entry.get("label")
        if label not in allowed:
            raise ValueError(f"Unknown label {label!r} at {identifier}")
        result[identifier] = allowed[label]
    return result


def safe_ratio(a, b):
    return a / b if b else None


def metrics(truth, decisions, fractions=None, specificity=None):
    if len(truth) != len(decisions) or not truth:
        raise ValueError("Metrics require nonempty equally sized vectors")
    if any(v not in (0, 1) for v in list(truth) + list(decisions)):
        raise ValueError("Binary labels required")
    counts = Counter(zip(truth, decisions))
    correct_accepted, correct_bounced = counts[0, 0], counts[0, 1]
    incorrect_accepted, incorrect_bounced = counts[1, 0], counts[1, 1]
    f1 = []
    for label in [0, 1]:
        tp = counts[label, label]
        denominator = 2 * tp + counts[label, 1 - label] + counts[1 - label, label]
        f1.append(2 * tp / denominator if denominator else 0.0)
    accepted = correct_accepted + incorrect_accepted
    output = {
        "n": len(truth), "correct_accepted": correct_accepted, "correct_bounced": correct_bounced,
        "incorrect_accepted": incorrect_accepted, "incorrect_bounced": incorrect_bounced,
        "macro_f1": sum(f1) / 2,
        "coverage": accepted / len(truth),
        "accepted_error": safe_ratio(incorrect_accepted, accepted),
        "incorrect_acceptance": safe_ratio(incorrect_accepted, incorrect_accepted + incorrect_bounced),
        "false_bounce": safe_ratio(correct_bounced, correct_accepted + correct_bounced),
        "bounce_recall": safe_ratio(incorrect_bounced, incorrect_accepted + incorrect_bounced),
    }
    if fractions is not None:
        output["o_score"] = sum((-1) ** (int(b) + int(y)) * f for b, y, f in zip(decisions, truth, fractions)) / len(truth)
    if specificity is not None:
        output["i_score"] = (2 / 3) * sum((-1) ** (1 - int(b)) * (s - 1.5) for b, s in zip(decisions, specificity)) / len(truth)
    return output


def safe_path(value):
    if value == "/dev/null":
        return value
    if "\x00" in value or "\\" in value or value.startswith('"'):
        raise ValueError("Unsupported or unsafe patch path")
    if value.startswith(("a/", "b/")):
        value = value[2:]
    path = PurePosixPath(value)
    if path.is_absolute() or not value or not path.parts or ".." in path.parts or ":" in path.parts[0]:
        raise ValueError("Unsafe patch path")
    return str(path)


def parse_diff(text):
    """Read unified hunks; flag unsupported metadata instead of guessing."""
    files, current, hunk = [], None, None
    errors = []
    for line in text.splitlines():
        if line.startswith("diff --git "):
            current = {"old": None, "new": None, "hunks": [], "added": 0, "removed": 0}
            files.append(current)
            hunk = None
        elif line.startswith("--- "):
            if current is None:
                current = {"old": None, "new": None, "hunks": [], "added": 0, "removed": 0}
                files.append(current)
            try:
                current["old"] = safe_path(line[4:].split("\t", 1)[0])
            except ValueError as error:
                errors.append(str(error))
            hunk = None
        elif line.startswith("+++ ") and current is not None:
            try:
                current["new"] = safe_path(line[4:].split("\t", 1)[0])
            except ValueError as error:
                errors.append(str(error))
        elif line.startswith("@@") and current is not None:
            match = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if not match:
                errors.append("Invalid hunk header")
                hunk = None
                continue
            old, oldn, new, newn = match.groups()
            hunk = {"old_start": int(old), "old_count": int(oldn or 1), "new_count": int(newn or 1), "old_lines": [], "new_seen": 0}
            current["hunks"].append(hunk)
        elif hunk is not None and line.startswith((" ", "+", "-")):
            if line[0] != "+":
                hunk["old_lines"].append(line[1:])
            if line[0] != "-":
                hunk["new_seen"] += 1
            if line[0] == "+":
                current["added"] += 1
            elif line[0] == "-":
                current["removed"] += 1
        elif line.startswith(("GIT binary patch", "Binary files ", "rename from ", "rename to ")):
            errors.append("Unsupported binary or rename metadata")
    if not files:
        errors.append("No file diffs")
    for file in files:
        if file["old"] is None or file["new"] is None:
            errors.append("Missing file header")
        if not file["hunks"]:
            errors.append("No text hunks")
        for h in file["hunks"]:
            if len(h["old_lines"]) != h["old_count"] or h["new_seen"] != h["new_count"]:
                errors.append("Hunk line count mismatch")
    return files, sorted(set(errors))


def cache_key(repo, commit, file):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Invalid pinned repository source")
    safe_path(file)
    return digest(f"{repo}:{commit}:{file}".encode())


def is_test(file):
    return any(p in {"test", "tests", "testing"} or p.startswith("test_") or p.endswith("_test.py") for p in PurePosixPath(file).parts)


def source_matches(file, content):
    lines = content.splitlines()
    matches = 0
    for hunk in file["hunks"]:
        start = max(0, hunk["old_start"] - 1)
        old = hunk["old_lines"]
        if lines[start:start + len(old)] == old:
            matches += 1
    return matches, len(file["hunks"])


def features(row, cache):
    files, errors = parse_diff(row["patch"])
    changed = sum(f["added"] + f["removed"] for f in files)
    test_lines = sum(f["added"] + f["removed"] for f in files if is_test(f["new"] or f["old"] or ""))
    paths = [f["new"] for f in files if f["new"] and f["new"] != "/dev/null"]
    groups = Counter(p.split("/")[0] for p in paths)
    identifier = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
    stop = {"the", "and", "for", "with", "this", "that", "not", "from", "return", "none", "true", "false", "self", "def", "class", "import"}
    issue = {x.lower() for x in identifier.findall(row["problem_statement"])} - stop
    patch = {x.lower() for x in identifier.findall(row["patch"])} - stop
    overlap = len(issue & patch) / len(patch) if patch else 0.0
    expected = sum(len(f["hunks"]) for f in files if f["old"] and f["old"] != "/dev/null")
    matched = checked = 0
    checks = []
    for file in files:
        if not file["old"] or file["old"] == "/dev/null":
            checks.append({"path": file["new"], "status": "new_or_unparsed_file"})
            continue
        key = cache_key(row["repo"], row["base_commit"], file["old"])
        metadata = cache / f"{key}.json"
        info = json.loads(metadata.read_text()) if metadata.exists() else {"status": "not_fetched"}
        if info["status"] == "ok":
            data = (cache / f"{key}.txt").read_bytes()
            if digest(data) != info["sha256"]:
                raise ValueError("Cached pre-fix source hash mismatch")
            a, b = source_matches(file, data.decode("utf-8"))
            matched += a
            checked += b
            checks.append({"path": file["old"], "status": "matched" if a == b else "mismatch", "matched_hunks": a, "total_hunks": b})
        else:
            checks.append({"path": file["old"], "status": info["status"]})
    vector = [
        math.log1p(changed), math.log1p(len(files)), math.log1p(sum(len(f["hunks"]) for f in files)),
        test_lines / changed if changed else 0.0, overlap,
        max(groups.values(), default=0) / len(paths) if paths else 0.0, float(not errors),
        matched / checked if checked else 0.0, checked / expected if expected else 0.0,
        (checked - matched) / checked if checked else 0.0,
    ]
    return dict(zip(FEATURES, vector)), {"files": paths, "changed_lines": changed, "diff_errors": errors, "source_checks": checks}


def repo_split(rows):
    repos = sorted({r["repo"] for r in rows}, key=lambda p: digest(("BouncerBenchLite-v1-repo-split-2026-11-28:" + p).encode()))
    first, second = len(repos) // 2, max(1, len(repos) // 5)
    mapping = {r: "train" if i < first else "development" if i < first + second else "test" for i, r in enumerate(repos)}
    return {r["instance_id"]: mapping[r["repo"]] for r in rows}, mapping


def task_split(rows):
    output = {}
    for row in rows:
        number = int(digest(("BouncerBenchLite-v1-task-split-2026-11-28:" + row["instance_id"]).encode())[:16], 16) / 16**16
        output[row["instance_id"]] = "train" if number < 0.6 else "development" if number < 0.8 else "test"
    return output


def fit_logistic(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1.0
    z = np.column_stack([np.ones(len(x)), (x - mean) / scale])
    weight = np.zeros(z.shape[1])
    for _ in range(2000):
        score = 1 / (1 + np.exp(-np.clip(z @ weight, -35, 35)))
        penalty = weight.copy()
        penalty[0] = 0
        gradient = (z.T @ (score - y) + penalty) / len(x)
        weight -= 0.05 * gradient
    return {"mean": mean.tolist(), "scale": scale.tolist(), "weights": weight.tolist()}


def infer(model, x):
    z = (np.asarray(x, dtype=float) - model["mean"]) / model["scale"]
    score = np.column_stack([np.ones(len(z)), z]) @ model["weights"]
    return (1 / (1 + np.exp(-np.clip(score, -35, 35)))).tolist()


def choose_threshold(scores, truth):
    candidates = sorted(set(scores) | {0.0})
    feasible = []
    for threshold in candidates:
        m = metrics(truth, [int(v >= threshold) for v in scores])
        if m["incorrect_acceptance"] is not None and m["incorrect_acceptance"] <= 0.4:
            feasible.append((m["correct_accepted"], -m["incorrect_accepted"], threshold))
    if not feasible:
        raise ValueError("No feasible development threshold")
    return max(feasible)[2]
