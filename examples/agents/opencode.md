# opencode Prompt Starter

```text
When the task involves YouTube search, downloads, audio extraction, playlist curation, catalog indexing, transcript search, or clip extraction, use yt-agent.

Contract:
- Parse JSON output from --output json.
- Use --select for non-interactive selection.
- Run requested downloads, audio extractions, clip cuts, and indexing directly with --quiet --output json.
- Use --dry-run --output json first for cleanup, library remove, backup restore, overwrites that support --dry-run, unselected playlist or batch downloads, and any step I ask to preview.
- Preview repairs with repair --output json before repair --apply; repair has no --dry-run flag.
- Check the destination before backup create --force; it has no --dry-run flag.
- Treat clip search result IDs as short-lived.
- Handle exit code 7 as a busy lock: wait, then retry.

Summarize what each command wrote, including output paths and skipped items.
```
