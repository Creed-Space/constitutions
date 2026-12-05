#!/usr/bin/env python3
"""Validate the published constitution registry."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
METADATA = TEMPLATES / "metadata.json"
REQUIRED_FRONTMATTER = ("title", "display_title", "author", "description")
REQUIRED_METADATA = (
    "name",
    "category",
    "summary",
    "key_points",
    "severity",
    "tags",
    "version",
    "last_modified",
    "author",
)


def validate_registry() -> list[str]:
    errors: list[str] = []

    try:
        metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{METADATA}: {exc}"]

    constitutions = metadata.get("constitutions")
    if not isinstance(constitutions, dict):
        return ["templates/metadata.json: 'constitutions' must be an object"]

    template_files = sorted(TEMPLATES.rglob("*.md"))
    published_paths = {path.relative_to(TEMPLATES).as_posix() for path in template_files}
    metadata_paths = set(constitutions)

    missing_metadata = sorted(published_paths - metadata_paths)
    missing_templates = sorted(metadata_paths - published_paths)
    if missing_metadata:
        errors.append(f"templates missing from metadata.json: {missing_metadata}")
    if missing_templates:
        errors.append(f"metadata entries missing template files: {missing_templates}")
    if metadata.get("total_constitutions") != len(constitutions):
        errors.append(
            "templates/metadata.json: 'total_constitutions' does not match registry size"
        )

    for relative_path, entry in constitutions.items():
        if not isinstance(entry, dict):
            errors.append(f"metadata entry {relative_path!r} must be an object")
            continue
        missing = [key for key in REQUIRED_METADATA if key not in entry]
        if missing:
            errors.append(f"metadata entry {relative_path!r} missing fields: {missing}")

    for template_path in template_files:
        relative_path = template_path.relative_to(ROOT)
        try:
            text = template_path.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{relative_path}: {exc}")
            continue
        match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", text, re.DOTALL)
        if not match:
            errors.append(f"{relative_path}: missing leading YAML frontmatter")
            continue
        frontmatter = match.group(1)
        missing = [
            key
            for key in REQUIRED_FRONTMATTER
            if not re.search(rf"(?m)^{re.escape(key)}\s*:\s*\S+", frontmatter)
        ]
        if missing:
            errors.append(f"{relative_path}: missing frontmatter fields: {missing}")

    return errors


def main() -> int:
    errors = validate_registry()
    if errors:
        print("Constitution registry validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Constitution registry valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
