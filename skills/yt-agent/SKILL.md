---
name: yt-agent
description: >-
  Run YouTube work from the terminal with the yt-agent CLI, a wrapper around
  yt-dlp. Use it for any YouTube task: search videos, download videos or
  playlists, extract audio as mp3, m4a, opus, flac, or wav, inspect formats,
  record live streams, fetch subtitles, export or generate transcripts, find
  and cut clips, index a local catalog, sync channels and playlists, queue
  jobs, tag and bookmark videos, and verify, repair, or back up the library.
---

# yt-agent

`yt-agent` (0.4.0 source version) is a terminal CLI built on `yt-dlp`. It downloads YouTube media
into an organized local tree, records each download in an append-only manifest, and indexes
metadata, chapters, transcripts, and comments into a SQLite FTS5 catalog that you can search and
clip from. It accepts YouTube URLs and YouTube video IDs only.

## Install

```bash
uv tool install git+https://github.com/jvogan/yt-agent
yt-agent --version
```

This skill describes the unreleased 0.4.0 command surface. Until 0.4.0 is published,
install from source as shown above; `uv tool install yt-agent` currently installs 0.3.0
and lacks the new commands and audio flags. Check `yt-agent --version` before using them.

Install the runtime tools:

```bash
brew install yt-dlp ffmpeg                                          # macOS
python3 -m pip install -U yt-dlp && sudo apt-get install -y ffmpeg  # Linux
```

| Tool | Status | Used for |
|---|---|---|
| `yt-dlp` | Required, `2026.12.12` or later | Search, metadata, downloads, subtitles, live recording |
| `ffmpeg` | Required for media work | Audio extraction, clips, smart clips, previews, local transcripts |
| `ffprobe` | Optional | `verify --deep` media checks |
| `mpv` | Optional | Preferred player for `play` and `open`, including clip timestamps |
| `whisper-cli` | Optional | `transcripts generate` |
| `fzf` | Optional | Interactive multi-select for human use |

Check the setup:

```bash
yt-agent doctor --deep --output json
```

`doctor --deep` compares the installed `yt-dlp` against the minimum safe version
`2026.12.12` and reports `ffprobe`, Node or Deno, `whisper-cli`, and PO-token provider status.

## Execution rules

- Add `--output json` to every command whose output you parse.
- Pass `--select 1,3` on `pick`, `grab`, and playlist `download` so those commands never prompt.
- Run explicitly requested downloads, audio extractions, clip cuts, indexing, curation, and queue
  additions directly with `--output json`. Add `--quiet` only on commands that accept it
  (`download`, `grab`, `index`, `clips grab`, `sync run`, `cleanup`); commands such as `curate`
  and `queue add` do not accept `--quiet` or `--select`.
- Preview first with `--dry-run --output json` before running the real command for these cases:
  - `cleanup`, `library remove`, and `backup restore`
  - commands with `--force` that support `--dry-run` (such as `transcripts generate` and
    `preview contact-sheet`), because `--force` overwrites existing output
  - playlist, channel, `--from-file`, or `sync run --download` work that the user has not
    narrowed to specific items
  - any request where the user asks to see a preview
- Two preview exceptions do not accept `--dry-run`:
  - `repair` previews when you omit `--apply` (`yt-agent repair --output json`); pass `--apply`
    only after checking the plan.
  - `backup create --force` has no `--dry-run` flag; verify the destination path before
    overwriting it.
- Mutating commands share one local lock. Exit code `7` means another mutation holds it: wait,
  then retry. Do not start a second mutation in parallel.
- Clip result IDs such as `transcript:12` and `chapter:3` change when the catalog is rebuilt. Use
  them right after `clips search`. For a durable reference, use `--video-id`, `--start-seconds`,
  and `--end-seconds`.
- In JSON mode, success payloads go to `stdout` and error envelopes go to `stderr`.

## Diagnostics and metadata

| Command | Purpose | Key flags |
|---|---|---|
| `doctor` | Check tools, versions, and data paths | `--deep` |
| `search QUERY` | Search YouTube | `--limit` |
| `pick QUERY` | Search and return selected URLs without downloading | `--select`, `--limit` |
| `info TARGET` | Show normalized video or playlist metadata | `--entries` lists playlist items |
| `formats TARGET` | List one video's formats and the reviewed selector presets | none |

