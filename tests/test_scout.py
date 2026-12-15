"""Behavioral regression checks for scout.py; no network or third-party modules."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/github-lowstar-scout/scripts/scout.py"
spec = importlib.util.spec_from_file_location("scout", SCRIPT)
scout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scout)
C = "a" * 40
T = "b" * 40


def blob(p, mode="100644"):
    return {"path": p, "type": "blob", "mode": mode}


class FakeGitHub:
    def __init__(self, stars=49, license="MIT", paths=None, truncated=False, branch="main", archived=False, fail_tree=False):
        self.stars, self.license, self.branch = stars, license, branch
        self.paths = [blob("LICENSE"), blob("skills/demo/SKILL.md")] if paths is None else paths
        self.truncated, self.archived, self.fail_tree = truncated, archived, fail_tree
        self.requests, self.calls = 0, []

    def get(self, endpoint, params=None):
        self.requests += 1
        self.calls.append((endpoint, params))
        if "/commits/" in endpoint:
            return {"sha": C, "commit": {"tree": {"sha": T}}}
        if "/git/trees/" in endpoint:
            if self.fail_tree:
                raise scout.ScoutError("GitHub HTTP 403; rate limit")
            return {"tree": self.paths, "truncated": self.truncated}
        return {"full_name": "demo/skills", "stargazers_count": self.stars,
                "license": {"spdx_id": self.license} if self.license else None,
                "default_branch": self.branch, "archived": self.archived, "fork": False}


class ScoutTests(unittest.TestCase):
    def test_49_is_included_and_pin_is_a_commit(self):
        client = FakeGitHub(stars=49)
        item = scout.inspect_repo(client, "demo/skills")
        self.assertEqual(item["status"], "eligible_for_review")
        self.assertEqual(item["commit"], C)
        self.assertEqual(item["tree_sha"], T)
        self.assertIn("/blob/" + C + "/skills/demo/SKILL.md", item["skill_urls"][0])
        self.assertEqual(client.calls[-1][0], "/repos/demo/skills/git/trees/" + T)

    def test_50_is_excluded_before_tree_fetch(self):
        client = FakeGitHub(stars=50)
        item = scout.inspect_repo(client, "demo/skills")
        self.assertEqual(item["status"], "excluded")
        self.assertIn("stars_at_or_above_limit", item["reasons"])
        self.assertEqual(client.requests, 1)

    def test_zero_stars_is_eligible(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(stars=0), "demo/skills")["status"], "eligible_for_review")

    def test_custom_upper_bound_is_exclusive(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(stars=12), "demo/skills", 12)["status"], "excluded")
        self.assertIn("stars:0..11", scout.search_query("skill", 12))

    def test_invalid_star_values_are_not_eligible(self):
        for stars in (None, -1, True, "4"):
            with self.subTest(stars=stars), self.assertRaises(scout.ScoutError):
                scout.inspect_repo(FakeGitHub(stars=stars), "demo/skills")

    def test_archived_is_excluded(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(archived=True), "demo/skills")["reasons"], ["archived"])

    def test_readme_only_is_not_a_skill(self):
        item = scout.inspect_repo(FakeGitHub(paths=[blob("README.md"), blob("LICENSE")]), "demo/skills")
        self.assertIn("no_SKILL.md", item["reasons"])
        self.assertEqual(item["status"], "excluded")

    def test_missing_license_needs_review(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(license=None), "demo/skills")["status"], "needs_license_review")

    def test_custom_license_needs_review(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(license="NOASSERTION"), "demo/skills")["status"], "needs_license_review")

    def test_nested_license_does_not_substitute_for_root_license(self):
        item = scout.inspect_repo(FakeGitHub(paths=[blob("skills/demo/SKILL.md"), blob("vendor/LICENSE")]), "demo/skills")
        self.assertEqual(item["status"], "needs_license_review")

    def test_truncated_tree_cannot_prove_a_skill_is_absent(self):
        item = scout.inspect_repo(FakeGitHub(paths=[], truncated=True), "demo/skills")
        self.assertEqual(item["status"], "needs_tree_review")
        self.assertNotIn("no_SKILL.md", item["reasons"])

    def test_unknown_completeness_needs_review(self):
        self.assertEqual(scout.inspect_repo(FakeGitHub(truncated=None), "demo/skills")["status"], "needs_tree_review")

    def test_symlinks_bad_paths_and_case_variants_are_not_entries(self):
        paths = [blob("SKILL.md", "120000"), blob("../SKILL.md"), blob("/SKILL.md"),
                 blob("a\\SKILL.md"), blob("skill.md"), blob("good/SKILL.md"), blob("LICENSE")]
        self.assertEqual(scout.file_paths({"tree": paths})[0], ["good/SKILL.md"])

    def test_branch_with_slash_is_encoded(self):
        client = FakeGitHub(branch="release/next")
        scout.inspect_repo(client, "demo/skills")
        self.assertIn("/repos/demo/skills/commits/release%2Fnext", [x[0] for x in client.calls])

    def test_tree_failure_preserves_metadata_and_commit(self):
        item = scout.inspect_repo(FakeGitHub(fail_tree=True), "demo/skills")
        self.assertEqual(item["status"], "inspection_error")
        self.assertEqual(item["stars"], 49)
        self.assertEqual(item["commit"], C)

    def test_invalid_names_rejected(self):
        for value in ("https://github.com/a/b", "a/b/c", "../b", "a/..", "a b/c", ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                scout.valid_repo(value)

    def test_search_preserves_incomplete_flag_and_deduplicates(self):
        class Search:
            def get(self, endpoint, params):
                self.params = params
                return {"incomplete_results": True, "items": [
                    {"full_name": "demo/skills", "stargazers_count": 49},
                    {"full_name": "demo/skills", "stargazers_count": 49},
                    {"full_name": "demo/too-high", "stargazers_count": 50},
                    {"full_name": "demo/fork", "stargazers_count": 0, "fork": True}]}
        client = Search()
        names, partial = scout.discover(client, "agent skill")
        self.assertEqual(names, ["demo/skills"])
        self.assertTrue(partial)
        self.assertIn("stars:0..49", client.params["q"])

    def test_search_zero_results_is_complete(self):
        class Empty:
            def get(self, *args):
                return {"items": [], "incomplete_results": False}
        self.assertEqual(scout.discover(Empty(), "skill"), ([], False))

    def test_search_result_is_rechecked_after_star_change(self):
        class Changed(FakeGitHub):
            def get(self, endpoint, params=None):
                if endpoint == "/search/repositories":
                    return {"incomplete_results": False, "items": [{"full_name": "demo/skills", "stargazers_count": 49}]}
                return super().get(endpoint, params)
        client = Changed(stars=50)
        names, _ = scout.discover(client, "skill")
        self.assertEqual(scout.inspect_repo(client, names[0])["status"], "excluded")

    def test_output_wont_overwrite_existing_file_or_contact_network(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "out.json"
            file.write_text("keep", encoding="utf-8")
            with patch.object(scout, "GitHub") as network, contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                scout.main(["--repo", "demo/skills", "--out", str(file)])
            network.assert_not_called()
            self.assertEqual(file.read_text(encoding="utf-8"), "keep")

    def test_partial_run_is_saved_and_exits_two(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "out.json"
            with patch.object(scout, "GitHub", return_value=FakeGitHub(fail_tree=True)):
                result = scout.main(["--repo", "demo/skills", "--format", "json", "--out", str(file)])
            report = json.loads(file.read_text(encoding="utf-8"))
            self.assertEqual(result, 2)
            self.assertTrue(report["partial"])
            self.assertEqual(report["candidates"][0]["status"], "inspection_error")

    def test_truncated_tree_marks_report_partial(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "out.json"
            with patch.object(scout, "GitHub", return_value=FakeGitHub(truncated=True)):
                result = scout.main(["--repo", "demo/skills", "--format", "json", "--out", str(file)])
            self.assertEqual(result, 2)
            self.assertTrue(json.loads(file.read_text(encoding="utf-8"))["partial"])

    def test_main_rejects_invalid_numeric_limits(self):
        for args in (["--max-stars", "0"], ["--limit", "0"], ["--pages", "6"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                scout.main(["--repo", "demo/skills"] + args)

    def test_markdown_escapes_untrusted_table_characters(self):
        self.assertEqual(scout.cell("a|b\nc"), "a\\|b c")

    def test_no_redirect_policy_does_not_forward_request(self):
        self.assertIsNone(scout.NoRedirect().redirect_request(None, None, 302, "moved", {}, "https://evil.example"))


if __name__ == "__main__":
    unittest.main()
