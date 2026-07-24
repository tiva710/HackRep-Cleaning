# Recompute commit/PR-level additions/deletions from vendor lists 
# metrics in person_metrics.csv don't carry vendored-file line counts baked into GH's original per-commit/per-PR totals.

# Original totals are preserved in _raw columns


import pandas as pd


def recompute_commit_totals(commits_df: pd.DataFrame, commit_files_raw: pd.DataFrame, commit_files_filtered: pd.DataFrame) -> pd.DataFrame:
    if commits_df is None:
        return commits_df

    commits_df = commits_df.copy()
    commits_df["additions_raw"] = commits_df["additions"]
    commits_df["deletions_raw"] = commits_df["deletions"]
    commits_df["total_changes_raw"] = commits_df["total_changes"]

    shas_with_file_data = set(commit_files_raw["sha"].dropna()) if commit_files_raw is not None and not commit_files_raw.empty else set()
    if not shas_with_file_data:
        return commits_df

    if commit_files_filtered is not None and not commit_files_filtered.empty:
        sums = commit_files_filtered.groupby("sha")[["additions", "deletions"]].sum().reset_index()
    else:
        sums = pd.DataFrame(columns=["sha", "additions", "deletions"])
    sums["total_changes"] = sums["additions"] + sums["deletions"]
    sums = sums.rename(columns={"additions": "_add", "deletions": "_del", "total_changes": "_chg"})

    commits_df = commits_df.merge(sums, on="sha", how="left")
    has_data = commits_df["sha"].isin(shas_with_file_data)
    commits_df.loc[has_data, "additions"] = commits_df.loc[has_data, "_add"].fillna(0)
    commits_df.loc[has_data, "deletions"] = commits_df.loc[has_data, "_del"].fillna(0)
    commits_df.loc[has_data, "total_changes"] = commits_df.loc[has_data, "_chg"].fillna(0)
    return commits_df.drop(columns=["_add", "_del", "_chg"])


def recompute_pull_totals(pulls_df: pd.DataFrame, pull_files_raw: pd.DataFrame, pull_files_filtered: pd.DataFrame) -> pd.DataFrame:
    # Repos w/zero PRs have an empty but non-None pulls_df 
    # still need raw additions/deletions/changed files added 
    if pulls_df is None:
        return pulls_df

    pulls_df = pulls_df.copy()
    pulls_df["additions_raw"] = pulls_df["additions"]
    pulls_df["deletions_raw"] = pulls_df["deletions"]
    pulls_df["changed_files_raw"] = pulls_df["changed_files"]

    prs_with_file_data = set(pull_files_raw["pr_number"].dropna()) if pull_files_raw is not None and not pull_files_raw.empty else set()
    if not prs_with_file_data:
        return pulls_df

    if pull_files_filtered is not None and not pull_files_filtered.empty:
        sums = pull_files_filtered.groupby("pr_number").agg(
            _add=("additions", "sum"), _del=("deletions", "sum"), _files=("filename", "nunique"),
        ).reset_index()
    else:
        sums = pd.DataFrame(columns=["pr_number", "_add", "_del", "_files"])

    pulls_df = pulls_df.merge(sums, on="pr_number", how="left")
    has_data = pulls_df["pr_number"].isin(prs_with_file_data)
    pulls_df.loc[has_data, "additions"] = pulls_df.loc[has_data, "_add"].fillna(0)
    pulls_df.loc[has_data, "deletions"] = pulls_df.loc[has_data, "_del"].fillna(0)
    pulls_df.loc[has_data, "changed_files"] = pulls_df.loc[has_data, "_files"].fillna(0)
    return pulls_df.drop(columns=["_add", "_del", "_files"])
