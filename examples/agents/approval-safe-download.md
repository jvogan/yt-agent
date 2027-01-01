# Approval-Safe Download

Use this opt-in recipe when your team requires a confirmation step before any file write. The agent previews every download with `--dry-run` and stops until the operator approves.

## Prompt

```text
Search YouTube for "lofi hip hop" with yt-agent and summarize the top 6 results. After I pick results, show a dry-run preview of those downloads. Do not download anything until I approve the preview.
```

## Command sequence

```bash
yt-agent search "lofi hip hop" --limit 6 --output json
yt-agent grab "lofi hip hop" --select 2,4 --dry-run --output json
# stop here until the operator approves the preview
yt-agent grab "lofi hip hop" --select 2,4 --quiet --output json
```

## What each step does

- `search --output json` returns the result set to summarize.
- `grab --dry-run --output json` lists the resolved targets and writes no files.
- The final `grab --quiet --output json` downloads only the approved selection and returns one JSON result.

## Notes

- If the operator gives exact URLs, use `download URL --dry-run --output json` instead of `grab`.
- Search results can change between calls. If the preview and the final run must match exactly, pass the `webpage_url` values from the preview to `download`.
- If exit code `7` occurs, another mutation holds the lock. Wait, then retry.
