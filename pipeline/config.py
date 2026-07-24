# Pipeline config

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "raw_data"
CANDIDATES_CSV = RAW_DATA_DIR / "team_candidates_final.csv"
OUTPUT_DIR = PROJECT_ROOT / "output"
CLEANED_DIR = OUTPUT_DIR / "cleaned"

ROSTER_DIVERGENCE_THRESHOLD = 1  


BOT_SUFFIX_PATTERN = r"\[bot\]$" 
BOT_LOGIN_DENYLIST = {
    "greenkeeperio-bot",
    "greenkeeper[bot]",
    "codecov-commenter",
    "allcontributors",
    "web-flow",
    "renovate-bot",
    "snyk-bot",
    "gitcoinbot",
    "gitter-badger",
    "imgbotapp"
}

BEHAVIORAL_FILES = {
    "commits": ("commits.csv", ["author_login"], ["committer_login"]),
    "commit_files": ("commit_files.csv", [], []),
    "commit_weekly_stats": ("commit_weekly_stats.csv", ["contributor_login"], []),
    "pulls": ("pulls.csv", ["user_login"], ["merged_by_login"]),
    "pull_reviews": ("pull_reviews.csv", ["reviewer_login"], []),
    "pull_review_comments": ("pull_review_comments.csv", ["user_login"], []),
    "pull_issue_comments": ("pull_issue_comments.csv", ["user_login"], []),
    "pull_commits": ("pull_commits.csv", ["author_login"], []),
    "pull_files": ("pull_files.csv", [], []),
    "issues": ("issues.csv", ["user_login"], []),
    "issue_comments": ("issue_comments.csv", ["user_login"], []),
    "issue_reactions": ("issue_reactions.csv", ["user_login"], [])
}