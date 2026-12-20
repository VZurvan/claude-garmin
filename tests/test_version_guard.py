"""Offline unit tests for scripts/check_version.py (SemVer check for pull requests).

Run with:  python -m pytest tests
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import check_version as cv  # noqa: E402

CHANGELOG = "# Changelog\n\n## [1.3.0] – 2027-01-10\n\n## [1.2.1] – 2027-01-05\n\n## [1.2.0] – 2026-12-20\n"


class BumpTests(unittest.TestCase):
    def test_bump_levels(self):
        self.assertEqual(cv.bump("1.4.2", "major"), "2.0.0")
        self.assertEqual(cv.bump("1.4.2", "minor"), "1.5.0")
        self.assertEqual(cv.bump("1.4.2", "patch"), "1.4.3")

    def test_bad_version(self):
        with self.assertRaises(ValueError):
            cv.parse_version("1.2")


class LevelTests(unittest.TestCase):
    def test_levels_from_title(self):
        self.assertEqual(cv.required_level("feat(server): add sleep tool"), "minor")
        self.assertEqual(cv.required_level("fix: handle empty stress data"), "patch")
        self.assertEqual(cv.required_level("perf(server): fewer garmin calls"), "patch")
        self.assertEqual(cv.required_level("feat(server)!: rename tool"), "major")
        self.assertEqual(cv.required_level("fix: x", "BREAKING CHANGE: param removed"), "major")
        self.assertIsNone(cv.required_level("docs(readme): fix typo"))
        self.assertIsNone(cv.required_level("ci: add pr check"))

    def test_bad_titles(self):
        for title in ("Add sleep tool", "feature: add tool", "feat:no space", "Feat: add tool"):
            with self.assertRaises(ValueError, msg=title):
                cv.required_level(title)


class CheckTests(unittest.TestCase):
    def run_check(self, title, manifest, pyproject=None, base="1.2.0", body=""):
        return cv.check(title, body, base, manifest, pyproject or manifest, CHANGELOG)

    def test_feat_needs_minor_bump(self):
        self.assertEqual(self.run_check("feat: add tool", "1.3.0"), [])
        self.assertTrue(self.run_check("feat: add tool", "1.2.0"))
        self.assertTrue(self.run_check("feat: add tool", "1.2.1"))

    def test_fix_needs_patch_bump(self):
        self.assertEqual(self.run_check("fix: bug", "1.2.1"), [])
        self.assertTrue(self.run_check("fix: bug", "1.2.0"))

    def test_docs_needs_no_bump(self):
        self.assertEqual(self.run_check("docs: typo", "1.2.0"), [])

    def test_release_pr_may_raise_version(self):
        self.assertEqual(self.run_check("chore(release): v1.2.0", "1.2.0", base="1.1.0"), [])
        self.assertTrue(self.run_check("chore(release): back", "1.1.0", base="1.2.0"))

    def test_files_must_agree(self):
        self.assertTrue(self.run_check("fix: bug", "1.2.1", pyproject="1.2.0"))

    def test_changelog_section_required(self):
        problems = self.run_check("feat!: big change", "2.0.0")
        self.assertTrue(any("CHANGELOG" in p for p in problems))

    def test_bad_title_is_reported(self):
        self.assertTrue(self.run_check("Add stuff", "1.2.0"))


class FileParsingTests(unittest.TestCase):
    def test_versions_from_files(self):
        self.assertEqual(cv.manifest_version('{"name": "garmin", "version": "1.2.0"}'), "1.2.0")
        self.assertEqual(cv.pyproject_version('[project]\nname = "x"\nversion = "1.2.0"\n'), "1.2.0")


class CommitLevelTests(unittest.TestCase):
    def test_highest_level_wins(self):
        level, problems = cv.highest_level(["docs: typo", "fix: bug", "feat(server): add tool\n\nwhy", "chore: x"])
        self.assertEqual((level, problems), ("minor", []))

    def test_breaking_change_in_body(self):
        level, _ = cv.highest_level(["fix: x\n\nBREAKING CHANGE: parameter removed"])
        self.assertEqual(level, "major")

    def test_merge_commits_are_skipped(self):
        level, problems = cv.highest_level(["Merge pull request #8 from a/b\n\nfeat: x", "Merge branch 'main' into develop", "Merge 0ea90e11c4f7a26da9ef268ee74add11624c1376 into 599d5e1828dacfb3e673df288fd134bfd57700eb", "docs: y"])
        self.assertEqual((level, problems), (None, []))

    def test_bad_commit_is_reported(self):
        _, problems = cv.highest_level(["Add stuff", "fix: ok"])
        self.assertEqual(len(problems), 1)

    def test_release_pr_uses_commits(self):
        commits = ["feat: add tool", "fix: bug", "chore(release): v1.3.0"]
        self.assertEqual(cv.check("chore(release): v1.3.0", "", "1.2.0", "1.3.0", "1.3.0", CHANGELOG, commits), [])
        self.assertTrue(cv.check("chore(release): v1.2.1", "", "1.2.0", "1.2.1", "1.2.1", CHANGELOG, commits))
        self.assertTrue(cv.check("chore(release): v1.3.0", "", "1.2.0", "1.3.0", "1.3.0", CHANGELOG, commits + ["oops"]))


if __name__ == "__main__":
    unittest.main()
