"""Check published derived artifacts without downloading research inputs."""

import csv
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local = set()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        for key in ["href", "src"]:
            value = attrs.get(key, "")
            if value and not value.startswith(("#", "http:", "https:", "data:", "mailto:")):
                self.local.add(value.split("#")[0].split("?")[0])


def main():
    site = ROOT / "website"
    data = json.loads((site / "assets/study.json").read_text())
    cases = data["cases"]
    assert len(cases) == len({r["id"] for r in cases}) == 642
    assert sum(r["split"] == "test" for r in cases) == 95
    assert sum(r["task_split"] == "test" for r in cases) == 126
    assert sum(not r["incorrect"] for r in cases) == 237
    assert all(set(r).isdisjoint({"patch", "golden_patch", "test_patch", "problem_statement", "explanation", "reasoning", "tests_status"}) for r in cases)
    for kind in ["input", "output"]:
        for row in data["replay"][kind].values():
            assert row["comparison"]["matches_reported_rounding"] is True
    with (site / "downloads/per-example.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["instance_id"] for r in rows} == {r["id"] for r in cases}
    assert hashlib.sha256((ROOT / "PROTOCOL.md").read_bytes()).hexdigest() == (ROOT / "results/protocol.sha256").read_text().split()[0]
    parser = Assets()
    parser.feed((site / "index.html").read_text())
    for value in parser.local:
        assert (site / value).is_file(), value
    for path in site.rglob("*"):
        if not path.is_file() or "qa" in path.relative_to(site).parts or path.suffix in {".woff2", ".pdf", ".png"}:
            continue
        text = path.read_text()
        assert not re.search(r"/(Users|var/folders)/|\b(?:ghp_|xoxb-|AKIA)[A-Za-z0-9]{12,}", text), path
    print("Public artifact checks passed: 642 cases, 12 replay rows, frozen protocol, local assets, excluded raw input fields. Raw research validation is separate.")


if __name__ == "__main__":
    main()
