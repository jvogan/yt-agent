# Recipes

These are the shortest paths through `yt-agent` for direct terminal use and for agents. Agents run requested downloads and clips directly, and preview destructive or broad operations with `--dry-run --output json`.

Runnable shell examples live under [examples/scripts/](../examples/scripts/). Use them as copy-paste starters, then swap in your own URLs, IDs, and search queries.

## Four core workflows

| Workflow | Best for | Human-first path | Agent path |
|---|---|---|---|
| Direct download | You already know the URL or video ID | `download URL` | `download URL --quiet --output json` |
| Search and curate | One-off videos, music, talks, tutorials | `search`, then `grab` | `search --output json`, then `grab --select ... --quiet --output json` |
| Playlist curation | Picking a subset from a playlist | `info --entries`, then `download --select-playlist` | `info --entries --output json`, then `download --select ... --quiet --output json` |
| Library and clips | Indexing, transcript search, clip extraction | `index refresh`, `clips search`, `clips grab`, `tui` | `index ... --output json`, `clips ... --output json`, `library ... --output json` |

## Direct URL download

Human:

```bash
yt-agent download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

Agent:

```bash
yt-agent download "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --quiet --output json
```

## Search then download

Human:

```bash
yt-agent search "lofi hip hop" --limit 8
yt-agent grab "lofi hip hop"
```

Agent:

```bash
yt-agent search "lofi hip hop" --limit 8 --output json
yt-agent grab "lofi hip hop" --select 2,4 --quiet --output json
```

## Curate a playlist

Human:

```bash
yt-agent info "PLAYLIST_URL" --entries
yt-agent download "PLAYLIST_URL" --select-playlist
```

Agent:

```bash
yt-agent info "PLAYLIST_URL" --entries --output json
yt-agent download "PLAYLIST_URL" --select 1,3,5 --quiet --output json
```

To download every entry without `--select`, preview first with `download "PLAYLIST_URL" --dry-run --output json` and check the target count.

## Audio extraction and subtitle sidecars

Human:

```bash
yt-agent download dQw4w9WgXcQ --audio
yt-agent download dQw4w9WgXcQ --audio --audio-codec flac
yt-agent download dQw4w9WgXcQ --audio --audio-codec mp3 --audio-quality 320K --output-dir ~/Music/YouTube
yt-agent download dQw4w9WgXcQ --fetch-subs
```

Agent:

```bash
yt-agent download dQw4w9WgXcQ --audio --audio-codec opus --quiet --output json
yt-agent grab "lofi hip hop" --select 1 --audio --audio-quality 0 --quiet --output json
yt-agent download dQw4w9WgXcQ --fetch-subs --quiet --output json
```

Notes:

- `--audio-codec` accepts `mp3` (default), `m4a`, `opus`, `flac`, `wav`, or `best`.
- `--audio-quality` accepts a VBR value from `0` (best) to `10`, or a bitrate such as `192K`.
- `--audio-codec` and `--audio-quality` require `--audio`.
- `--output-dir PATH` replaces the configured download root for one invocation.
- `--auto-subs` requires `--fetch-subs`.
- `--fetch-subs` is explicit. `index refresh` and `index add` fetch subtitles only when you pass it.

## Batch download from a file

Create a text file with one URL or video ID per line. `download` skips blank lines and `# comments`. Preview a batch first, because one file can resolve to many targets.

```bash
yt-agent download --from-file targets.txt --dry-run --output json
yt-agent download --from-file targets.txt --quiet --output json
```

Starter script: [examples/scripts/batch-download-from-file.sh](../examples/scripts/batch-download-from-file.sh)

## Remote-only indexing

Index a target into the catalog without downloading media first:

```bash
yt-agent index add "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
yt-agent index add "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run --output json
yt-agent index add "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --fetch-subs --output json
```

Use `index refresh` when you already have manifest-backed local downloads:

```bash
yt-agent index refresh
yt-agent index refresh --fetch-subs --output json
```

Starter script: [examples/scripts/remote-index-and-clip.sh](../examples/scripts/remote-index-and-clip.sh)

## Index and extract clips

From search hits:

```bash
yt-agent index refresh --fetch-subs
yt-agent clips search "keyboard shortcut"
yt-agent clips show transcript:12
yt-agent clips grab transcript:12 --padding-before 2 --padding-after 3
```

Explicit clip coordinates:

```bash
yt-agent clips grab --video-id VIDEO_ID --start-seconds 12.5 --end-seconds 18.0
yt-agent clips grab --video-id VIDEO_ID --start-seconds 12.5 --end-seconds 18.0 --dry-run --output json
```

Starter script: [examples/scripts/remote-index-and-clip.sh](../examples/scripts/remote-index-and-clip.sh)

## Library cleanup

Inspect first:

```bash
yt-agent library stats
yt-agent library channels
yt-agent library playlists
yt-agent library search "ambient mix"
yt-agent library show VIDEO_ID
```

Preview catalog removals:

```bash
yt-agent library remove VIDEO_ID --dry-run
yt-agent library remove VIDEO_ID --dry-run --output json
```

Apply catalog removals:

```bash
yt-agent library remove VIDEO_ID
```

`library remove` updates the catalog only. Media files stay on disk.

Starter script: [examples/scripts/library-cleanup-preview.sh](../examples/scripts/library-cleanup-preview.sh)

## Runnable script examples

- Batch download: [examples/scripts/batch-download-from-file.sh](../examples/scripts/batch-download-from-file.sh)
- Playlist preview: [examples/scripts/playlist-curation-preview.sh](../examples/scripts/playlist-curation-preview.sh)
- Remote index + clip: [examples/scripts/remote-index-and-clip.sh](../examples/scripts/remote-index-and-clip.sh)
- Library cleanup preview: [examples/scripts/library-cleanup-preview.sh](../examples/scripts/library-cleanup-preview.sh)

## Agent defaults

- Run requested downloads, audio extractions, and clips directly with `--quiet --output json`.
- Preview with `--dry-run` before `cleanup`, `library remove`, `backup restore`, overwrites that support `--dry-run`, and unselected playlist or batch downloads.
- Preview repairs with `repair --output json` before `repair --apply`; `repair` has no `--dry-run`. Check the destination before `backup create --force`, which also has no `--dry-run`.
- Use `--select` in JSON mode on commands that would otherwise prompt.
- If a mutation exits with code `7`, another `yt-agent` mutation is running. Wait, then retry.

## Tool-specific prompts

- Codex: [examples/agents/codex.md](../examples/agents/codex.md)
- Claude Code: [examples/agents/claude-code.md](../examples/agents/claude-code.md)
- Gemini CLI: [examples/agents/gemini-cli.md](../examples/agents/gemini-cli.md)
- opencode: [examples/agents/opencode.md](../examples/agents/opencode.md)
- Antigravity: [examples/agents/antigravity.md](../examples/agents/antigravity.md)
- Opt-in confirmation-first flow: [examples/agents/approval-safe-download.md](../examples/agents/approval-safe-download.md)