## Downloads and audio

`download TARGET...` takes URLs, playlist URLs, or video IDs. `grab QUERY` searches, selects, and
downloads in one call. Both write into channel and date folders under the download root, skip
IDs that are already in the archive, append a manifest row per success, and index each new item.

| Flag | Commands | Effect |
|---|---|---|
| `--select 1,3` | both | Choose search results or playlist entries by 1-based index |
| `--from-file FILE` | `download` | Read one URL or ID per line; blank lines and `#` comments are skipped |
| `--audio` | both | Download audio only |
| `--audio-codec TEXT` | both | Audio codec in audio mode: `mp3` (default), `m4a`, `opus`, `flac`, `wav`, `best` |
| `--audio-quality TEXT` | both | Audio quality in audio mode: VBR `0` (best) to `10`, or a bitrate such as `320K` |
| `--output-dir PATH` | both | Use `PATH` as the download root for this run only |
| `--fetch-subs` | both | Save subtitle sidecars for later transcript search |
| `--auto-subs` | both | Include auto-generated subtitles; requires `--fetch-subs` |
| `--sponsorblock` | both | Mark SponsorBlock segments as chapters; media stays intact |
| `--sponsorblock-remove` | both | Cut SponsorBlock segments out of the media |
| `--events-jsonl PATH` | both | Append lifecycle events such as `download.completed` to a JSONL file |
| `--dry-run` | both | Resolve targets and report the plan without writing files |
| `--quiet` | both | Suppress progress output |

`--audio-codec` and `--audio-quality` require `--audio` unless `default_mode = "audio"` is set
in `config.toml` (or `YT_AGENT_DEFAULT_MODE=audio`); otherwise the command exits with code `4`.
Commands that read local media by catalog ID (`clips`, `preview`, `transcripts generate`,
`play`, `tui`) validate paths against `download_root`, so set `YT_AGENT_DOWNLOAD_ROOT` or
`download_root` in `config.toml` when using them on a custom `--output-dir`.

```bash
# One video, as requested
yt-agent download "https://www.youtube.com/watch?v=VIDEO_ID" --quiet --output json

# Audio extraction into a custom folder
yt-agent download VIDEO_ID --audio --audio-codec m4a --audio-quality 0 \
  --output-dir ~/Music/YouTube --quiet --output json

# Search, then download the first result as 320K mp3
yt-agent search "QUERY" --limit 8 --output json
yt-agent grab "QUERY" --select 1 --audio --audio-quality 320K --quiet --output json

# Chosen playlist entries
yt-agent info "PLAYLIST_URL" --entries --output json
yt-agent download "PLAYLIST_URL" --select 1,3,5 --fetch-subs --quiet --output json

# Batch file: preview the resolved targets, then run
yt-agent download --from-file targets.txt --dry-run --output json
yt-agent download --from-file targets.txt --quiet --output json
```

## Playback and live streams

| Command | Purpose | Key flags |
|---|---|---|
| `play REFERENCE` / `open REFERENCE` | Launch a local file, catalog video ID, clip result ID, or YouTube URL | `--dry-run` shows the resolved target and launcher |
| `live record TARGET` | Record a live or scheduled stream, then add it to the manifest and catalog | `--live-from-start` (default), `--from-now`, `--wait-seconds` (0-86400), `--dry-run` |

`play` and `open` use `mpv` when it is installed and fall back to the system opener.

## Indexing, clips, and transcripts

