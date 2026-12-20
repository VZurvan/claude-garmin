"""Checks that a pull request follows the versioning rules (SemVer).

Used by .github/workflows/pr-check.yml, can also be run locally:

    python scripts/check_version.py --base origin/main --title "feat(server): add sleep tool"

Rules (see .claude/rules/commits.md):
- The PR title is a Conventional Commit: <type>(<scope>)!: <subject>
- feat -> minor, fix/refactor/perf -> patch, "!" or BREAKING CHANGE -> major:
  manifest.json and pyproject.toml must carry exactly the next version.
- docs/test/build/ci/chore need no new version.
- Whenever the version changes, both files agree, the version goes up and
  CHANGELOG.md has a section "## [X.Y.Z]" for it.

Only the standard library is used, no network.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TYPES = ("feat", "fix", "refactor", "perf", "test", "docs", "build", "ci", "chore")
TITLE_RE = re.compile(r"^(?P<type>[a-z]+)(\([a-z0-9_./-]+\))?(?P<bang>!)?: \S.*$")
LEVEL_BY_TYPE = {"feat": "minor", "fix": "patch", "refactor": "patch", "perf": "patch"}
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse_version(text: str) -> tuple[int, int, int]:
    m = VERSION_RE.match(text.strip())
    if not m:
        raise ValueError(f"'{text}' ist keine Version der Form X.Y.Z")
    return int(m[1]), int(m[2]), int(m[3])


def bump(version: str, level: str) -> str:
    major, minor, patch = parse_version(version)
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def required_level(title: str, body: str = "") -> str | None:
    """Returns 'major', 'minor', 'patch' or None; raises ValueError on a bad title."""
    m = TITLE_RE.match(title.strip())
    if not m or m["type"] not in TYPES:
        raise ValueError(
            f"PR-Titel '{title}' ist kein Conventional Commit. "
            f"Beispiel: 'feat(server): add sleep tool'. Erlaubte Typen: {', '.join(TYPES)}"
        )
    if m["bang"] or "BREAKING CHANGE" in body:
        return "major"
    return LEVEL_BY_TYPE.get(m["type"])


def manifest_version(text: str) -> str:
    return json.loads(text)["version"]


def pyproject_version(text: str) -> str:
    m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    if not m:
        raise ValueError("pyproject.toml hat keine Zeile version = \"...\"")
    return m[1]


def check(title: str, body: str, base_version: str, manifest: str, pyproject: str,
          changelog: str) -> list[str]:
    """Returns a list of problems (empty = all good)."""
    problems: list[str] = []
    try:
        level = required_level(title, body)
    except ValueError as exc:
        return [str(exc)]

    if manifest != pyproject:
        problems.append(
            f"manifest.json ({manifest}) und pyproject.toml ({pyproject}) haben verschiedene Versionen."
        )

    if level:
        expected = bump(base_version, level)
        if manifest != expected:
            problems.append(
                f"Dieser PR ist Stufe '{level}': die Version muss von {base_version} auf "
                f"{expected} steigen (manifest.json und pyproject.toml), steht aber auf {manifest}."
            )
    elif manifest != base_version and parse_version(manifest) <= parse_version(base_version):
        problems.append(f"Die Version darf nicht sinken oder gleich bleiben ({base_version} -> {manifest}).")

    if manifest != base_version and f"## [{manifest}]" not in changelog:
        problems.append(f"CHANGELOG.md braucht einen Abschnitt '## [{manifest}] – JJJJ-MM-TT'.")
    return problems


def _git_show(ref: str, path: str) -> str:
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, help="Git-Ref des Ziel-Branches, z. B. origin/main")
    parser.add_argument("--title", required=True, help="Titel des Pull Requests")
    parser.add_argument("--body", default="", help="Beschreibung des Pull Requests")
    args = parser.parse_args()

    read = lambda name: (ROOT / name).read_text(encoding="utf-8")  # noqa: E731
    base_version = manifest_version(_git_show(args.base, "manifest.json"))
    manifest = manifest_version(read("manifest.json"))
    problems = check(args.title, args.body, base_version, manifest,
                     pyproject_version(read("pyproject.toml")), read("CHANGELOG.md"))
    if problems:
        for p in problems:
            print(f"::error::{p}")
        return 1
    print(f"Version ok: {base_version} -> {manifest} ('{args.title}')")
    return 0


if __name__ == "__main__":
    sys.exit(main())
