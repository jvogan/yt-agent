# Playlist Curator

Use this recipe to inspect a playlist and download a chosen subset.

## Prompt

```text
List the entries in this playlist with yt-agent, then download entries 1, 3, and 5 as mp3 audio.
```

## Command sequence

```bash
yt-agent info "PLAYLIST_URL" --entries --output json
yt-agent download "PLAYLIST_URL" --select 1,3,5 --audio --quiet --output json
```

## Notes

- `info --entries --output json` returns one row per entry with `video_id`, `title`, `duration`, and `webpage_url`.
- `--select 1,3,5` uses the 1-based positions from that list.
- To download a whole playlist without `--select`, run `download "PLAYLIST_URL" --dry-run --output json` first and check the resolved target count.
- Entries already in the download archive appear under `skipped` in the JSON payload.
