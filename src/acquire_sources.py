"""Cache pinned pre-fix files as inert text, never apply or run a patch."""

import concurrent.futures
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from bouncer import cache_key, digest, parse_diff, read_csv

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "source/cache"
MAX_BYTES = 1_048_576


def fetch(item):
    repo, commit, file = item
    key = cache_key(repo, commit, file)
    metadata = CACHE / f"{key}.json"
    if metadata.exists():
        return json.loads(metadata.read_text())["status"]
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{quote(file, safe='/')}"
    info = {"repo": repo, "commit": commit, "path": file, "url": url, "max_bytes": MAX_BYTES}
    with tempfile.NamedTemporaryFile(dir=CACHE, suffix=".download") as temporary:
        result = subprocess.run([
            "curl", "-4", "--connect-timeout", "5", "--max-time", "20", "--max-filesize", str(MAX_BYTES),
            "-fLs", url, "-o", temporary.name,
        ], capture_output=True, timeout=25)
        if result.returncode:
            info.update(status="unavailable", curl_exit=result.returncode)
        else:
            data = Path(temporary.name).read_bytes()
            try:
                data.decode("utf-8")
                if len(data) > MAX_BYTES or b"\x00" in data:
                    raise ValueError("Non-text or oversized source")
                (CACHE / f"{key}.txt").write_bytes(data)
                info.update(status="ok", sha256=digest(data), bytes=len(data))
            except (UnicodeDecodeError, ValueError):
                info.update(status="unsupported_content")
    metadata.write_text(json.dumps(info, indent=2) + "\n")
    return info["status"]


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = read_csv(ROOT / "source/BouncerBench/dataset/bouncer_bench_lite.csv")
    sources = set()
    for row in rows:
        files, _ = parse_diff(row["patch"])
        for file in files:
            if file["old"] and file["old"] != "/dev/null":
                sources.add((row["repo"], row["base_commit"], file["old"]))
    print(f"Fetching {len(sources)} pinned text files", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        statuses = Counter(pool.map(fetch, sorted(sources)))
    summary = {"files": len(sources), "status": dict(statuses), "execution": "text downloads only; no patches applied or tests run"}
    (ROOT / "results/source-acquisition.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
