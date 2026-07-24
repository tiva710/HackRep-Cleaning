# patch heuristic to flag whitespace-only file changes

# added/removed line comparison is done per code hunk (they're usually together in the patch)

import re
from collections import Counter
import pandas as pd

_HUNK_HEADER_RE = re.compile(r"^@@")


def _split_hunks(patch: str) -> list:
    hunks = []
    added, removed = [], []
    in_hunk = False
    for line in patch.splitlines():
        if not line:
            continue
        if _HUNK_HEADER_RE.match(line):
            if in_hunk:
                hunks.append((added, removed))
            added, removed = [], []
            in_hunk = True
            continue
        if not in_hunk or line.startswith("\\"):
            continue
        if line.startswith("+++") or line.startswith("---"):
            continue
        if line.startswith("+"):
            added.append(line[1:])
        elif line.startswith("-"):
            removed.append(line[1:])
    if in_hunk:
        hunks.append((added, removed))
    return hunks


def _normalize(line: str) -> str:
    return re.sub(r"\s+", "", line)


def _hunk_is_whitespace_only(added: list, removed: list) -> bool:
    if not added and not removed:
        return True  
    norm_added = [_normalize(l) for l in added]
    norm_removed = [_normalize(l) for l in removed]
    if Counter(norm_added) == Counter(norm_removed):
        return True
    # pure blank-line insertion/deletion
    if all(n == "" for n in norm_added + norm_removed):
        return True
    return False


def is_whitespace_only_patch(patch) -> bool:
    if not isinstance(patch, str) or not patch.strip():
        return False  # (no patch or binary/huge diff)
    hunks = _split_hunks(patch)
    if not hunks:
        return False
    return all(_hunk_is_whitespace_only(added, removed) for added, removed in hunks)


def add_whitespace_flag(df: pd.DataFrame) -> pd.DataFrame:
    if df is None:
        return df
    df = df.copy()
    if df.empty or "patch" not in df.columns:
        df["is_whitespace_only"] = False
        return df
    df["is_whitespace_only"] = df["patch"].apply(is_whitespace_only_patch)
    return df
