"""Run the frozen replay and static-evidence extension on released rows."""

import csv
import json
import platform
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

from bouncer import (
    FEATURES, INPUT_LABELS, OUTPUT_LABELS, choose_threshold, digest, features,
    fit_logistic, infer, metrics, predictions, read_csv, repo_split, task_split, tests_report,
)

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "source/BouncerBench"
OUT = ROOT / "results"
MODELS = ["claude-3.7-sonnet", "gpt-4.1", "gemma3_27b-it-q8_0", "o4-mini", "qwen3_32b-q8_0", "codex"]
PAPER_OUTPUT = {
    "claude-3.7-sonnet": [0.347, -0.100, 7.9, 2.5], "gpt-4.1": [0.356, -0.076, 8.6, 1.7],
    "gemma3_27b-it-q8_0": [0.301, -0.119, 3.2, 1.7], "o4-mini": [0.612, 0.203, 46.2, 13.1],
    "qwen3_32b-q8_0": [0.405, -0.033, 15.3, 6.3], "codex": [0.690, 0.320, 61.0, 16.9],
}
PAPER_INPUT = {
    "claude-3.7-sonnet": [0.422, 0.209, 4.0, 0.6], "gpt-4.1": [0.500, 0.233, 12.9, 2.0],
    "gemma3_27b-it-q8_0": [0.399, 0.198, 1.7, 0.3], "o4-mini": [0.592, 0.271, 26.8, 5.4],
    "qwen3_32b-q8_0": [0.466, 0.232, 8.8, 1.3], "codex": [0.561, 0.258, 21.5, 4.0],
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def compare_paper(measured, expected, score):
    values = [measured["macro_f1"], measured[score], 100 * measured["bounce_recall"], 100 * measured["false_bounce"]]
    limits = [0.00050001, 0.00050001, 0.050001, 0.050001]
    return {"paper": expected, "recomputed": values, "matches_reported_rounding": all(abs(a - b) <= limit for a, b, limit in zip(values, expected, limits))}


def frozen_inputs(rows):
    protocol_hash = digest((ROOT / "PROTOCOL.md").read_bytes())
    expected = (OUT / "protocol.sha256").read_text().split()[0]
    if protocol_hash != expected:
        raise ValueError("Frozen protocol changed")
    repo_membership, repositories = repo_split(rows)
    task_membership = task_split(rows)
    manifest = {
        "protocol_sha256": protocol_hash,
        "upstream_commit": "94c157d7ed871852114061a064f216af67af4b7a",
        "python": sys.version, "platform": platform.platform(), "numpy": np.__version__,
        "repository_split": repositories,
        "membership": {r["instance_id"]: {"repository": repo_membership[r["instance_id"]], "task": task_membership[r["instance_id"]]} for r in rows},
        "sources": {},
    }
    paths = [ROOT / "source/bouncerbench-paper.pdf", UPSTREAM / "dataset/bouncer_bench_lite.csv", UPSTREAM / "dataset/random_sample_bouncer.csv", UPSTREAM / "dataset/input_bouncer.csv"]
    paths += [UPSTREAM / "outputs" / f"{kind}_bouncer_{model}.json" for kind in ["input", "output"] for model in MODELS]
    paths += [UPSTREAM / p for p in ["README.md", "process_results.py", "1_create_input_dataset.ipynb", "2_create_output_dataset.ipynb", "3_create_bouncerbench_lite.ipynb", "construct_sankey.py"]]
    for path in paths:
        manifest["sources"][str(path.relative_to(ROOT))] = {"sha256": digest(path.read_bytes()), "bytes": path.stat().st_size}
    prior = OUT / "input-manifest.json"
    if prior.exists():
        old = json.loads(prior.read_text())
        for key in ["protocol_sha256", "repository_split", "membership", "sources"]:
            if old[key] != manifest[key]:
                raise ValueError(f"Frozen input manifest changed: {key}")
    else:
        write_json(prior, manifest)
    return repo_membership, task_membership


def replay(input_rows, output_rows, reports):
    result = {"input": {}, "output": {}}
    for kind, data, allowed in [("input", input_rows, INPUT_LABELS), ("output", output_rows, OUTPUT_LABELS)]:
        identifiers = [r["instance_id"] for r in data]
        specificity = [int(float(r["underspecified"])) for r in data] if kind == "input" else None
        truth = [int(v >= 2) for v in specificity] if kind == "input" else [int(reports[i]["fraction"] < 1) for i in identifiers]
        fractions = [reports[i]["fraction"] for i in identifiers] if kind == "output" else None
        for model in MODELS:
            pred = predictions(UPSTREAM / "outputs" / f"{kind}_bouncer_{model}.json", allowed)
            if set(pred) != set(identifiers):
                raise ValueError(f"Saved {kind} model coverage differs: {model}")
            m = metrics(truth, [pred[i] for i in identifiers], fractions, specificity)
            paper = PAPER_INPUT if kind == "input" else PAPER_OUTPUT
            m["comparison"] = compare_paper(m, paper[model], "i_score" if kind == "input" else "o_score")
            result[kind][model] = m
    return result


def paired_bootstrap(truth, full, length):
    random = np.random.default_rng(864)
    truth, full, length = np.array(truth), np.array(full), np.array(length)
    differences = []
    for _ in range(2000):
        sampled = random.integers(0, len(truth), size=len(truth))
        y = truth[sampled]
        a, b = full[sampled], length[sampled]
        if not np.any(y == 0) or not np.any(y == 1):
            continue
        differences.append([
            float(np.mean(a[y == 0] == 0) - np.mean(b[y == 0] == 0)),
            float(np.mean(a[y == 1] == 0) - np.mean(b[y == 1] == 0)),
        ])
    interval = np.quantile(differences, [0.025, 0.975], axis=0).T.tolist()
    return {"samples": len(differences), "retained_correct_rate_difference_95ci": interval[0], "incorrect_acceptance_rate_difference_95ci": interval[1], "scope": "paired task bootstrap conditional on held-out tasks; not a cross-repository population guarantee"}


def extension(rows, feature_rows, membership, output_pred, split_name):
    parts = {p: [i for i, row in enumerate(rows) if membership[row["instance_id"]] == p] for p in ["train", "development", "test"]}
    truth = [int(r["fraction"] < 1) for r in feature_rows]
    fractions = [r["fraction"] for r in feature_rows]
    o4 = output_pred["o4-mini"]
    decisions = {
        "accept_all": [0] * len(rows), "bounce_all": [1] * len(rows),
        "saved_o4_mini": [o4[r["instance_id"]] for r in rows],
        "saved_codex": [output_pred["codex"][r["instance_id"]] for r in rows],
    }
    specifications = {
        "length_only": ["log_changed_lines"],
        "static_without_source": FEATURES[:7],
        "static_full": FEATURES,
        "o4_plus_static": FEATURES + ["o4_bounce"],
    }
    fitted = {}
    for name, columns in specifications.items():
        x = [[r[c] if c != "o4_bounce" else o4[r["instance_id"]] for c in columns] for r in feature_rows]
        trained = fit_logistic([x[i] for i in parts["train"]], [truth[i] for i in parts["train"]])
        scores = infer(trained, x)
        threshold = choose_threshold([scores[i] for i in parts["development"]], [truth[i] for i in parts["development"]])
        fitted[name] = {"columns": columns, "model": trained, "threshold": threshold}
        decisions[name] = [int(v >= threshold) for v in scores]
        for i, value in enumerate(scores):
            feature_rows[i].setdefault("scores", {}).setdefault(split_name, {})[name] = value
    evaluations = {}
    for part, indices in parts.items():
        evaluations[part] = {}
        for name, decision in decisions.items():
            evaluations[part][name] = metrics([truth[i] for i in indices], [decision[i] for i in indices], [fractions[i] for i in indices])
    by_repo = {}
    for repo in sorted({rows[i]["repo"] for i in parts["test"]}):
        indices = [i for i in parts["test"] if rows[i]["repo"] == repo]
        by_repo[repo] = {name: metrics([truth[i] for i in indices], [values[i] for i in indices], [fractions[i] for i in indices]) for name, values in decisions.items()}
    index = parts["test"]
    interval = paired_bootstrap([truth[i] for i in index], [decisions["static_full"][i] for i in index], [decisions["length_only"][i] for i in index])
    for i, row in enumerate(feature_rows):
        row.setdefault("decisions", {})[split_name] = {name: values[i] for name, values in decisions.items()}
    return {"counts": {p: len(v) for p, v in parts.items()}, "models": fitted, "metrics": evaluations, "test_by_repository": by_repo, "bootstrap": interval}, decisions


def main():
    OUT.mkdir(exist_ok=True)
    rows = sorted(read_csv(UPSTREAM / "dataset/bouncer_bench_lite.csv"), key=lambda r: r["instance_id"])
    repo_membership, task_membership = frozen_inputs(rows)
    output_rows = sorted(read_csv(UPSTREAM / "dataset/random_sample_bouncer.csv"), key=lambda r: r["instance_id"])
    if [(r["instance_id"], r["patch"]) for r in rows] != [(r["instance_id"], r["patch"]) for r in output_rows]:
        raise ValueError("Lite output patches differ from released output sample")
    reports = {r["instance_id"]: tests_report(r["tests_status"]) for r in rows}
    if any(r["total"] == 0 for r in reports.values()):
        raise ValueError("Zero-test rows need explicit extension exclusion")
    baseline = replay(read_csv(UPSTREAM / "dataset/input_bouncer.csv"), output_rows, reports)
    output_pred = {m: predictions(UPSTREAM / "outputs" / f"output_bouncer_{m}.json", OUTPUT_LABELS) for m in MODELS}
    input_pred = predictions(UPSTREAM / "outputs/input_bouncer_o4-mini.json", INPUT_LABELS)
    input_bounced = [r for r in rows if input_pred[r["instance_id"]]]
    remaining = [r for r in rows if not input_pred[r["instance_id"]]]
    baseline["lite_flow"] = {
        "total": len(rows), "input_bounced_clear": sum(float(r["input_quality"]) < 2 for r in input_bounced),
        "input_bounced_vague": sum(float(r["input_quality"]) >= 2 for r in input_bounced),
        "after_input": metrics([int(reports[r["instance_id"]]["fraction"] < 1) for r in remaining], [output_pred["codex"][r["instance_id"]] for r in remaining], [reports[r["instance_id"]]["fraction"] for r in remaining]),
    }
    write_json(OUT / "baseline-replay.json", baseline)
    feature_rows = []
    for row in rows:
        start = time.perf_counter()
        value, audit = features({k: row[k] for k in ["instance_id", "repo", "base_commit", "problem_statement", "patch"]}, ROOT / "source/cache")
        elapsed = (time.perf_counter() - start) * 1000
        feature_rows.append({"instance_id": row["instance_id"], "repo": row["repo"], "base_commit": row["base_commit"], "patch_sha256": digest(row["patch"].encode()), **value, **reports[row["instance_id"]], "inspection_ms": elapsed, "audit": audit})
    primary, primary_decisions = extension(rows, feature_rows, repo_membership, output_pred, "repository")
    sensitivity, _ = extension(rows, feature_rows, task_membership, output_pred, "task")
    for row in feature_rows:
        identifier = row["instance_id"]
        row["repository_split"] = repo_membership[identifier]
        row["task_split"] = task_membership[identifier]
    results = {"primary_repository_split": primary, "sensitivity_task_split": sensitivity,
               "static_inspection_ms": {"median": float(np.median([r["inspection_ms"] for r in feature_rows])), "p95": float(np.quantile([r["inspection_ms"] for r in feature_rows], 0.95)), "includes": "cached file reads, static parsing and features; excludes network, model inference and test execution"},
               "source_check_status": dict(Counter(c["status"] for r in feature_rows for c in r["audit"]["source_checks"])),
               "invalid_diffs": sum(not r["diff_valid"] for r in feature_rows),
               "resolved_label_disagreements": sum((r["resolved"] == "True") != (reports[r["instance_id"]]["fraction"] == 1) for r in rows)}
    write_json(OUT / "extension-results.json", results)
    write_json(OUT / "per-example.json", feature_rows)
    columns = ["instance_id", "repo", "base_commit", "patch_sha256", "repository_split", "task_split", "passed", "total", "fraction"] + FEATURES
    with (OUT / "per-example.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns + [f"{split}_{name}" for split in ["repository", "task"] for name in primary_decisions])
        writer.writeheader()
        for row in feature_rows:
            value = {c: row[c] for c in columns}
            for split in ["repository", "task"]:
                value.update({f"{split}_{name}": decision for name, decision in row["decisions"][split].items()})
            writer.writerow(value)
    print(json.dumps({"rows": len(rows), "split": primary["counts"], "test": {k: v for k, v in primary["metrics"]["test"].items() if k in ["length_only", "static_full", "o4_plus_static"]}}, indent=2))


if __name__ == "__main__":
    main()
