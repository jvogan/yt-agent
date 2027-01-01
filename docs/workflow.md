# Workflow

This page maps `yt-agent` into six repeatable workflows. A person can run each one at the terminal, or an agent can drive it with `--output json`, `--select`, and `--quiet`.

Agents run explicitly requested work directly. They preview with `--dry-run --output json` first for destructive or broad operations: `cleanup`, `library remove`, `backup restore`, overwrites that support `--dry-run`, and playlist or batch downloads not narrowed with `--select`. Preview repairs with `repair --output json` before `repair --apply`; `repair` has no `--dry-run`. Check the destination before `backup create --force`, which also has no `--dry-run`. Teams that want a confirmation step before every write can use [approval-safe-download.md](../examples/agents/approval-safe-download.md).

## 1. Direct download

Human:

1. `yt-agent download URL`
2. Optional preview: `yt-agent download URL --dry-run`

Agent:

1. `yt-agent download URL --quiet --output json`
2. For audio: `yt-agent download URL --audio --audio-codec m4a --quiet --output json`
3. For a different destination: add `--output-dir PATH`

## 2. Search and curation

Human:

1. `yt-agent search "query"`
2. `yt-agent grab "query"`
3. Pick results at the prompt and let the download finish

Agent:

1. `yt-agent search "query" --limit 8 --output json`
2. `yt-agent grab "query" --select 1,3 --quiet --output json`

Playlist variant, human:

1. `yt-agent info PLAYLIST_URL --entries`
2. `yt-agent download PLAYLIST_URL --select-playlist`

Playlist variant, agent:

1. `yt-agent info PLAYLIST_URL --entries --output json`
2. `yt-agent download PLAYLIST_URL --select 1,3,5 --quiet --output json`
3. For a whole playlist without `--select`, run `download PLAYLIST_URL --dry-run --output json` first and check the target count

## 3. Library, index, and clip work

Human:

1. `yt-agent index refresh`
2. If transcript coverage matters: `yt-agent index refresh --fetch-subs`
3. `yt-agent clips search "query"`
4. `yt-agent clips show RESULT_ID`
5. `yt-agent clips grab RESULT_ID --padding-before 2 --padding-after 4`
6. `yt-agent tui`

Agent:

1. `yt-agent index refresh --fetch-subs --quiet --output json`
2. `yt-agent clips search "query" --output json`
3. `yt-agent clips show RESULT_ID --output json`
4. `yt-agent clips grab RESULT_ID --quiet --output json`

If transcript hits are missing, rerun step 1 with `--fetch-subs --auto-subs`.

## 4. Curate, sync, and queue

1. Add notes, tags, and bookmarks with `yt-agent curate ...`; search them with `curate search`.
2. Save recurring work with `yt-agent sync add NAME CHANNEL_OR_PLAYLIST_URL --kind KIND`, where
   `KIND` is `channel` or `playlist`.
3. Run an incremental pass with `yt-agent sync run --output json`. Add `--download` to fetch media,
   and preview a `--download` run with `--dry-run` when a source has many new videos.
4. Queue typed work with `yt-agent queue add download TARGET` and run it in the foreground with
   `yt-agent queue run-next`.

For live material, use `live record`. Inspect available encodings first with `formats TARGET`.
Use `open` or `play` for local files, catalog IDs, and clip result timestamps.

## 5. Verify, back up, and repair

1. `yt-agent verify --deep --output json`
2. `yt-agent backup create backup.json --output json`
3. Preview derived-state fixes with `yt-agent repair --output json`.
4. Apply the previewed repairs with `yt-agent repair --apply --output json`. Repair never deletes
   media files.
5. Before a restore, validate the file with `yt-agent backup restore backup.json --dry-run --output json`.

## 6. Agent-operator automation

Use the CLI as a stable execution layer:

1. Inspect with `doctor --deep`, `search`, `info`, `formats`, `library`, or `clips ... --output json`
2. Run the requested command with `--quiet --output json`
3. Preview destructive or broad commands with `--dry-run --output json` before running them
4. Treat exit code `7` as a busy lock: wait, then retry

## Recipe links

- [Approval-safe download (opt-in)](../examples/agents/approval-safe-download.md)
- [Playlist curator](../examples/agents/playlist-curator.md)
- [Clip hunter](../examples/agents/clip-hunter.md)
- [Library curator](../examples/agents/library-curator.md)
- [Codex prompt starter](../examples/agents/codex.md)
- [Claude Code prompt starter](../examples/agents/claude-code.md)
- [Gemini CLI prompt starter](../examples/agents/gemini-cli.md)
- [opencode prompt starter](../examples/agents/opencode.md)
- [Antigravity prompt starter](../examples/agents/antigravity.md)
