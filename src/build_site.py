"""Export only derived study data to the public site directory."""

import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"


def main():
    template = (ROOT / "templates/index.html").read_text()
    editor = (ROOT / "templates/editor.html").read_text()
    css = (SITE / "styles.css").read_text()
    template = template.replace('<link rel="stylesheet" href="styles.css" />', '<style id="ui-local-styles">' + css + '</style>')
    if '<style id="ui-local-styles">' not in template:
        raise ValueError("Stylesheet insertion target is missing")
    template = template.replace("</body>", editor + "\n</body>")
    (SITE / "index.html").write_text(template)
    result = json.loads((ROOT / "results/extension-results.json").read_text())
    replay = json.loads((ROOT / "results/baseline-replay.json").read_text())
    rows = json.loads((ROOT / "results/per-example.json").read_text())
    cases = []
    for row in rows:
        cases.append({
            "id": row["instance_id"], "repo": row["repo"], "base_commit": row["base_commit"],
            "split": row["repository_split"], "task_split": row["task_split"],
            "changed_lines": row["audit"]["changed_lines"], "files": row["audit"]["files"],
            "has_test_edits": row["test_line_fraction"] > 0, "test_line_fraction": row["test_line_fraction"],
            "issue_overlap": row["issue_identifier_overlap"], "diff_valid": bool(row["diff_valid"]),
            "source_match": row["source_match_fraction"], "source_coverage": row["source_checked_fraction"],
            "source_checks": row["audit"]["source_checks"],
            "passed": row["passed"], "total": row["total"], "incorrect": row["fraction"] < 1,
            "scores": row["scores"], "decisions": row["decisions"],
            "source_url": f'https://github.com/{row["repo"]}/pull/{row["instance_id"].rsplit("-", 1)[1]}',
        })
    data = {"extension": result, "replay": replay, "cases": cases}
    (SITE / "assets/study.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    downloads = SITE / "downloads"
    downloads.mkdir(exist_ok=True)
    for name in ["held-out-outcomes.svg", "paper-replay.svg"]:
        shutil.copyfile(ROOT / "figures" / name, SITE / "assets" / name)
    for name in ["held-out-risk-retention.pdf", "held-out-outcomes.pdf", "paper-replay.pdf"]:
        shutil.copyfile(ROOT / "figures" / name, downloads / name)
    for name in ["PROTOCOL.md", "FINDINGS.md", "SOURCE_COVERAGE.md"]:
        if (ROOT / name).exists():
            shutil.copyfile(ROOT / name, downloads / name.lower())
    for name in ["baseline-replay.json", "extension-results.json", "per-example.csv", "independent-validation.json"]:
        shutil.copyfile(ROOT / "results" / name, downloads / name)
    forbidden = ["problem_statement", "golden_patch", "test_patch", "explanation", "reasoning", "tests_status"]
    for case in cases:
        assert not any(key in case for key in forbidden)
    allowed = {"index.html", "styles.css", "app.js", "favicon.svg", "assets", "downloads", "qa"}
    unexpected = [p.name for p in SITE.iterdir() if p.name not in allowed]
    if unexpected:
        raise ValueError(f"Unexpected public-root entries: {unexpected}")
    summary = {"derived_cases": len(cases), "data_bytes": (SITE / "assets/study.json").stat().st_size,
               "excluded": forbidden + ["full patch text", "downloaded source files", "application/SOP claims", "correspondence"],
               "publication": "Derived export only; deployment and browser QA are recorded separately."}
    (ROOT / "results/site-export-review.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
