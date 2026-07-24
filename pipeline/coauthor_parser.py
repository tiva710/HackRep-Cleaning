# Parse "Co-authored-by:" trailers out of commit messages.
# Bot co-authors are filtered out here too 

import re
import pandas as pd
from bot_filter import is_bot_login

_TRAILER_RE = re.compile(r"co-authored-by:\s*(?P<name>[^<\r\n]+?)\s*(?:<(?P<email>[^>\r\n]+)>)?\s*$", re.IGNORECASE | re.MULTILINE)


def extract_coauthors(message: str) -> list[dict]:
    if not isinstance(message, str) or not message:
        return []
    out = []
    for m in _TRAILER_RE.finditer(message):
        name = (m.group("name") or "").strip()
        email = (m.group("email") or "").strip() or None
        if name:
            out.append({"name": name, "email": email})
    return out


def build_email_login_map(commits_df: pd.DataFrame) -> dict:
    # Build from a repo's commits.csv w/author & committer 
    email_login = {}
    for email_col, login_col in [("author_email", "author_login"), ("committer_email", "committer_login")]:
        if email_col not in commits_df.columns or login_col not in commits_df.columns:
            continue
        pairs = commits_df[[email_col, login_col]].dropna()
        for email, login in pairs.itertuples(index=False):
            email = str(email).strip().lower()
            login = str(login).strip()
            if email and login and email not in email_login:
                email_login[email] = login
    return email_login


def build_coauthor_table(repo: str, commits_df: pd.DataFrame) -> pd.DataFrame:
    email_login = build_email_login_map(commits_df)
    rows = []
    for sha, message in zip(commits_df.get("sha", []), commits_df.get("message", [])):
        for coauthor in extract_coauthors(message):
            email = (coauthor["email"] or "").strip().lower() or None
            resolved_login = email_login.get(email) if email else None
            if is_bot_login(resolved_login) or is_bot_login(coauthor["name"]):
                continue
            rows.append({
                "repo": repo,
                "sha": sha,
                "coauthor_name": coauthor["name"],
                "coauthor_email": coauthor["email"],
                "resolved_login": resolved_login,
                "login_resolved": resolved_login is not None,
            })
    return pd.DataFrame(rows, columns=[
        "repo", "sha", "coauthor_name", "coauthor_email", "resolved_login", "login_resolved",
    ])
