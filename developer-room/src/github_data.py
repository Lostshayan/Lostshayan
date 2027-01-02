"""GitHub profile, repository, commit, and contribution data fetcher with caching."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_TTL_SECONDS = 1800  # 30 minutes


@dataclass
class RepoInfo:
    name: str
    url: str
    description: str
    language: str
    stars: int
    pushed_at: str
    is_fork: bool


@dataclass
class CommitInfo:
    sha: str
    message: str
    date: str  # Short display date like "JUL 17"
    repo_name: str
    url: str


@dataclass
class GitHubData:
    username: str
    profile_url: str
    public_repos: int
    total_contributions: int | None
    total_stars: int
    top_languages: list[str] = field(default_factory=list)
    latest_repo: RepoInfo | None = None
    latest_commit: CommitInfo | None = None
    repos: list[RepoInfo] = field(default_factory=list)
    contribution_levels: list[int] = field(default_factory=list)  # Recent daily levels (0..4)
    book_links: dict[str, str | None] = field(default_factory=dict)  # Resolved URLs or None
    fetched_at: float = 0.0
    source: str = "fallback"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any], source_override: str | None = None) -> "GitHubData":
        d = dict(data)
        if d.get("latest_repo"):
            d["latest_repo"] = RepoInfo(**d["latest_repo"])
        if d.get("latest_commit"):
            d["latest_commit"] = CommitInfo(**d["latest_commit"])
        d["repos"] = [RepoInfo(**r) for r in d.get("repos", [])]
        if source_override:
            d["source"] = source_override
        return cls(**d)


def _auth_headers(accept: str = "application/vnd.github+json") -> dict[str, str]:
    headers = {
        "Accept": accept,
        "User-Agent": "developer-room-svg/1.0 (+https://github.com/Lostshayan)",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers=_auth_headers())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "developer-room-svg/1.0 (+https://github.com/Lostshayan)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _format_short_date(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%b %d").upper()
    except Exception:
        return ""


def _fetch_contributions_graphql(username: str) -> tuple[int | None, list[int]]:
    """Use GitHub GraphQL API when GITHUB_TOKEN is present."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        return None, []

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    body = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "developer-room-svg/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    cal = (
        payload.get("data", {})
        .get("user", {})
        .get("contributionsCollection", {})
        .get("contributionCalendar")
    )
    if not cal:
        return None, []
    total = int(cal.get("totalContributions", 0))
    levels: list[int] = []
    for week in cal.get("weeks", []):
        for day in week.get("contributionDays", []):
            levels.append(level_map.get(day.get("contributionLevel", "NONE"), 0))
    return total, levels[-28:]


def _fetch_contributions_html(username: str) -> tuple[int | None, list[int]]:
    """Fallback public contribution calendar parser when no token is provided."""
    html = _http_get_text(f"https://github.com/users/{username}/contributions")
    total: int | None = None
    m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    if m:
        total = int(m.group(1).replace(",", ""))
    raw_levels = [int(x) for x in re.findall(r'data-level="([0-4])"', html)]
    return total, raw_levels[-28:] if raw_levels else []


def _resolve_book_links(
    books_config: list[dict[str, Any]],
    repos: list[RepoInfo],
) -> dict[str, str | None]:
    """Resolve project book names to verified GitHub repo URLs without inventing links."""
    by_norm: dict[str, str] = {}
    for repo in repos:
        norm = re.sub(r"[^a-z0-9]", "", repo.name.lower())
        by_norm[norm] = repo.url

    resolved: dict[str, str | None] = {}
    for book in books_config:
        name = str(book["name"])
        override = book.get("repo_override")
        if isinstance(override, str) and override.startswith("https://"):
            resolved[name] = override
            continue

        target_norm = re.sub(r"[^a-z0-9]", "", name.lower())
        url = by_norm.get(target_norm)
        if not url:
            for norm_repo, repo_url in by_norm.items():
                if target_norm and (target_norm in norm_repo or norm_repo in target_norm):
                    # Avoid accidental tiny substring collisions
                    if min(len(target_norm), len(norm_repo)) >= 4:
                        url = repo_url
                        break
        resolved[name] = url
    return resolved


