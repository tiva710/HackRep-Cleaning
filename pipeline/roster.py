# Roster construction 
# union of logins across commits.author + pulls.user + issues.user

import pandas as pd
from bot_filter import is_bot_login
from config import ROSTER_DIVERGENCE_THRESHOLD


def _fallback_roster(commits_df, pulls_df, issues_df) -> dict:
    sources = {}

    def add(series, tag):
        if series is None:
            return
        for login in series.dropna().unique():
            login = str(login).strip()
            if not login or is_bot_login(login):
                continue
            sources.setdefault(login, set()).add(tag)

    add(commits_df.get("author_login") if commits_df is not None else None, "commits")
    add(pulls_df.get("user_login") if pulls_df is not None else None, "pulls")
    add(issues_df.get("user_login") if issues_df is not None else None, "issues")
    return sources


def build_roster(repo: str, commits_df, pulls_df, issues_df) -> pd.DataFrame:
    sources = _fallback_roster(commits_df, pulls_df, issues_df)
    rows = [{
        "repo": repo,
        "login": login,
        "from_commits": "commits" in tags,
        "from_pulls": "pulls" in tags,
        "from_issues": "issues" in tags,
    } for login, tags in sorted(sources.items())]
    return pd.DataFrame(rows, columns=["repo", "login", "from_commits", "from_pulls", "from_issues"])


def unresolved_login_stats(commits_df: pd.DataFrame) -> dict:
    if commits_df is None or commits_df.empty or "author_login" not in commits_df.columns:
        return {"n_commits": 0, "n_commits_missing_author_login": 0, "pct_commits_missing_author_login": 0.0}
    n = len(commits_df)
    n_missing = int(commits_df["author_login"].isna().sum())
    return {
        "n_commits": n,
        "n_commits_missing_author_login": n_missing,
        "pct_commits_missing_author_login": round(100 * n_missing / n, 1) if n else 0.0
    }


def commit_span_stats(commits_df: pd.DataFrame, duration_hours: float) -> dict:
    # how far the mined commit history's date range extends beyond HackRep's detected burst duration 
    # (finding the non-forked aka forked bugs)

    if commits_df is None or commits_df.empty or "author_date" not in commits_df.columns:
        return {"commit_span_days": None, "span_ratio_vs_duration": None}
    dates = pd.to_datetime(commits_df["author_date"], errors="coerce", utc=True).dropna()
    if dates.empty:
        return {"commit_span_days": None, "span_ratio_vs_duration": None}
    span_days = (dates.max() - dates.min()).total_seconds() / 86400
    duration_days = (duration_hours or 0) / 24
    ratio = round(span_days / duration_days, 1) if duration_days > 0 else None
    return {"commit_span_days": round(span_days, 1), "span_ratio_vs_duration": ratio}


def divergence_check(repo: str, roster_df: pd.DataFrame, n_contributors: int, coauthor_supplement_logins: set | None = None, commits_df: pd.DataFrame | None = None, duration_hours: float | None = None) -> dict:
    roster_size = len(roster_df)
    diff = roster_size - n_contributors
    coauthor_supplement_logins = coauthor_supplement_logins or set()
    stats = unresolved_login_stats(commits_df)
    span_stats = commit_span_stats(commits_df, duration_hours)
    return {
        "repo": repo,
        "n_contributors_hackrep": n_contributors,
        "roster_size_fallback": roster_size,
        "diff_roster_minus_hackrep": diff,
        "meaningful_divergence": abs(diff) > ROSTER_DIVERGENCE_THRESHOLD,
        "coauthor_only_supplement_count": len(coauthor_supplement_logins),
        "coauthor_only_supplement_logins": ";".join(sorted(coauthor_supplement_logins)) if coauthor_supplement_logins else "",
        **stats, **span_stats
    }
