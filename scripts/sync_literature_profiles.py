#!/usr/bin/env python3
"""Generate the digest-only literature profile projection from the canonical catalogue."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "literature-analysis" / "assets" / "literature_profiles.json"
PROJECTION_PATH = REPO_ROOT / "literature-digest" / "assets" / "literature_profiles.json"


def build_projection(catalogue: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": catalogue["schema"],
        "profiles": {
            profile_id: {
                key: value
                for key, value in profile.items()
                if key not in {"rubric_id", "dimensions"}
            }
            for profile_id, profile in catalogue["profiles"].items()
        },
    }


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_projection(canonical_path: Path, projection_path: Path) -> bool:
    try:
        catalogue = read_json(canonical_path)
        current = read_json(projection_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot check literature profile projection: {exc}", file=sys.stderr)
        return False
    return current == build_projection(catalogue)


def write_projection(canonical_path: Path, projection_path: Path) -> None:
    projection = build_projection(read_json(canonical_path))
    projection_path.parent.mkdir(parents=True, exist_ok=True)
    projection_path.write_text(
        json.dumps(projection, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or verify the literature-digest profile projection from "
            "the canonical literature-analysis catalogue."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare semantic JSON equality; exit 0 when current, 1 when drifted, without writing",
    )
    args = parser.parse_args(argv)

    if args.check:
        return 0 if check_projection(CANONICAL_PATH, PROJECTION_PATH) else 1

    write_projection(CANONICAL_PATH, PROJECTION_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