| Command | Purpose | Key flags |
|---|---|---|
| `index refresh` | Rebuild the catalog from the manifest and local sidecars | `--fetch-subs`, `--auto-subs`, `--lang`, `--dry-run`, `--quiet` |
| `index add TARGET` | Index a remote video or playlist without downloading media | `--fetch-subs`, `--auto-subs`, `--lang`, `--dry-run`, `--quiet` |
| `clips search QUERY` | Search transcript and chapter text | `--source transcript\|chapters\|all`, `--channel`, `--lang`, `--limit` |
| `clips show RESULT_ID` | Show one hit with surrounding context and a timestamp URL | none |
| `clips grab RESULT_ID` | Cut a clip from a search hit | `--padding-before`, `--padding-after`, `--mode fast\|accurate`, `--remote-fallback`, `--dry-run`, `--quiet` |
| `clips grab --video-id ID --start-seconds S --end-seconds E` | Cut a clip from explicit times | same as the preceding row |
| `clips smart RESULT_ID` | Snap clip bounds to nearby silence, then cut | `--window`, `--noise-db`, `--min-silence`, `--mode`, `--dry-run` |
| `transcripts export VIDEO_ID` | Write an indexed track as `txt`, `md`, `json`, `vtt`, or `srt` | `--format`, `--dest`, `--lang`, `--no-timestamps`, `--chapters` |
| `transcripts generate VIDEO_ID` | Transcribe local media with `whisper-cli` and index the result | `--model PATH` (required), `--lang`, `--dest`, `--force`, `--dry-run` |
| `comments index VIDEO_ID` | Fetch and index up to `--limit` comments (1-1000) | `--limit`, `--dry-run` |
| `comments search QUERY` | Search indexed comments | `--limit` |
| `preview contact-sheet VIDEO_ID` | Build a frame grid and an optional GIF from local media | `--frames`, `--columns`, `--width`, `--gif`, `--dest`, `--force`, `--dry-run` |

`index refresh` and `index add` reuse local sidecars and fetch subtitles only with
`--fetch-subs`. By default, `clips grab` cuts local media with `ffmpeg`. When you pass
`--remote-fallback`, `clips grab` extracts the requested section directly from YouTube through
`yt-dlp --download-sections` instead of cutting local media.

```bash
yt-agent index refresh --fetch-subs --quiet --output json
yt-agent clips search "keyboard shortcut" --source transcript --output json
yt-agent clips show transcript:12 --output json
yt-agent clips grab transcript:12 --padding-before 2 --padding-after 3 --quiet --output json
yt-agent clips grab --video-id VIDEO_ID --start-seconds 12.5 --end-seconds 18.0 \
  --mode accurate --quiet --output json
yt-agent transcripts export VIDEO_ID --format srt --dest transcript.srt
```

## Library, curation, sync, queue, and stats

| Command | Purpose | Key flags |
|---|---|---|
| `library stats` / `channels` / `playlists` | Catalog counts, channel list, playlist list | none |
| `library list` / `library search QUERY` | List or search catalog rows | `--channel`, `--playlist`, `--has-transcript`, `--has-chapters`, `--limit` |
| `library show VIDEO_ID` | Chapters, subtitle tracks, and transcript preview | none |
| `library remove VIDEO_ID...` | Delete catalog rows; media files stay on disk | `--dry-run` |
| `curate set VIDEO_ID` / `curate clear VIDEO_ID` | Set or clear a note and a 1-5 rating | `--note`, `--rating`, `--dry-run` |
| `curate tag VIDEO_ID TAG` | Add a tag, or remove it with `--remove` | `--remove`, `--dry-run` |
| `curate collection-create NAME` / `collection-video ID VIDEO_ID` / `collection-delete ID` | Manage collections and membership | `--description`, `--remove`, `--dry-run` |
| `curate bookmark VIDEO_ID SECONDS` / `bookmark-remove ID` | Manage timestamp bookmarks | `--label`, `--note`, `--dry-run` |
| `curate show [VIDEO_ID]` / `curate search QUERY` | List or search notes, tags, collections, and bookmarks | none |
| `sync add NAME URL` / `sync remove NAME` / `sync list` | Manage saved channel and playlist sources | `--kind channel\|playlist` |
| `sync run [NAME...]` | Process videos not seen in earlier runs | `--latest N`, `--since YYYY-MM-DD`, `--index/--no-index`, `--download`, `--dry-run`, `--quiet` |
| `queue add OP TARGET` | Queue a `download`, `index`, or `sync` job | `--audio`, `--fetch-subs`, `--auto-subs`, `--lang`, `--max-retries`, `--dry-run` |
| `queue list` / `queue show ID` | Inspect jobs | `--status` |
| `queue cancel ID` / `queue retry ID` | Cancel a pending or failed job, or retry a failed or canceled job | `--dry-run` |
| `queue run-next` | Run the next job in the foreground | `--dry-run` |
| `stats refresh [VIDEO_ID...]` | Store current public view, like, and comment counts | `--limit` (1-100), `--dry-run` |
| `stats show VIDEO_ID` / `stats trends [VIDEO_ID...]` | Show count history or the latest deltas | `--limit` |

