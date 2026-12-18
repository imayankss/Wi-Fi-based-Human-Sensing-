"""Fetch the exact inputs, with restartable chunks on large releases."""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def verified(path, spec):
    if not path.is_file() or path.stat().st_size != spec["size"]:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == spec["sha256"]


def download(item):
    name, spec = item
    path = Path("data") / name
    path.parent.mkdir(exist_ok=True, parents=True)
    if not verified(path, spec):
        tmp = path.with_suffix(".part")
        url = spec.get("url", LOCK["base"] + name)
        size = spec["size"]
        with tmp.open("ab") as out:
            while out.tell() < size:
                start = out.tell()
                end = min(size, start + 20_000_000) - 1
                range_option = (
                    ["--range", f"{start}-{end}"] if end + 1 < size or start else []
                )
                chunk = subprocess.check_output(
                    [
                        "curl",
                        "-fsSL",
                        "--retry",
                        "4",
                        "--retry-all-errors",
                        *range_option,
                        url,
                    ]
                )
                if len(chunk) != end + 1 - start:
                    raise RuntimeError(f"Unexpected download size for {name}")
                out.write(chunk)
        if not verified(tmp, spec):
            tmp.unlink()
            raise ValueError(f"Checksum failed for {name}")
        tmp.replace(path)
    print("Verified", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pose-only", action="store_true")
    args = parser.parse_args()
    LOCK = json.loads(Path("data.lock.json").read_text())
    with ThreadPoolExecutor(4) as pool:
        list(
            pool.map(
                download,
                [
                    (name, d)
                    for name, d in LOCK["files"].items()
                    if not args.pose_only or name != "wire.zip"
                ],
            )
        )
