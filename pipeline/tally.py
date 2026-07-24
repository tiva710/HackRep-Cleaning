# Communication/primsry set tally.

import pandas as pd

def repo_flags(repo: str, n_prs: int, n_issues: int) -> dict:
    has_pr_data = n_prs > 0
    has_issue_data = n_issues > 0
    return {
        "repo": repo,
        "n_prs": n_prs,
        "n_issues": n_issues,
        "has_pr_data": has_pr_data,
        "has_issue_data": has_issue_data,
        "full_smell_detection_eligible": has_pr_data or has_issue_data,
        "zero_communication_data": (not has_pr_data) and (not has_issue_data)
    }


def summarize(repo_level_df: pd.DataFrame) -> dict:
    n_total = len(repo_level_df)
    n_zero_prs = int((repo_level_df["n_prs"] == 0).sum())
    n_zero_issues = int((repo_level_df["n_issues"] == 0).sum())
    n_zero_both = int(repo_level_df["zero_communication_data"].sum())
    n_eligible = int(repo_level_df["full_smell_detection_eligible"].sum())
    return {
        "n_total_mined_repos": n_total,
        "n_repos_zero_prs": n_zero_prs,
        "n_repos_zero_issues": n_zero_issues,
        "n_repos_zero_prs_and_zero_issues": n_zero_both,
        "n_repos_eligible_full_smell_detection": n_eligible,
    }


def render_report(summary: dict, n_nominal_sample: int) -> str:
    return f"""Repos in this batch: **{n_nominal_sample}**.

    ## Communication data availability:
    - Repos with 0 PRs: **{summary['n_repos_zero_prs']}**
    - Repos with 0 issues: **{summary['n_repos_zero_issues']}**
    - Repos with BOTH 0 PRs and 0 issues: **{summary['n_repos_zero_prs_and_zero_issues']}**

    - Primary set for full smell detection: **{summary['n_repos_eligible_full_smell_detection']}**
    """
