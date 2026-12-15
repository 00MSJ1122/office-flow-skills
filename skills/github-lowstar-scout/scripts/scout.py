#!/usr/bin/env python3
"""Discover low-star SKILL.md repositories. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

API = "https://api.github.com"
VERSION = "1.0.0"
REPO_PATTERN = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SHA_PATTERN = re.compile(r"[0-9a-f]{40,64}")
LICENSE_NAMES = {"license", "license.md", "license.txt", "licence", "licence.md", "copying", "copying.md"}
# A repository-level SPDX label is a screening hint; selected files still need review.
REVIEWABLE_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "CC0-1.0", "Unlicense"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ScoutError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Do not forward a bearer token to a redirected host.
        return None


class GitHub:
    def __init__(self, token: str | None = None, timeout: float = 20):
        self.token = token
        self.timeout = timeout
        self.requests = 0
        self.opener = build_opener(NoRedirect())

    def get(self, endpoint: str, params: dict | None = None) -> dict:
        if not endpoint.startswith("/") or endpoint.startswith("//") or "?" in endpoint:
            raise ScoutError("Invalid API endpoint")
        url = API + endpoint + ("?" + urlencode(params) if params else "")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "lowstar-skill-scout/" + VERSION,
                   "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        self.requests += 1
        try:
            with self.opener.open(Request(url, headers=headers), timeout=self.timeout) as response:
                data = response.read(16 * 1024 * 1024 + 1)
                if len(data) > 16 * 1024 * 1024:
                    raise ScoutError("API response exceeds 16 MiB")
                result = json.loads(data)
                if not isinstance(result, dict):
                    raise ScoutError("Unexpected API response type")
                return result
        except HTTPError as error:
            if error.code in (403, 429):
                reset = error.headers.get("X-RateLimit-Reset", "unknown")
                raise ScoutError(f"GitHub HTTP {error.code}; rate/permission limit, reset epoch={reset}") from None
            if 300 <= error.code < 400:
                raise ScoutError(f"GitHub HTTP {error.code}; repository moved, retry with its canonical owner/name") from None
            raise ScoutError(f"GitHub HTTP {error.code} at {endpoint}") from None
        except (URLError, TimeoutError, OSError, ValueError) as error:
            # Avoid printing headers, token values, or arbitrary response bodies.
            raise ScoutError(f"GitHub request failed ({type(error).__name__}) at {endpoint}") from None


def valid_repo(value: str) -> str:
    if not REPO_PATTERN.fullmatch(value) or any(part in {".", ".."} for part in value.split("/")):
        raise ValueError("Repository must be owner/name, not a URL or local path")
    return value


def search_query(query: str, max_stars: int) -> str:
    if max_stars < 1:
        raise ValueError("max_stars must be positive (exclusive upper bound)")
    if not query.strip():
        raise ValueError("Search query cannot be empty")
    return f"{query.strip()} stars:0..{max_stars - 1} archived:false fork:false"


def file_paths(tree: dict) -> tuple[list[str], list[str]]:
    skills, licenses = [], []
    entries = tree.get("tree")
    if not isinstance(entries, list):
        raise ScoutError("Git tree response has no file list")
    for entry in entries:
        p = entry.get("path", "")
        if not isinstance(p, str) or not p or p.startswith("/") or "\\" in p or ".." in p.split("/"):
            continue
        if entry.get("type") != "blob" or entry.get("mode") not in ("100644", "100755"):
            continue
        name = PurePosixPath(p).name
        if name == "SKILL.md":
            skills.append(p)
        if name.lower() in LICENSE_NAMES:
            licenses.append(p)
    return sorted(set(skills)), sorted(set(licenses))


def inspect_repo(client: Any, name: str, max_stars: int = 50) -> dict:
    valid_repo(name)
    if max_stars < 1:
        raise ValueError("max_stars must be positive")
    repo = client.get("/repos/" + name)
    canonical = valid_repo(repo.get("full_name", name))
    stars = repo.get("stargazers_count")
    if type(stars) is not int or stars < 0:
        raise ScoutError("Repository metadata has no valid star count")
    result = {
        "repository": canonical, "url": "https://github.com/" + canonical,
        "checked_at": utc_now(), "stars": stars, "max_stars_exclusive": max_stars,
        "license_spdx": (repo.get("license") or {}).get("spdx_id"),
        "pushed_at": repo.get("pushed_at"), "archived": bool(repo.get("archived")),
        "fork": bool(repo.get("fork")), "commit": None, "tree_sha": None,
        "tree_complete": None, "skill_paths": [], "license_paths": [],
        "status": "excluded", "reasons": [],
    }
    if stars >= max_stars:
        result["reasons"].append("stars_at_or_above_limit")
    if result["archived"]:
        result["reasons"].append("archived")
    if result["reasons"]:
        return result
    branch = repo.get("default_branch")
    if not isinstance(branch, str) or not branch:
        result["status"] = "needs_repository_review"
        result["reasons"].append("no_default_branch")
        return result
    try:
        commit = client.get("/repos/" + canonical + "/commits/" + quote(branch, safe=""))
        sha = commit.get("sha", "")
        tree_sha = commit.get("commit", {}).get("tree", {}).get("sha", "")
        if not SHA_PATTERN.fullmatch(sha) or not SHA_PATTERN.fullmatch(tree_sha):
            raise ScoutError("Commit or tree SHA is missing/invalid")
        result.update(commit=sha, tree_sha=tree_sha)
        tree = client.get("/repos/" + canonical + "/git/trees/" + tree_sha, {"recursive": "1"})
        skills, licenses = file_paths(tree)
        result.update(skill_paths=skills, license_paths=licenses,
                      tree_complete=tree.get("truncated") is False)
    except ScoutError as error:
        result["status"] = "inspection_error"
        result["reasons"].append(str(error))
        return result
    if not result["tree_complete"]:
        result["status"] = "needs_tree_review"
        result["reasons"].append("tree_incomplete_or_unknown")
    elif not skills:
        result["reasons"].append("no_SKILL.md")
    elif result["license_spdx"] not in REVIEWABLE_LICENSES or not any("/" not in p for p in licenses):
        result["status"] = "needs_license_review"
        result["reasons"].append("license_missing_custom_or_requires_review")
    else:
        result["status"] = "eligible_for_review"
        result["reasons"].append("inspect_selected_files_and_nested_licenses_before_remixing")
    result["skill_urls"] = [result["url"] + "/blob/" + result["commit"] + "/" + quote(p, safe="/") for p in skills]
    return result


def discover(client: Any, query: str, max_stars: int = 50, limit: int = 8, pages: int = 1) -> tuple[list[str], bool]:
    q = search_query(query, max_stars)
    names: list[str] = []
    incomplete = False
    for page in range(1, pages + 1):
        data = client.get("/search/repositories", {"q": q, "sort": "updated", "order": "desc", "per_page": 30, "page": page})
        incomplete = incomplete or bool(data.get("incomplete_results", True))
        items = data.get("items")
        if not isinstance(items, list):
            raise ScoutError("Search response has no items list")
        for item in items:
            name = item.get("full_name", "")
            stars = item.get("stargazers_count")
            if type(stars) is int and 0 <= stars < max_stars and not item.get("archived") and not item.get("fork"):
                try:
                    valid_repo(name)
                except ValueError:
                    continue
                if name not in names:
                    names.append(name)
            if len(names) >= limit:
                return names, incomplete
        if len(items) < 30:
            break
    return names, incomplete


def cell(value: Any) -> str:
    return str(value if value is not None else "unknown").replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def render_markdown(report: dict) -> str:
    lines = ["# Low-star Skill candidates", "", f"Checked (UTC): {report['checked_at']}",
             f"Repository stars must be strictly below {report['max_stars_exclusive']}.",
             f"Partial result: {str(report['partial']).lower()}. Search is bounded, not exhaustive.", "",
             "| Repository | Stars | SPDX | Skill files | Status | Commit |",
             "|---|---:|---|---:|---|---|"]
    for r in report["candidates"]:
        commit = r.get("commit")
        pin = f"[{commit[:8]}]({r['url']}/commit/{commit})" if commit else "-"
        lines.append(f"| [{cell(r['repository'])}]({r['url']}) | {r.get('stars', '-')} | {cell(r.get('license_spdx'))} | {len(r.get('skill_paths', []))} | {cell(r['status'])} | {pin} |")
    for r in report["candidates"]:
        lines.extend(["", "## " + r["repository"], "", "Reasons: " + cell(", ".join(r.get("reasons", [])))])
        for p, url in zip(r.get("skill_paths", []), r.get("skill_urls", [])):
            lines.append(f"- [{cell(p)}]({url})")
    for error in report.get("errors", []):
        lines.extend(["", "Error: " + cell(error)])
    lines.extend(["", "eligible_for_review means metadata screening passed. Read the selected Skill, its scripts, references, and applicable licenses before reuse. No upstream code was run or installed.", ""])
    return "\n".join(lines)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--query", help="GitHub repository search terms")
    source.add_argument("--repo", action="append", help="Known owner/name; repeat for multiple repositories")
    p.add_argument("--max-stars", type=int, default=50, help="EXCLUSIVE upper bound; 50 accepts 0 through 49")
    p.add_argument("--limit", type=int, default=8, help="Maximum repositories inspected (1-20)")
    p.add_argument("--pages", type=int, default=1, help="Maximum search pages (1-5)")
    p.add_argument("--format", choices=("json", "markdown"), default="markdown")
    p.add_argument("--out", type=Path, help="Write a UTF-8 report instead of stdout")
    p.add_argument("--force", action="store_true", help="Replace an existing report")
    return p


def main(argv: list[str] | None = None) -> int:
    p = parser()
    args = p.parse_args(argv)
    if args.max_stars < 1 or not 1 <= args.limit <= 20 or not 1 <= args.pages <= 5:
        p.error("max-stars must be positive; limit=1..20; pages=1..5")
    if args.out and args.out.exists() and not args.force:
        p.error("output already exists; choose another path or use --force")
    try:
        if args.repo:
            for name in args.repo:
                valid_repo(name)
            names = list(dict.fromkeys(args.repo))[:args.limit]
        else:
            search_query(args.query, args.max_stars)
            names = []
    except ValueError as error:
        p.error(str(error))
    client = GitHub(token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    report = {"schema_version": VERSION, "checked_at": utc_now(), "max_stars_exclusive": args.max_stars,
              "source": {"query": args.query, "repositories": args.repo},
              "scope": {"limit": args.limit, "max_pages": args.pages},
              "partial": False, "candidates": [], "errors": []}
    try:
        if args.query:
            names, report["partial"] = discover(client, args.query, args.max_stars, args.limit, args.pages)
        for name in names:
            try:
                item = inspect_repo(client, name, args.max_stars)
            except ScoutError as error:
                item = {"repository": name, "url": "https://github.com/" + name,
                        "checked_at": utc_now(), "status": "inspection_error", "reasons": [str(error)]}
            report["candidates"].append(item)
            if item["status"] in {"inspection_error", "needs_tree_review"}:
                report["partial"] = True
    except ScoutError as error:
        report["partial"] = True
        report["errors"].append(str(error))
    report["api_requests"] = client.requests
    body = json.dumps(report, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else render_markdown(report)
    if args.out:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w" if args.force else "x", encoding="utf-8", newline="\n") as output:
                output.write(body)
        except OSError as error:
            print(f"Could not write report ({type(error).__name__})", file=sys.stderr)
            return 1
    else:
        print(body, end="")
    return 2 if report["partial"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
