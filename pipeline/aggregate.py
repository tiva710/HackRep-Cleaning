# Per-contributor aggregation + roster join.

# a silent team member  gets a real row of zeros instead of disappearing from the dataset

import pandas as pd


def _count_by_login(df: pd.DataFrame, login_col: str, out_col: str) -> pd.DataFrame:
    if df is None or df.empty or login_col not in df.columns:
        return pd.DataFrame(columns=["login", out_col])
    counts = df.dropna(subset=[login_col]).groupby(login_col).size().reset_index(name=out_col)
    counts.columns = ["login", out_col]
    return counts


def _sum_by_login(df: pd.DataFrame, login_col: str, value_cols: list, prefix: str) -> pd.DataFrame:
    if df is None or df.empty or login_col not in df.columns:
        return pd.DataFrame(columns=["login"] + [f"{prefix}_{c}" for c in value_cols])
    present = [c for c in value_cols if c in df.columns]
    g = df.dropna(subset=[login_col]).groupby(login_col)[present].sum().reset_index()
    g.columns = ["login"] + [f"{prefix}_{c}" for c in present]
    return g


def build_person_metrics(repo: str, roster_df: pd.DataFrame, cleaned: dict, coauthor_df: pd.DataFrame | None = None) -> pd.DataFrame:
    roster_logins = roster_df[["login"]].drop_duplicates()

    commit_counts = _count_by_login(cleaned.get("commits"), "author_login", "n_commits")
    commit_sums = _sum_by_login(cleaned.get("commits"), "author_login", ["additions", "deletions", "total_changes"], "commit")
    pr_opened = _count_by_login(cleaned.get("pulls"), "user_login", "n_prs_opened")
    pr_reviews = _count_by_login(cleaned.get("pull_reviews"), "reviewer_login", "n_pr_reviews_given")
    pr_review_comments = _count_by_login(cleaned.get("pull_review_comments"), "user_login", "n_pr_review_comments")
    pr_issue_comments = _count_by_login(cleaned.get("pull_issue_comments"), "user_login", "n_pr_conversation_comments")
    issues_opened = _count_by_login(cleaned.get("issues"), "user_login", "n_issues_opened")
    issue_comments = _count_by_login(cleaned.get("issue_comments"), "user_login", "n_issue_comments")
    issue_reactions = _count_by_login(cleaned.get("issue_reactions"), "user_login", "n_issue_reactions_given")

    if coauthor_df is not None and not coauthor_df.empty:
        resolved = coauthor_df[coauthor_df["login_resolved"]]
        coauthor_counts = resolved.groupby("resolved_login").size().reset_index(name="n_commits_coauthored")
        coauthor_counts.columns = ["login", "n_commits_coauthored"]
    else:
        coauthor_counts = pd.DataFrame(columns=["login", "n_commits_coauthored"])

    metrics = roster_logins
    for part in [commit_counts, commit_sums, pr_opened, pr_reviews, pr_review_comments, pr_issue_comments, issues_opened, issue_comments, issue_reactions, coauthor_counts]:
        metrics = metrics.merge(part, on="login", how="left")

    numeric_cols = [c for c in metrics.columns if c != "login"]
    metrics[numeric_cols] = metrics[numeric_cols].fillna(0)
    for c in numeric_cols:
        as_float = metrics[c].astype(float)
        if (as_float == as_float.round()).all():
            metrics[c] = as_float.astype(int)

    metrics.insert(0, "repo", repo)
    return metrics.merge(
        roster_df[["login", "from_commits", "from_pulls", "from_issues"]], on="login", how="left")
