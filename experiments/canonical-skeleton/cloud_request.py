"""Validate explicit, one-commit, no-billing-risk canonical-skeleton run requests."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUEST = HERE / "run-request.json"
RELATIVE_REQUEST = "experiments/canonical-skeleton/run-request.json"
RUNS = HERE / "results" / "cloud" / "runs"
BRANCH = "experiment/canonical-skeleton-local-v1"
IDENTITIES = "abcdefghijklmnopqrstuvwxyz0123456789"
IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
KEYS = {"schema", "state", "kind", "id", "source_commit", "seed",
        "target", "max_evals", "max_changes", "resume_from"}


def valid_id(value: object) -> bool:
    return isinstance(value, str) and IDENTIFIER.fullmatch(value) is not None


def parse_request(path: Path = REQUEST) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("request must be schema 1 object")
    if data == {"schema": 1, "state": "idle"}:
        return data
    if set(data) != KEYS or data.get("state") != "requested":
        raise ValueError("only exact requested schema or inert idle request permitted")
    if data["kind"] not in ("smoke", "optimize"):
        raise ValueError("kind must be smoke or optimize")
    if not valid_id(data["id"]):
        raise ValueError("invalid request id")
    if not isinstance(data["source_commit"], str) or not COMMIT.fullmatch(data["source_commit"]):
        raise ValueError("source_commit must be full lower-case SHA")
    if type(data["seed"]) is not int or not 0 <= data["seed"] <= 2147483647:
        raise ValueError("invalid deterministic seed")
    if data["target"] is not None and (not isinstance(data["target"], str)
                                       or len(data["target"]) != 1 or data["target"] not in IDENTITIES):
        raise ValueError("target must be one known identity or null")
    if data["resume_from"] is not None and not valid_id(data["resume_from"]):
        raise ValueError("invalid prior candidate id")
    if data["resume_from"] == data["id"]:
        raise ValueError("request cannot resume its own result")
    if type(data["max_evals"]) is not int or type(data["max_changes"]) is not int:
        raise ValueError("bounded work controls must be integers")
    if data["kind"] == "smoke":
        if (data["max_evals"], data["max_changes"], data["target"], data["resume_from"]) != (0, 0, None, None):
            raise ValueError("smoke cannot request optimization or resume")
    elif not (1 <= data["max_evals"] <= 8 and 1 <= data["max_changes"] <= 2
              and data["max_changes"] <= data["max_evals"]):
        raise ValueError("optimization exceeds explicitly capped run limits")
    if data["kind"] == "optimize" and data["target"] is not None and data["target"] in "123":
        raise ValueError("approved baseline digits 1/2/3 are locked")
    return data


def check_commit(data: dict, branch: str) -> None:
    if branch != BRANCH:
        raise ValueError("wrong branch")
    if data["state"] != "requested":
        raise ValueError("idle request cannot start any job")
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], text=True).strip()
    if git("rev-parse", "HEAD^") != data["source_commit"]:
        raise ValueError("request parent does not match exact source_commit")
    changed = git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines()
    if changed != [RELATIVE_REQUEST]:
        raise ValueError("run-request must be sole change in triggering commit")
    if (RUNS / data["id"]).exists():
        raise ValueError("request id already published; no duplicate compute")
    if data["resume_from"] is not None:
        previous = RUNS / data["resume_from"] / "candidate.svg"
        if not previous.is_file():
            raise ValueError("prior candidate SVG not found in exact committed source")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, default=REQUEST)
    parser.add_argument("--check-commit", action="store_true")
    parser.add_argument("--branch", default="")
    args = parser.parse_args(argv)
    try:
        data = parse_request(args.request)
        if args.check_commit:
            check_commit(data, args.branch)
        print(json.dumps({"state": data["state"], "id": data.get("id"),
                          "kind": data.get("kind"), "valid": True}, sort_keys=True))
        return 0
    except (ValueError, KeyError, OSError, json.JSONDecodeError,
            subprocess.CalledProcessError) as exc:
        print(f"cloud-request: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
