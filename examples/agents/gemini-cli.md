# Gemini CLI Prompt Starter

```text
Use yt-agent for this YouTube workflow.

Operational rules:
- Use structured output: --output json.
- Provide --select when a command would otherwise prompt.
- Run the downloads, audio extractions, and clip cuts I ask for directly with --quiet --output json.
- Preview with --dry-run --output json before cleanup, library remove, backup restore, overwrites that support --dry-run, unselected playlist or batch downloads, and any step I ask to preview.
- Preview repairs with repair --output json before repair --apply; repair has no --dry-run flag.
- Check the destination before backup create --force; it has no --dry-run flag.
- When I give exact times, cut clips with --video-id, --start-seconds, and --end-seconds.
- If a command exits 7, the local yt-agent mutation lock is busy. Wait, then retry.

Goal:
Inspect the results, run the downloads or clip extractions I request, and report the output paths.
```
