# Data-cleaning / filtering pipeline


## To Run: 

Need custom raw_data dir first 

```
cd pipeline
python run_pipeline.py
```

Everything is written to /output 

## Pipeline steps (execution order)

1. **Load** raw per-repo CSVs 
2. **Bot filter** — drops rows whose primary login matches `*[bot]` or a denylist of non-bracket bot accounts. Secondary login columns are blanked & not row-dropped.
3. **Vendor filter + recompute** — drops rows whose path matches a known dependency/build/cache/IDE pattern.
   `commits.csv`/`pulls.csv` additions/deletions/changed_files are then **recomputed from the filtered file lists**. Original totals are preserved in `additions_raw` / `deletions_raw` / `total_changes_raw` / `changed_files_raw` columns. 
4. **Whitespace-only flag**  — adds `is_whitespace_only` to surviving `commit_files.csv`/`pull_files.csv` rows. Comparison is done **per diff hunk**, not across the whole patch. 
5. **Roster construction**  — union of distinct logins across bot & vendor-cleaned `commits.author_login` + `pulls.user_login` +`issues.user_login` 
6. **Divergence check** — cross-checks roster size against HackRep's contributors, flagging repos where `|diff| > 1`
7. **Co-authored-by parsing** — extracts `Co-authored-by:` trailers from commit messages, resolved to a GitHub login 
8. **Roster join / per-person aggregation** — aggregates each behavioral file to one row per (repo, login), then left-joins the full roster. 
9. **Tally report** — counts repos with 0 PRs / 0 issues / both. Tally report is CLI output after a run
