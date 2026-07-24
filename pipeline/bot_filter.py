# Bot account detection & removal

import re
import pandas as pd
from config import BOT_SUFFIX_PATTERN, BOT_LOGIN_DENYLIST

_BOT_RE = re.compile(BOT_SUFFIX_PATTERN, re.IGNORECASE)


def _normalize(s: str) -> str:
    return re.sub(r"[\s\-_]+", "", s.lower())


_NORMALIZED_DENYLIST = {_normalize(d) for d in BOT_LOGIN_DENYLIST}


def is_bot_login(login) -> bool:
    if pd.isna(login):
        return False
    login = str(login).strip()
    if not login:
        return False
    if _BOT_RE.search(login):
        return True
    if login.lower() in BOT_LOGIN_DENYLIST:
        return True
    if _normalize(login) in _NORMALIZED_DENYLIST:
        return True
    return False


def strip_bots_from_column(series: pd.Series) -> pd.Series:
    return series.where(~series.apply(is_bot_login), other=pd.NA)


def filter_bot_rows(df: pd.DataFrame, login_cols: list) -> tuple[pd.DataFrame, int]:
    if df.empty or not login_cols:
        return df, 0
    mask = pd.Series(False, index=df.index)
    for col in login_cols:
        if col in df.columns:
            mask |= df[col].apply(is_bot_login)
    dropped = int(mask.sum())
    return df.loc[~mask].copy(), dropped
