# Vendored/auto-generated file detection & removal
# Scans filenames/paths across all repos before writing any patterns


import pandas as pd

VENDORED_DIR_NAMES = {
    "node_modules", "venv", ".venv", "virtualenv", "env", "site-packages",
    "vendor", "_vendor", "bower_components", "packages-lock",

    "__pycache__", ".pytest_cache", ".mypy_cache", ".tox", ".eggs",

    "dist", "build", "out", "target", ".next", ".nuxt", ".angular",
    "_internal",

    ".expo", ".cache", ".parcel-cache", ".turbo", ".nx", ".gradle", ".m2",
    ".terraform", ".serverless",

    ".idea", ".vscode", ".vs", ".settings", "nbproject",

    "Pods", "DerivedData",

    ".dist-info", ".egg-info",

    "discovery_cache"
}

VENDORED_EXACT_BASENAMES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "npm-shrinkwrap.json",
    "Pipfile.lock", "poetry.lock", "uv.lock", "Gemfile.lock", "composer.lock",
    "Cargo.lock", "mix.lock", "packages.lock.json", "go.sum",

    ".DS_Store", "Thumbs.db", "desktop.ini",

    "INSTALLER", "WHEEL", "METADATA", "RECORD", "top_level.txt", "py.typed",
    "direct_url.json", "entry_points.txt", "SOURCES.txt", "PKG-INFO",

    "_version.js", "_version.d.ts"
}

VENDORED_EXTENSIONS = {"pyc", "pyo", "pyd", "class", "o", "obj", "so", "dll", "exe", "dylib", "pdb"}

VENDORED_SUFFIXES = (".map",) 


def is_vendored_path(filename) -> bool:
    if pd.isna(filename):
        return False
    filename = str(filename)
    parts = filename.split("/")
    if any(p in VENDORED_DIR_NAMES for p in parts[:-1]):
        return True
    basename = parts[-1]
    if basename in VENDORED_EXACT_BASENAMES:
        return True
    if any(filename.endswith(suf) for suf in VENDORED_SUFFIXES):
        return True
    if "." in basename:
        ext = basename.rsplit(".", 1)[-1].lower()
        if ext in VENDORED_EXTENSIONS:
            return True
    return False


def filter_vendored_files(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if df is None or df.empty or "filename" not in df.columns:
        return df, {"n_rows_dropped": 0, "additions_dropped": 0, "deletions_dropped": 0}

    mask = df["filename"].apply(is_vendored_path)
    dropped = df.loc[mask]
    stats = {
        "n_rows_dropped": int(mask.sum()),
        "additions_dropped": int(pd.to_numeric(dropped.get("additions"), errors="coerce").fillna(0).sum()) if "additions" in df.columns else 0,
        "deletions_dropped": int(pd.to_numeric(dropped.get("deletions"), errors="coerce").fillna(0).sum()) if "deletions" in df.columns else 0,
    }
    return df.loc[~mask].copy(), stats
