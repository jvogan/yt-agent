# Library Curator

Use this recipe to summarize, audit, and prune the local catalog. Catalog removal leaves media files on disk.

## Prompt

```text
Use yt-agent to summarize my catalog by channel and playlist, find likely duplicates, and remove the duplicate catalog rows after showing me a dry-run preview.
```

## Command sequence

```bash
yt-agent library stats --output json
yt-agent library channels --output json
yt-agent library playlists --output json
yt-agent library search "ambient mix" --output json
yt-agent library remove abc123def45 def123abc45 --dry-run --output json
# check the removed and not_found lists in the preview, then apply
yt-agent library remove abc123def45 def123abc45 --output json
```

## Notes

- `library remove` deletes catalog rows only. Media files stay in the download root.
- To inspect one row in detail, run `library show VIDEO_ID --output json`.
- To tag or rate rows instead of removing them, use `curate tag VIDEO_ID TAG` and `curate set VIDEO_ID --rating 1`.
- If the catalog is empty, run `yt-agent index refresh --output json` first.
