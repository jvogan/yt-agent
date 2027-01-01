# yt-agent

![yt-agent banner](assets/brand/yt-agent-social-preview-github.jpg)

`yt-agent` searches YouTube, downloads video or audio through `yt-dlp`, indexes transcripts and chapters in local SQLite, and cuts clips from the terminal. Coding agents run the same commands with `--output json`, non-interactive `--select` indices, and stable exit codes.

You can also export transcripts, play local media at clip timestamps in `mpv`, and browse the catalog in a Textual TUI. The repository includes prompt starters for Claude Code, Codex, Gemini CLI, Antigravity, and opencode.

This README describes the unreleased 0.4.0 version. Install from the repository to use these commands; the latest PyPI release is 0.3.0.

## Contents

- [Quickstart](#quickstart)
- [Capabilities](#capabilities)
- [How It Works](#how-it-works)
- [Core Workflows](#core-workflows)
- [Interactive TUI](#interactive-tui)
- [Agents and Automation](#agents-and-automation)
- [Screens](#screens)
- [Support Matrix](#support-matrix)
- [Docs and Examples](#docs-and-examples)

## Quickstart

### Install

`yt-agent` requires Python 3.11 or later and `yt-dlp`. Install the CLI with `uv`:

```bash
uv tool install git+https://github.com/jvogan/yt-agent
yt-agent --version
```

With `pipx`, run `pipx install git+https://github.com/jvogan/yt-agent`. For the latest published release, use `uv tool install yt-agent` or `pipx install yt-agent`; the 0.4.0 features below require a source install until 0.4.0 is published.

Install `yt-dlp` and the optional tools:

```bash
# macOS
brew install yt-dlp ffmpeg fzf mpv

# Debian or Ubuntu
uv tool install yt-dlp
sudo apt-get install -y ffmpeg fzf mpv
```

`transcripts generate` also needs `whisper-cli` from [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and a model file you download yourself. The [Support Matrix](#support-matrix) lists which commands need each tool.

### First Commands

Verify your tools, download a video with subtitles, search its transcript, and cut a clip:

```bash
# Check required tools, paths, and the minimum safe yt-dlp version
yt-agent doctor --deep
# Save the video and subtitles, then index both in the local catalog
yt-agent download "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --fetch-subs
# Search indexed transcripts and chapters (returns IDs such as transcript:12)
yt-agent clips search "never gonna"
# Cut the matched moment into ~/Media/YouTube/_clips/
yt-agent clips grab transcript:12 --padding-before 2 --padding-after 2
```

To extract audio from a search result into a custom folder:

```bash
yt-agent grab "podcast interview" --audio --audio-codec mp3 \
  --audio-quality 0 --output-dir ~/Music/podcasts
```

`grab` lists numbered results and downloads the entries you pick (pass `--select 1` to skip the prompt). `--audio-quality 0` selects the highest VBR quality, `10` selects the lowest, and a value such as `320K` sets a target bitrate. Subsequent commands that read local media by catalog ID (`clips`, `preview`, `transcripts generate`, `play`, `tui`) validate paths against `download_root`, so set `YT_AGENT_DOWNLOAD_ROOT` or `download_root` in `config.toml` when running them on a custom folder.

Run `yt-agent config init` to write a starter configuration, `yt-agent config path` to print active paths, or `yt-agent tui` to open the catalog browser. Install detail is in [docs/getting-started.md](docs/getting-started.md), and shell completion is in [docs/shell-completion.md](docs/shell-completion.md).

## Capabilities

| Area | Commands | What they do |
|---|---|---|
| Download and audio | `download`, `grab` | Download videos, playlists, or `--from-file` batches, with `--output-dir` overrides and SponsorBlock chapter or cut modes. Extract audio with `--audio`, selecting codec (`mp3`, `m4a`, `opus`, `flac`, `wav`, `best`) and quality (`0`-`10` or `320K`). |
| Search and playlists | `search`, `pick`, `info --entries`, `download --select-playlist` | Print normalized search results and playlist entries. Choose entries by index with `--select 1,3` or interactively with `fzf`. |
| Catalog and clips | `index`, `library`, `clips`, `preview contact-sheet` | Search titles, chapters, and transcripts in SQLite FTS5. Cut clips from search hits, explicit timestamps, or silence boundaries (`clips smart`), and build contact sheets or GIF previews from local media. |
| Transcripts and comments | `transcripts export`, `transcripts generate`, `comments index`, `comments search` | Export indexed transcripts as `txt`, `md`, `json`, `vtt`, or `srt`, or transcribe local media with `whisper-cli`. Index and search up to 1,000 comments per video. |
| Playback and live | `play`, `open`, `live record`, `formats` | Open local files, catalog video IDs, clip hits (at the clip timestamp), or YouTube URLs in `mpv`. Record live streams into the library and list available formats or presets. |
| Curation, sync, and queue | `curate`, `sync`, `queue`, `stats` | Store notes, ratings, tags, collections, and timestamp bookmarks. Track channels and playlists with `sync run`, queue jobs with bounded retries, and record view, like, and comment count history. |
| Verification and backup | `verify`, `repair`, `backup`, `export`, `import`, `cleanup`, `history` | Check archive, manifest, catalog, sidecar, and media consistency, and rebuild derived state without deleting media. Back up, restore, export (JSON or CSV), and clean orphaned caches or `.part` files. |
| Interactive TUI | `tui` | Browse the catalog 50 rows per page with SQLite-backed search, open local media, copy video IDs, and queue downloads. |

The full command list with flags is in [docs/command-reference.md](docs/command-reference.md).

## How It Works

`yt-dlp` writes media, sidecar files, and archive entries. `yt-agent` records each download in `downloads.jsonl` and indexes metadata and sidecars into `catalog.sqlite`. Catalog workflows read that database, and `sync` and `queue` jobs invoke `yt-dlp` for new items.

```mermaid
flowchart LR
    yt["YouTube"] --> ytdlp["yt-dlp"]

    subgraph media_root["~/Media/YouTube"]
        sidecars["Sidecars\n(.info.json, .vtt)"]
        media["Media files"]
    end

    ytagent["yt-agent"]

    subgraph state_root["~/.local/share/yt-agent"]
        manifest["Manifest\n(downloads.jsonl)"]
        archive["Archive\n(archive.txt)"]
        catalog["SQLite FTS5 catalog\n(catalog.sqlite)"]
    end

    subgraph workflows["Catalog workflows"]
        automate["Automate\n(sync, queue)"]
        search_clips["Search and clips\n(library, clips, transcripts)"]
        browse["Browse and organize\n(curate, tui, stats)"]
        maintain["Maintain\n(verify, repair, backup)"]
    end

    ytdlp --> sidecars
    ytdlp --> media
    ytdlp --> archive
    ytdlp -- "download metadata" --> ytagent
    sidecars -- "sidecars and subtitles" --> ytagent
    ytagent --> manifest
    ytagent --> catalog
    manifest --> catalog

    catalog --> automate
    catalog --> search_clips
    catalog --> browse
    catalog --> maintain
    automate -. "download and index jobs" .-> ytdlp
```

### What Gets Stored Locally

| Path | Contents |
|---|---|
| `~/.config/yt-agent/config.toml` | Configuration |
| `~/Media/YouTube/<channel>/<upload_date> - <title> [<video_id>].<ext>` | Media, with a `.info.json` sidecar and, after `--fetch-subs`, `.vtt` subtitles beside it |
| `~/Media/YouTube/_clips/` | Extracted clips |
| `~/.local/share/yt-agent/archive.txt` | `yt-dlp` download archive that skips repeat downloads |
| `~/.local/share/yt-agent/downloads.jsonl` | Append-only download manifest |
| `~/.local/share/yt-agent/catalog.sqlite` | Catalog and FTS5 indexes |
| `~/.local/share/yt-agent/jobs.sqlite` | Persistent queue jobs |
| `~/.local/share/yt-agent/sources.json` | Saved sync sources and seen video IDs |

On Windows, configuration and state resolve to `%APPDATA%` and `%LOCALAPPDATA%`. `yt-agent` creates new directories with mode `0700` and new files with mode `0600` on macOS and Linux; pre-existing `--output-dir` folders keep their existing permissions. Storage detail is in [docs/concepts.md](docs/concepts.md), and module layout is in [docs/architecture.md](docs/architecture.md).

## Core Workflows

Every workflow has a longer recipe in [docs/recipes.md](docs/recipes.md).

### Download Video or Audio

```bash
yt-agent download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
yt-agent download abc123def45 --audio --audio-codec opus
yt-agent download --from-file targets.txt --output-dir ~/Media/talks
yt-agent download abc123def45 --dry-run
```

`--dry-run` prints the resolved targets without downloading or writing files.

### Search and Pick Playlists

```bash
yt-agent search "lofi hip hop" --limit 5
yt-agent grab "lofi hip hop" --select 1,3
yt-agent info "https://www.youtube.com/playlist?list=PL123" --entries
yt-agent download "https://www.youtube.com/playlist?list=PL123" --select-playlist
```

`--select-playlist` lists every entry and downloads only the ones you pick. Add `--fzf` to pick with `fzf`.

### Find and Cut Clips

```bash
yt-agent index refresh --fetch-subs
yt-agent clips search "chorus drop"
yt-agent clips show transcript:12
yt-agent clips grab transcript:12 --padding-before 2 --padding-after 2
yt-agent clips grab --video-id abc123def45 --start-seconds 12.5 --end-seconds 18.0
```

`index refresh` replays the manifest and reads sidecars already on disk. `--fetch-subs` also fetches subtitles from YouTube. Result IDs such as `transcript:12` are short-lived handles that can change after re-indexing; for repeatable scripts, pass `--video-id` with explicit seconds.

### Transcripts and Comments

```bash
yt-agent transcripts export abc123def45 --dest transcript.srt
yt-agent transcripts generate abc123def45 --model ~/models/ggml-base.en.bin
yt-agent comments index abc123def45 --limit 200
yt-agent comments search "timestamp for the solo"
```

`transcripts generate` runs `whisper-cli` on local media and indexes the result as a `local-whisper` track beside any YouTube captions. Details are in [docs/transcripts.md](docs/transcripts.md) and [docs/timeline-enrichment.md](docs/timeline-enrichment.md).

### Playback and Live Recording

```bash
yt-agent play abc123def45
yt-agent open transcript:42
yt-agent formats abc123def45
yt-agent live record abc123def45 --wait-seconds 300 --live-from-start
```

`play` and `open` launch `mpv` and pass the clip start time. Without `mpv`, they use the system opener. `live record` waits up to 24 hours for a scheduled stream, then writes the recording to the library, manifest, and catalog. See [docs/live-and-playback.md](docs/live-and-playback.md) and [docs/formats.md](docs/formats.md).

### Curate, Sync, and Queue

```bash
yt-agent library search "ambient mix"
yt-agent curate tag abc123def45 favorites
yt-agent curate bookmark abc123def45 754 --label "drum solo"
yt-agent sync add research https://www.youtube.com/@example/videos --kind channel
yt-agent sync run research --latest 5 --download
yt-agent queue add download abc123def45 --max-retries 2
yt-agent queue run-next
```

`sync run` skips video IDs it has already seen. `queue run-next` runs one job in the foreground; `yt-agent` starts no background daemon. See [docs/curation.md](docs/curation.md), [docs/sync.md](docs/sync.md), and [docs/queue.md](docs/queue.md).

### Verify, Repair, and Back Up

```bash
yt-agent verify --deep
yt-agent repair
yt-agent repair --apply
yt-agent backup create catalog-backup.json
yt-agent backup restore catalog-backup.json --dry-run
yt-agent cleanup --dry-run
```

`verify` reads local state and writes nothing; `--deep` also runs `ffprobe` on each media file. `repair` prints a plan, and `repair --apply` carries it out: it can rebuild FTS rows, re-index manifest records, and remove orphaned subtitle caches. Repairs never delete media. Backups cover catalog content, comments, and curation records, and exclude media, the manifest, the archive, queue jobs, and sync sources. See [docs/verify.md](docs/verify.md), [docs/repair-and-events.md](docs/repair-and-events.md), and [docs/backup.md](docs/backup.md).

## Interactive TUI

```bash
yt-agent tui
```

The TUI reads the catalog from SQLite 50 rows at a time. Search covers title, channel, and video ID across the whole catalog, not only the visible page.

| Key | Action |
|---|---|
| `n` / `p` | Next or previous page |
| `o` | Open the selected video's local media file |
| `c` | Copy the selected video ID |
| `d` | Add a download job for the selected video to `jobs.sqlite` |
| `r` | Refresh sources and the current page |

Run queued downloads with `yt-agent queue run-next`. The TUI passes values to Python services and builds no shell command strings. See [docs/tui.md](docs/tui.md).

## Agents and Automation

A typical agent session runs these stages in order. `--dry-run` previews `cleanup`, `library remove`, and `backup restore` before they delete or replace local state, and `repair` previews unless you pass `--apply`.

```mermaid
flowchart LR
    discover["Discover\nsearch, info\nformats\npick (--select)\n--output json"]
    execute["Execute\nlive record\nclips grab\ndownload, grab:\n--quiet\n--events-jsonl\ngrab, playlists:\n--select"]
    index["Index and search\nindex refresh\nclips search\ntranscripts\nlibrary"]
    preview["Preview\n--dry-run\nrepair (plan only)"]
    apply["Apply\ncleanup\nlibrary remove\nrepair --apply\nbackup restore"]

    discover --> execute --> index
    index -. "when modifying state" .-> preview --> apply
    index -. "next query" .-> discover
```

### Automation Contract

| Feature | Behavior |
|---|---|
| `--output table\|json\|plain` | Read commands print tables by default and JSON on request. Mutation commands accept `--output json`. |
| JSON errors | Failures print `{schema_version, status, exit_code, error_type, message}` to `stderr`, plus `stderr` from the external tool when present. |
| `--select 1,3` | Replaces the interactive prompt in `grab`, `pick`, and playlist downloads. |
| `--dry-run` | Previews a mutation without writing. Use it before `cleanup`, `library remove`, `backup restore`, `import`, or a large playlist batch. |
| `--quiet` | Suppresses per-item status lines on commands that accept it (`download`, `grab`, `index`, `clips grab`, `sync run`, `cleanup`). |
| `--events-jsonl PATH` | Appends lifecycle events from `download` and `grab` to a JSONL file. |
| Operation lock | One mutation runs at a time. A second mutation exits with code `7`. |

| Exit code | Meaning |
|---|---|
| `0` | Success |
| `3` | Missing dependency |
| `4` | Invalid input |
| `5` | Invalid config |
| `6` | External tool failure |
| `7` | Busy mutation lock |
| `8` | Storage or database error |
| `130` | Interrupted |

`yt-agent doctor --output json` returns each tool's status with an install hint. Agent recipes and a repository instruction template are in [docs/agent-workflows.md](docs/agent-workflows.md). The skill pack is [skills/yt-agent/SKILL.md](skills/yt-agent/SKILL.md).

Prompt starters:

- [Claude Code](examples/agents/claude-code.md)
- [Codex](examples/agents/codex.md)
- [Gemini CLI](examples/agents/gemini-cli.md)
- [Antigravity](examples/agents/antigravity.md)
- [opencode](examples/agents/opencode.md)

## Screens

`yt-agent doctor` lists each external tool with its status, path, and install hint, followed by the config, archive, manifest, catalog, and clip paths:

![yt-agent doctor output](assets/screenshots/doctor-updated.png)

`yt-agent tui` shows catalog sources, the video table, and chapters and a transcript preview for the selected video:

![yt-agent TUI](assets/screenshots/tui.png)

<details>
<summary>More screenshots</summary>

`yt-agent search` prints title, channel, duration, upload date, and video ID:

![yt-agent search output](assets/screenshots/search.png)

`yt-agent download --select-playlist` lists playlist entries and downloads the selected one:

![Playlist selection](assets/screenshots/playlist-select.png)

`yt-agent clips search` returns chapter and transcript hits with time ranges:

![Clip search output](assets/screenshots/clips-search.png)

`yt-agent history` lists recent downloads from the manifest:

![yt-agent history output](assets/screenshots/history.png)

`yt-agent library channels` lists the channels in the catalog:

![yt-agent library channels output](assets/screenshots/library-channels.png)

`yt-agent export --format json` prints catalog rows as a JSON array:

![yt-agent export JSON output](assets/screenshots/export-json.png)

`yt-agent cleanup --dry-run` counts the cache directories, empty directories, and `.part` files it would remove:

![yt-agent cleanup dry-run output](assets/screenshots/cleanup-dry-run.png)

`yt-agent --verbose library stats` prints debug logs, including SQL statements, on `stderr`:

![yt-agent verbose output](assets/screenshots/verbose.png)

Project artwork:

![yt-agent hero artwork](assets/brand/yt-agent-hero.png)

</details>

## Docker

The multi-stage `Dockerfile` builds a wheel with `uv build` and installs it into a `python:3.15-slim` image that runs as non-root `ytuser` (`/home/ytuser`) with `yt-dlp[default]==2026.12.12` and `ffmpeg`.

```bash
docker build -t yt-agent .
docker run --rm -it yt-agent doctor
```

Mount your configuration, local state, and media directories so the catalog, archive, manifest, queue, and sync state persist across `--rm` runs:

```bash
docker run --rm -it \
  -v "$HOME/.config/yt-agent:/home/ytuser/.config/yt-agent" \
  -v "$HOME/.local/share/yt-agent:/home/ytuser/.local/share/yt-agent" \
  -v "$HOME/Media/YouTube:/home/ytuser/Media/YouTube" \
  yt-agent download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

## Support Matrix

| Platform | Status |
|---|---|
| macOS | Supported and tested in CI |
| Linux | Supported and tested in CI |
| Windows | Experimental |

| Tool | Status | Used by |
|---|---|---|
| `yt-dlp` | Required | Search, metadata, downloads, live recording |
| `ffmpeg` | Required for clips and audio | `clips grab`, `clips smart`, `preview`, `transcripts generate`, `--audio` |
| `fzf` | Optional | `--fzf` multi-select; without it, `yt-agent` prompts for numbers |
| `mpv` | Optional | `play` and `open`, including clip timestamps; without it, the system opener runs |
| `whisper-cli` | Optional | `transcripts generate` |

`yt-agent` accepts YouTube URLs and 11-character video IDs only. The full matrix is in [docs/support-matrix.md](docs/support-matrix.md).

## Docs and Examples

Guides:

- [Getting Started](docs/getting-started.md)
- [Concepts](docs/concepts.md)
- [Command Reference](docs/command-reference.md)
- [Recipes](docs/recipes.md)
- [Workflow](docs/workflow.md)
- [Agent Workflows](docs/agent-workflows.md)
- [Doctor](docs/doctor.md)
- [Media Previews](docs/media-previews.md)
- [Statistics History](docs/stats.md)
- [Troubleshooting](docs/troubleshooting.md)
- [FAQ](docs/faq.md)
- [Architecture](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Release Checklist](docs/release-checklist.md)

Agent recipes:

- [Approval-safe download](examples/agents/approval-safe-download.md)
- [Playlist curator](examples/agents/playlist-curator.md)
- [Clip hunter](examples/agents/clip-hunter.md)
- [Library curator](examples/agents/library-curator.md)

Shell scripts:

- [Batch download from a file](examples/scripts/batch-download-from-file.sh)
- [Batch clip extraction](examples/scripts/batch-clip-extract.sh)
- [Playlist curation preview](examples/scripts/playlist-curation-preview.sh)
- [Remote index and clip](examples/scripts/remote-index-and-clip.sh)
- [Library cleanup preview](examples/scripts/library-cleanup-preview.sh)
- [Library report](examples/scripts/library-report.sh)
- [Catalog backup](examples/scripts/catalog-backup.sh)
- [Daily channel check](examples/scripts/daily-channel-check.sh)

## Development

```bash
uv sync --dev
uv run ruff check .
uv run mypy
uv run pytest --cov
uv build
```

Contribution guidelines are in [CONTRIBUTING.md](CONTRIBUTING.md), and upstream acknowledgements are in [THIRD_PARTY.md](THIRD_PARTY.md). Release notes are in [CHANGELOG.md](CHANGELOG.md).

## Project Notice

`yt-agent` is an independent project and is not affiliated with YouTube or Google. You manage your own credentials and media use; keep cookies and downloaded media out of this repository.
