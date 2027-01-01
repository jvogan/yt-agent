# Codex Prompt Starter

Use this prompt to have Codex run `yt-agent` for a YouTube task.

```text
Use yt-agent for this task.

Rules:
- Add --output json to every command whose output you parse.
- Pass --select to pick, grab, and playlist download so no command prompts.
- Run the downloads, audio extractions, clip cuts, indexing, curation, and queue additions I ask for directly with --output json. Add --quiet only to download, grab, index, clips grab, sync run, and cleanup.
- Run --dry-run --output json first for cleanup, library remove, backup restore, overwrites that support --dry-run, playlist or batch downloads I have not narrowed with --select, and any step I ask to preview.
- Preview repairs with repair --output json before repair --apply; repair has no --dry-run flag.
- Check the destination before backup create --force; it has no --dry-run flag.
- Use clip result IDs such as transcript:12 right after clips search; they change after a catalog rebuild.
- On exit code 7, another yt-agent mutation holds the lock. Wait, then retry.

Task:
Search YouTube for "QUERY", download the top result as m4a audio into ~/Music/YouTube, and report the output path.
```

The task line maps to these commands:

```bash
yt-agent search "QUERY" --limit 5 --output json
yt-agent grab "QUERY" --select 1 --audio --audio-codec m4a --output-dir ~/Music/YouTube --quiet --output json
```

If Codex reads repository instructions, also point it at [skills/yt-agent/SKILL.md](../../skills/yt-agent/SKILL.md).
