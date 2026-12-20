"""Checks the versioning rules (SemVer) for garmin-connect-mcp.

Branch flow: main <- merge develop <- new features. Features and fixes are
committed to develop; only the release pull request develop -> main exists.

Used by the GitHub Actions in .github/workflows/, can also be run locally:

    # every commit on develop since the last release is a Conventional Commit
    python scripts/check_version.py --base origin/main --lint

    # release pull request develop -> main: version raised to the right level
    python scripts/check_version.py --base origin/main --title "chore(release): v1.3.0" --commits

Rules (see .claude/rules/commits.md):
- Commit messages and PR titles are Conventional Commits: <type>(<scope>)!: <subject>
- The highest change since the base decides the new version:
  feat -> minor, fix/refactor/perf -> patch, "!" or BREAKING CHANGE -> major;
  docs/test/build/ci/chore need no new version.
- manifest.json and pyproject.toml agree, the version never goes down and
  CHANGELOG.md has a section "## [X.Y.Z]" for a new version.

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
RANK = {None: 0, "patch": 1, "minor": 2, "major": 3}
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
# Merge commits are made by git or GitHub, not written by hand (including the
# temporary "Merge <sha> into <sha>" commit that Actions checks out for a PR).
MERGE_RE = re.compile(r"^(Merge |Revert \")")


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
            f"'{title}' ist kein Conventional Commit. "
            f"Beispiel: 'feat(server): add sleep tool'. Erlaubte Typen: {', '.join(TYPES)}"
        )
    if m["bang"] or "BREAKING CHANGE" in body:
        return "major"
    return LEVEL_BY_TYPE.get(m["type"])


def highest_level(messages: list[str]) -> tuple[str | None, list[str]]:
    """Highest level over full commit messages (subject + body); merge commits are skipped.

    Returns (level, problems) where problems lists commits that are no Conventional Commit.
    """
    level: str | None = None
    problems: list[str] = []
    for message in messages:
        subject, _, body = message.strip().partition("\n")
        if not subject or MERGE_RE.match(subject):
            continue
        try:
            found = required_level(subject, body)
        except ValueError as exc:
            problems.append(f"Commit {exc}")
            continue
        if RANK[found] > RANK[level]:
            level = found
    return level, problems


def manifest_version(text: str) -> str:
    return json.loads(text)["version"]


def pyproject_version(text: str) -> str:
    m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    if not m:
        raise ValueError("pyproject.toml hat keine Zeile version = \"...\"")
    return m[1]


def check(title: str, body: str, base_version: str, manifest: str, pyproject: str,
          changelog: str, commits: list[str] | None = None) -> list[str]:
    """Returns a list of problems (empty = all good).

    With commits, the highest level of the title and all commits decides.
    """
    problems: list[str] = []
    try:
        level = required_level(title, body)
    except ValueError as exc:
        return [f"PR-Titel {exc}"]
    if commits is not None:
        commit_level, commit_problems = highest_level(commits)
        problems += commit_problems
        if RANK[commit_level] > RANK[level]:
            level = commit_level

    if manifest != pyproject:
        problems.append(
            f"manifest.json ({manifest}) und pyproject.toml ({pyproject}) haben verschiedene Versionen."
        )

    if level:
        expected = bump(base_version, level)
        if manifest != expected:
            problems.append(
                f"Die Änderungen sind Stufe '{level}': die Version muss von {base_version} auf "
                f"{expected} steigen (manifest.json und pyproject.toml), steht aber auf {manifest}."
            )
    elif manifest != base_version and parse_version(manifest) <= parse_version(base_version):
        problems.append(f"Die Version darf nicht sinken ({base_version} -> {manifest}).")

    if manifest != base_version and f"## [{manifest}]" not in changelog:
        problems.append(f"CHANGELOG.md braucht einen Abschnitt '## [{manifest}] – JJJJ-MM-TT'.")
    return problems


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout


def _commit_messages(base: str) -> list[str]:
    log = _git("log", "--format=%B%x00", f"{base}..HEAD")
    return [m for m in log.split("\x00") if m.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, help="Git-Ref zum Vergleich, z. B. origin/main")
    parser.add_argument("--title", help="Titel des Pull Requests")
    parser.add_argument("--body", default="", help="Beschreibung des Pull Requests")
    parser.add_argument("--commits", action="store_true",
                        help="auch alle Commits seit --base für die Stufe auswerten")
    parser.add_argument("--lint", action="store_true",
                        help="nur prüfen, dass alle Commits seit --base Conventional Commits sind")
    args = parser.parse_args()

    if args.lint:
        level, problems = highest_level(_commit_messages(args.base))
        if problems:
            for p in problems:
                print(f"::error::{p}")
            return 1
        print(f"Commits ok, höchste Stufe seit {args.base}: {level or 'keine'}")
        return 0
    if not args.title:
        parser.error("--title oder --lint angeben")

    read = lambda name: (ROOT / name).read_text(encoding="utf-8")  # noqa: E731
    base_version = manifest_version(_git("show", f"{args.base}:manifest.json"))
    manifest = manifest_version(read("manifest.json"))
    commits = _commit_messages(args.base) if args.commits else None
    problems = check(args.title, args.body, base_version, manifest,
                     pyproject_version(read("pyproject.toml")), read("CHANGELOG.md"), commits)
    if problems:
        for p in problems:
            print(f"::error::{p}")
        return 1
    print(f"Version ok: {base_version} -> {manifest} ('{args.title}')")
    return 0


if __name__ == "__main__":
    sys.exit(main())
