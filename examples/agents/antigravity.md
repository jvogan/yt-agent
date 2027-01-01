# Antigravity Prompt Starter

```text
Use yt-agent as the execution layer for this YouTube task.

Rules:
- Add --output json to every command whose output you parse.
- Pass --select to pick, grab, and playlist download so no command prompts.
- Run the downloads, audio extractions, clip cuts, indexing, curation, and queue additions I ask for directly with --quiet --output json.
- Run --dry-run --output json first for cleanup, library remove, repair --apply, backup restore, any --force overwrite, playlist or batch downloads I have not narrowed with --select, and any step I ask to preview.
- Use clip result IDs such as transcript:12 right after clips search. For exact spans, use --video-id, --start-seconds, and --end-seconds.
- On exit code 7, wait for the other yt-agent mutation to finish, then retry.

Flow:
inspect -> run the requested command -> report output paths and any warnings
```

To load the full command contract, install [skills/yt-agent/SKILL.md](../../skills/yt-agent/SKILL.md) as an Antigravity skill.
