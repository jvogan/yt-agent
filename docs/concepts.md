# Concepts

This document explains what `yt-agent` stores locally and how the major workflows fit together.

## Local state

- Config: `~/.config/yt-agent/config.toml`
- Archive: `~/.local/share/yt-agent/archive.txt`
- Manifest: `~/.local/share/yt-agent/downloads.jsonl`
- Catalog: `~/.local/share/yt-agent/catalog.sqlite`
- Operation lock: `~/.local/share/yt-agent/operation.lock`
- Download root: `~/Media/YouTube`
- Clips root: `~/Media/YouTube/_clips`

The manifest is an append-only audit trail. The SQLite catalog is the query layer for `library`, `clips search`, and the TUI.

## Config precedence

Runtime settings load from `config.toml` first, then apply these environment-variable overrides when set:

- `YT_AGENT_DOWNLOAD_ROOT` overrides `download_root`
- `YT_AGENT_AUDIO_FORMAT` overrides `audio_format`
- `YT_AGENT_DEFAULT_MODE` overrides `default_mode`
- `YT_AGENT_LANGUAGES` overrides `subtitle_languages`

Unset variables do nothing. Set variables take precedence over TOML. Invalid override values fail config loading the same way invalid TOML values do.

## What `download` and `grab` do

- Resolve video or playlist targets through `yt-dlp`
- Download media into organized channel/date paths
- Use the archive file to avoid re-downloading known items
- Append a manifest row only after a successful download
- Trigger best-effort indexing for downloaded items

Use `--audio` for audio-only downloads and `--fetch-subs` when subtitle sidecars matter for later transcript search. Use `--output-dir PATH` to write one invocation somewhere other than `download_root`.

## What `index refresh` and `index add` do

- Rebuild or extend the local SQLite catalog
- Read `.info.json` sidecars for metadata and chapters
- Detect existing local subtitle sidecars next to media files
- Fetch missing subtitles only when `--fetch-subs` is enabled

`index refresh` replays the manifest. `index add` is the ad hoc path for indexing a remote video or playlist without downloading it first.

## Transcript and chapter search

`clips search` is deterministic.

- Chapter matches come from native chapter data in `.info.json`
- Transcript matches come from indexed subtitle segments
- Manual subtitles are preferred over auto-generated subtitles
- Search quality depends on what metadata and subtitle sidecars exist locally or can be fetched

## Clip extraction

`clips grab` prefers local media and uses `ffmpeg` when possible.

- `fast` mode tries to avoid re-encoding when it can
- `accurate` mode re-encodes the selected interval
- `--remote-fallback` uses `yt-dlp --download-sections` if local media is missing
- If you already know the exact span, you can skip result IDs and use `--video-id`, `--start-seconds`, and `--end-seconds`

## Output modes

Commands support:

- `--output table` for default human-friendly terminal output
- `--output json` for structured automation
- `--output plain` for lightweight text/TSV-style output

For agents and scripts, prefer `json`.

## Mutation safety

Many mutating commands support these flags for unattended use; check the command help for availability:

- `--dry-run` reports the plan without writing files or changing the catalog
- `--quiet` suppresses progress output

Run explicitly requested downloads, clips, and indexing directly. Preview destructive or broad operations with `--dry-run` first: `cleanup`, `library remove`, `backup restore`, overwrites that support `--dry-run`, and playlist or batch downloads not narrowed with `--select`. Preview repairs with `repair --output json` before `repair --apply`; `repair` has no `--dry-run`. Check the destination before `backup create --force`, which also has no `--dry-run`.

Mutating commands also serialize through a local operation lock. If another mutation is already running, the next mutation exits with code `7`.

## Non-interactive selection

Prompt-based selection is still the default for humans, but these commands also accept `--select`:

- `yt-agent pick ... --select 1,3`
- `yt-agent grab ... --select 1,3`
- `yt-agent download PLAYLIST_URL --select 1,3`

This is the recommended path for coding agents and scripts.

## Download flags

- `--audio` downloads audio only
- `--audio-codec` sets the extracted audio codec in `--audio` mode: `mp3` (default), `m4a`, `opus`, `flac`, `wav`, or `best`
- `--audio-quality` sets yt-dlp audio quality in `--audio` mode: VBR `0` (best) to `10`, or a bitrate such as `320K`
- `--output-dir PATH` overrides the download root for one invocation
- `--fetch-subs` saves subtitle files alongside media during download or indexing
- `--auto-subs` includes auto-generated subtitles (requires `--fetch-subs`)
- `--from-file FILE` reads URLs or IDs from a text file

## TUI expectations

The TUI is a paged catalog browser with a small set of actions. See [tui.md](tui.md) for key bindings.

- Browses indexed videos 50 rows per page, with database-backed search across title, channel, and video ID
- Opens local media through the platform launcher
- Copies a video ID for a clip-search workflow
- Adds a persistent download job to the queue; run it with `yt-agent queue run-next`
- Clip extraction, curation, sync, and maintenance stay in the CLI

## Clip result IDs

Clip result IDs such as `transcript:12` or `chapter:3` are for immediate use after search. A catalog rebuild or reindex can assign them to different hits, so store `--video-id`, `--start-seconds`, and `--end-seconds` when you need a durable reference.