def _fetch_live_github(username: str, books_config: list[dict[str, Any]]) -> GitHubData:
    user = _http_get_json(f"https://api.github.com/users/{username}")
    raw_repos = _http_get_json(f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed")

    repos: list[RepoInfo] = []
    lang_counts: dict[str, int] = {}
    total_stars = 0
    if isinstance(raw_repos, list):
        for r in raw_repos:
            lang = r.get("language") or ""
            stars = int(r.get("stargazers_count") or 0)
            total_stars += stars
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
            repos.append(
                RepoInfo(
                    name=str(r.get("name", "")),
                    url=str(r.get("html_url", "")),
                    description=str(r.get("description") or ""),
                    language=lang,
                    stars=stars,
                    pushed_at=str(r.get("pushed_at") or ""),
                    is_fork=bool(r.get("fork", False)),
                )
            )

    non_fork = [r for r in repos if not r.is_fork]
    latest_repo = non_fork[0] if non_fork else (repos[0] if repos else None)

    latest_commit: CommitInfo | None = None
    if latest_repo:
        try:
            commits = _http_get_json(
                f"https://api.github.com/repos/{username}/{latest_repo.name}/commits?per_page=1"
            )
            if isinstance(commits, list) and commits:
                c0 = commits[0]
                commit_obj = c0.get("commit", {})
                first_line = str(commit_obj.get("message", "")).splitlines()[0].strip()
                author_date = str(commit_obj.get("author", {}).get("date", ""))
                latest_commit = CommitInfo(
                    sha=str(c0.get("sha", ""))[:7],
                    message=first_line,
                    date=_format_short_date(author_date),
                    repo_name=latest_repo.name,
                    url=str(c0.get("html_url", latest_repo.url)),
                )
        except Exception:
            latest_commit = None

    total_contrib: int | None = None
    contrib_levels: list[int] = []
    try:
        total_contrib, contrib_levels = _fetch_contributions_graphql(username)
    except Exception:
        total_contrib, contrib_levels = None, []

    if total_contrib is None:
        try:
            total_contrib, contrib_levels = _fetch_contributions_html(username)
        except Exception:
            total_contrib, contrib_levels = None, []

    top_languages = [
        lang for lang, _ in sorted(lang_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    ]
    book_links = _resolve_book_links(books_config, repos)

    return GitHubData(
        username=str(user.get("login", username)),
        profile_url=str(user.get("html_url", f"https://github.com/{username}")),
        public_repos=int(user.get("public_repos", len(repos))),
        total_contributions=total_contrib,
        total_stars=total_stars,
        top_languages=top_languages,
        latest_repo=latest_repo,
        latest_commit=latest_commit,
        repos=repos,
        contribution_levels=contrib_levels,
        book_links=book_links,
        fetched_at=time.time(),
        source="github-api",
    )


def _fallback_github(username: str, books_config: list[dict[str, Any]]) -> GitHubData:
    return GitHubData(
        username=username,
        profile_url=f"https://github.com/{username}",
        public_repos=0,
        total_contributions=None,
        total_stars=0,
        top_languages=[],
        latest_repo=None,
        latest_commit=None,
        repos=[],
        contribution_levels=[0] * 28,
        book_links={str(b["name"]): None for b in books_config},
        fetched_at=time.time(),
        source="fallback",
    )


def load_github_data(
    cache_path: Path,
    username: str,
    books_config: list[dict[str, Any]],
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    force_refresh: bool = False,
    offline: bool = False,
) -> GitHubData:
    """Return live GitHub data with caching and graceful offline fallback."""
    cached: GitHubData | None = None
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            cached = GitHubData.from_dict(raw)
        except Exception:
            cached = None

    now_ts = time.time()
    if cached and not force_refresh and (offline or (now_ts - cached.fetched_at < ttl_seconds)):
        # Always re-apply book resolution in case config/books.json changed
        cached.book_links = _resolve_book_links(books_config, cached.repos)
        return GitHubData.from_dict(cached.to_dict(), source_override="cache")

    if offline:
        if cached:
            cached.book_links = _resolve_book_links(books_config, cached.repos)
            return cached
        return _fallback_github(username, books_config)

    try:
        data = _fetch_live_github(username, books_config)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data.to_dict(), indent=2), encoding="utf-8")
        return data
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
        if cached:
            cached.book_links = _resolve_book_links(books_config, cached.repos)
            return GitHubData.from_dict(cached.to_dict(), source_override="cache")
        return _fallback_github(username, books_config)