The queue has no daemon. `queue run-next` runs one job, so call it once per job or from a
scheduler.

## Verification, backup, and maintenance

| Command | Purpose | Key flags |
|---|---|---|
| `verify` | Read-only check of manifest, archive, catalog, sidecars, and media | `--deep` runs `ffprobe` on each media file |
| `repair` | Preview fixes to derived state; `--apply` writes them and never deletes media | `--apply` |
| `backup create DEST` | Write a versioned JSON backup of catalog content, comments, and curation | `--force` |
| `backup restore SRC` | Validate a backup and restore it atomically | `--dry-run` |
| `export` | Export catalog rows to JSON or CSV; stdout when `--dest` is absent | `--dest`, `--format json\|csv`, `--limit` |
| `import SRC` | Merge a JSON file created by `export` | `--dry-run` |
| `history` | List recent downloads from the manifest | `--limit`, `--channel` |
| `cleanup` | Remove orphaned subtitle caches, empty channel folders, and `.part` files | `--dry-run`, `--quiet` |
| `config init` / `config path` / `config validate` | Write, locate, or check `config.toml` | `--force`, `--config` |
| `completions install` / `completions show` | Install or print shell completion | `--shell` |
| `tui` | Open the Textual catalog browser | `--config` |

Backups exclude media files, the manifest, the archive, queue jobs, and saved sync sources.

```bash
yt-agent verify --deep --output json
yt-agent repair --output json
yt-agent repair --apply --output json
yt-agent cleanup --dry-run --output json
yt-agent cleanup --quiet --output json
yt-agent backup create catalog-backup.json --output json
```

## JSON contract

Read commands accept `--output table|json|plain`. Collection reads return a JSON array, and
detail reads return a JSON object. Video rows use `video_id` and `webpage_url`; catalog rows add
`output_path` for the local media file.

`download`, `grab`, `index`, `clips grab`, `library remove`, `cleanup`, `export` (with `--dest`),
`import`, and `transcripts export` (with `--dest`) return the shared mutation envelope with these
fields:

- `schema_version`
- `command`
- `status`: `ok`, `partial`, `noop` (nothing changed, or a dry run), or `error`
- `summary`
- `warnings`
- `errors`

Other `--output json` commands — including `curate`, `queue`, `sync`, `backup`, `repair`,
`verify`, `play`/`open`, `live record`, and `preview` — return command-specific structured JSON
objects.

Error envelopes on `stderr` contain `schema_version`, `status`, `exit_code`, `error_type`, and
`message`.

| Exit code | Meaning | Response |
|---|---|---|
| `0` | Success | Continue |
| `3` | Missing dependency | Install `yt-dlp` or `ffmpeg`, then rerun `doctor --deep` |
| `4` | Invalid input | Fix the URL, ID, selection, or flag value |
| `5` | Invalid config | Run `yt-agent config validate` |
| `6` | External tool failure | Read `stderr`; update `yt-dlp` and retry |
| `7` | Mutation lock busy | Wait for the other mutation to finish, then retry |
| `8` | Storage or database error | Check permissions and free space on the state and media paths |
| `130` | Interrupted | Rerun the command |

## Local state

| Item | Default path |
|---|---|
| Config | `~/.config/yt-agent/config.toml` |
| Archive, manifest, catalog, lock | `~/.local/share/yt-agent/` (`archive.txt`, `downloads.jsonl`, `catalog.sqlite`, `operation.lock`) |
| Media | `~/Media/YouTube` |
| Clips | `~/Media/YouTube/_clips` |

Windows uses `%APPDATA%` and `%LOCALAPPDATA%`. Run `yt-agent config path --output json` to print
the active paths. The environment variables `YT_AGENT_DOWNLOAD_ROOT`, `YT_AGENT_AUDIO_FORMAT`,
`YT_AGENT_DEFAULT_MODE`, and `YT_AGENT_LANGUAGES` override the matching config keys.

## Repository docs

The `yt-agent` source repository holds the full guides:

- `docs/command-reference.md`: every command and flag
- `docs/agent-workflows.md`: JSON payload fields and repository-instruction templates
- `docs/recipes.md`: copy-paste command sequences
- `docs/troubleshooting.md`: fixes by exit code and symptom
- `examples/agents/`: prompt starters for Codex, Claude Code, Gemini CLI, Antigravity, and opencode
