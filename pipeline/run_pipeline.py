"""
1. Load raw data for each repo
2. Bot-filter all behavioral files
3. Vendor-filter commit/PR files, then recompute additions/deletions/changed files
4. Flag whitespace-only file changes
4. Build roster from bot-filtered commits/PRs/issues 
5. Cross-check roster size against HackRep's contributors
6. Parse Co-authored-by mentions
7. Roster join for per-person metrics, zero-filled for silent members
8. Tally communication availability (0 PRs / 0 issues / both) for CLI output

"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import config
from bot_filter import filter_bot_rows, strip_bots_from_column
from vendor_filter import filter_vendored_files
from diff_flags import add_whitespace_flag
from recompute import recompute_commit_totals, recompute_pull_totals
from coauthor_parser import build_coauthor_table
from roster import build_roster, divergence_check
from aggregate import build_person_metrics
import tally


def full_name_to_folder(full_name: str) -> str:
    return full_name.replace("/", "__")


def load_repo_files(repo_dir: Path) -> dict:
    dfs = {}
    for key, (filename, _, _) in config.BEHAVIORAL_FILES.items():
        p = repo_dir / filename
        if p.exists():
            dfs[key] = pd.read_csv(p, dtype=str, keep_default_na=True, low_memory=False)
        else:
            dfs[key] = pd.DataFrame()
    return dfs


def restore_numeric_types(dfs: dict) -> dict:
    numeric_cols = {
        "commits": ["additions", "deletions", "total_changes", "parent_count"],
        "pulls": ["additions", "deletions", "changed_files", "commits_count","comments_count", "review_comments_count"],
        "commit_files": ["additions", "deletions", "changes"],
        "pull_files": ["additions", "deletions", "changes"],
        "commit_weekly_stats": ["additions", "deletions", "commits"],
        "issues": ["comments_count"]
    }
    for key, cols in numeric_cols.items():
        df = dfs.get(key)
        if df is None or df.empty:
            continue
        for c in cols:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    return dfs


def bot_filter_all(dfs: dict) -> tuple[dict, dict]:
    cleaned = {}
    drop_counts = {}
    for key, (_, primary_cols, secondary_cols) in config.BEHAVIORAL_FILES.items():
        df = dfs.get(key, pd.DataFrame())
        filtered, dropped = filter_bot_rows(df, primary_cols)
        for col in secondary_cols:
            if col in filtered.columns:
                filtered[col] = strip_bots_from_column(filtered[col])
        cleaned[key] = filtered

        # Only record drop count for files that actually have relevant logins configured 

        if primary_cols:
            drop_counts[key] = dropped
    return cleaned, drop_counts


def vendor_filter_and_recompute(bot_cleaned: dict) -> tuple[dict, dict]:
    commit_files_raw = bot_cleaned.get("commit_files", pd.DataFrame())
    pull_files_raw = bot_cleaned.get("pull_files", pd.DataFrame())

    commit_files_filtered, cf_stats = filter_vendored_files(commit_files_raw)
    pull_files_filtered, pf_stats = filter_vendored_files(pull_files_raw)

    commit_files_filtered = add_whitespace_flag(commit_files_filtered)
    pull_files_filtered = add_whitespace_flag(pull_files_filtered)

    commits_recomputed = recompute_commit_totals(bot_cleaned.get("commits"), commit_files_raw, commit_files_filtered)
    pulls_recomputed = recompute_pull_totals(bot_cleaned.get("pulls"), pull_files_raw, pull_files_filtered)

    cleaned = dict(bot_cleaned)
    cleaned["commit_files"] = commit_files_filtered
    cleaned["pull_files"] = pull_files_filtered
    if commits_recomputed is not None:
        cleaned["commits"] = commits_recomputed
    if pulls_recomputed is not None:
        cleaned["pulls"] = pulls_recomputed

    vendor_stats = {
        "commit_files_rows_dropped": cf_stats["n_rows_dropped"],
        "commit_files_additions_dropped": cf_stats["additions_dropped"],
        "commit_files_deletions_dropped": cf_stats["deletions_dropped"],
        "pull_files_rows_dropped": pf_stats["n_rows_dropped"],
        "pull_files_additions_dropped": pf_stats["additions_dropped"],
        "pull_files_deletions_dropped": pf_stats["deletions_dropped"],
    }
    return cleaned, vendor_stats


def process_repo(full_name: str, band: str, n_contributors: int, duration_hours: float) -> dict:
    folder = full_name_to_folder(full_name)
    repo_dir = config.RAW_DATA_DIR / band / folder

    raw = load_repo_files(repo_dir)
    raw = restore_numeric_types(raw)
    bot_cleaned, bot_drop_counts = bot_filter_all(raw)
    cleaned, vendor_stats = vendor_filter_and_recompute(bot_cleaned)

    roster_df = build_roster(full_name, cleaned.get("commits"), cleaned.get("pulls"), cleaned.get("issues"))

    # raw commits here
    # login map needs bot commit rows to resolve bot emails to the login 
    coauthor_df = build_coauthor_table(full_name, raw.get("commits", pd.DataFrame()))
    coauthor_only_logins = set()
    if not coauthor_df.empty:
        roster_logins = set(roster_df["login"])
        resolved = coauthor_df[coauthor_df["login_resolved"]]
        coauthor_only_logins = set(resolved["resolved_login"]) - roster_logins

    div = divergence_check(full_name, roster_df, n_contributors, coauthor_only_logins, commits_df=cleaned.get("commits"), duration_hours=duration_hours)

    person_metrics = build_person_metrics(full_name, roster_df, cleaned, coauthor_df)

    n_prs = len(cleaned.get("pulls", pd.DataFrame()))
    n_issues = len(cleaned.get("issues", pd.DataFrame()))
    flags = tally.repo_flags(full_name, n_prs, n_issues)

    return {
        "folder": folder,
        "band": band,
        "cleaned": cleaned,
        "roster_df": roster_df,
        "coauthor_df": coauthor_df,
        "person_metrics": person_metrics,
        "divergence": div,
        "flags": flags,
        "bot_drop_counts": bot_drop_counts,
        "vendor_stats": vendor_stats,
    }


def write_repo_outputs(band: str, folder: str, result: dict):
    out_dir = config.CLEANED_DIR / band / folder
    out_dir.mkdir(parents=True, exist_ok=True)

    for key, (filename, _, _) in config.BEHAVIORAL_FILES.items():
        df = result["cleaned"].get(key)
        if df is not None:
            df.to_csv(out_dir / filename, index=False)

    result["roster_df"].to_csv(out_dir / "roster.csv", index=False)
    result["coauthor_df"].to_csv(out_dir / "coauthors.csv", index=False)
    result["person_metrics"].to_csv(out_dir / "person_metrics.csv", index=False)


def main():
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config.CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    candidates = pd.read_csv(config.CANDIDATES_CSV)
    candidates = candidates.dropna(subset=["full_name"])

    divergence_rows = []
    flag_rows = []
    all_person_metrics = []
    all_coauthors = []
    drop_summary_rows = []

    for _, row in candidates.iterrows():
        full_name = row["full_name"]
        band = row["band"]
        n_contributors = int(row["n_contributors"])
        duration_hours = row.get("duration_hours")

        result = process_repo(full_name, band, n_contributors, duration_hours)
        write_repo_outputs(band, result["folder"], result)

        divergence_rows.append(result["divergence"])
        flag_rows.append(result["flags"])
        all_person_metrics.append(result["person_metrics"])
        all_coauthors.append(result["coauthor_df"])
        drop_summary_rows.append({
            "repo": full_name,
            **{f"bots_dropped_{k}": v for k, v in result["bot_drop_counts"].items()},
            **result["vendor_stats"],
        })

    divergence_df = pd.DataFrame(divergence_rows)
    flags_df = pd.DataFrame(flag_rows)
    drop_df = pd.DataFrame(drop_summary_rows)
    band_info = candidates[["full_name", "band", "group", "sample_rank"]].rename(columns={"full_name": "repo"})

    repo_level = flags_df.merge(
        divergence_df[["repo", "n_contributors_hackrep", "roster_size_fallback","diff_roster_minus_hackrep", "meaningful_divergence"]], on="repo", how="left")
    repo_level = repo_level.merge(drop_df, on="repo", how="left")
    repo_level = repo_level.merge(band_info, on="repo", how="left")
    divergence_df = divergence_df.drop(columns=["band"], errors="ignore")

    # Drop rows that are fully empty/all-zero
    # 0 commits, PRs, issues, empty roster
    
    # safety net for future runs/datasets
    truly_empty_mask = (
        (repo_level["n_prs"] == 0) & (repo_level["n_issues"] == 0)
        & (repo_level["roster_size_fallback"].fillna(0) == 0)
        & (divergence_df.set_index("repo").reindex(repo_level["repo"])["n_commits"].fillna(0).values == 0)
    )
    n_dropped_empty = int(truly_empty_mask.sum())
    if n_dropped_empty:
        print(f"Dropped {n_dropped_empty} fully-empty repo row(s) from reports: {list(repo_level.loc[truly_empty_mask, 'repo'])}")
    empty_repos = set(repo_level.loc[truly_empty_mask, "repo"])
    repo_level = repo_level.loc[~truly_empty_mask].reset_index(drop=True)
    divergence_df = divergence_df.loc[~divergence_df["repo"].isin(empty_repos)].reset_index(drop=True)

    divergence_df.to_csv(config.OUTPUT_DIR / "roster_divergence_report.csv", index=False)
    repo_level.to_csv(config.OUTPUT_DIR / "repo_level_summary.csv", index=False)

    if all_person_metrics:
        pd.concat(all_person_metrics, ignore_index=True).to_csv(config.OUTPUT_DIR / "all_person_metrics.csv", index=False)
    if all_coauthors:
        pd.concat(all_coauthors, ignore_index=True).to_csv(config.OUTPUT_DIR / "all_coauthors.csv", index=False)

    summary = tally.summarize(repo_level)
    report_text = tally.render_report(summary, n_nominal_sample=len(candidates))
    print(report_text)
    print()
    print(f"Vendored file-rows dropped: {int(drop_df['commit_files_rows_dropped'].sum() + drop_df['pull_files_rows_dropped'].sum())}")
    n_extreme_span = int((divergence_df["span_ratio_vs_duration"].fillna(0) > 30).sum())
    print(f"Repos where mined commit history spans >30x the HackRep duration: {n_extreme_span} / {len(divergence_df)}")


if __name__ == "__main__":
    main()
