# Clip Hunter

Use this recipe to turn transcript or chapter moments into clip files.

## Prompt

```text
Refresh the local yt-agent catalog with subtitles, search transcript hits for "keyboard shortcut", and cut the best match with 2 seconds of padding before and 3 seconds after.
```

## Command sequence

```bash
yt-agent index refresh --fetch-subs --quiet --output json
yt-agent clips search "keyboard shortcut" --source transcript --output json
yt-agent clips show transcript:12 --output json
yt-agent clips grab transcript:12 --padding-before 2 --padding-after 3 --quiet --output json
```

The `clips grab` JSON payload reports the output path, the final start and end offsets, and whether the cut used local media or a remote section download.

To check the span before writing a file, add `--dry-run` to `clips grab`. To snap the bounds to nearby silence, use `clips smart transcript:12 --output json` instead.

## Durable alternative

Clip result IDs change after a catalog rebuild. If you already know the exact span, use explicit coordinates:

```bash
yt-agent clips grab --video-id VIDEO_ID --start-seconds 12.5 --end-seconds 18.0 --mode accurate --quiet --output json
```
