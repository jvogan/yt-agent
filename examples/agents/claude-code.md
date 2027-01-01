# Claude Code Prompt Starter

```text
Use yt-agent for YouTube search, downloads, audio extraction, indexing, and clip work.

Constraints:
- Add --output json to every command whose output you parse.
- Pass --select when a command would otherwise prompt.
- Run the downloads, audio extractions, and clip cuts I ask for directly with --quiet --output json.
- Run --dry-run --output json first for cleanup, library remove, backup restore, overwrites that support --dry-run, unselected playlist or batch downloads, and any step I ask to preview.
- Preview repairs with repair --output json before repair --apply; repair has no --dry-run flag.
- Check the destination before backup create --force; it has no --dry-run flag.
- Treat transcript:12 and chapter:3 style clip IDs as short-lived.
- If a mutation exits with code 7, wait for the other yt-agent operation to finish, then retry.

Workflow:
1. If a command fails with exit code 3 or 6, run yt-agent doctor --deep --output json.
2. Search or inspect the targets.
3. Run the requested command with --quiet --output json.
4. Report output paths, skipped items, and warnings from the JSON envelope.
```
