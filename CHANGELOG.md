# Changelog

All notable changes to this project will be documented in this file.

The format is inspired by Keep a Changelog, and this project follows pre-1.0 semantic versioning.

## [0.4.0] - Unreleased

### Added

- `--output-dir PATH` on `download` and `grab` to override the download root for one invocation.
- `--audio-codec` on `download` and `grab` to choose the extracted audio codec in `--audio` mode:
  `mp3` (default), `m4a`, `opus`, `flac`, `wav`, or `best`.
- `--audio-quality` on `download` and `grab` to set yt-dlp audio quality in `--audio` mode: VBR
  `0`-`10` or a bitrate such as `320K`.
- Deep runtime diagnostics, normalized format inspection, live recording, and safe `open`/`play`.
- Versioned catalog migrations plus backup/restore for core indexed content, comments, and
  user-owned curation records.
- Library verification, safe repair previews, saved-source sync, and a persistent synchronous
  queue with bounded retries and interrupted-worker recovery.
- Transcript export/local whisper generation, bounded comment FTS, smart clip boundaries, and
  contact-sheet/GIF previews.
- Notes, ratings, tags, collections, and timestamp bookmarks with deterministic local search.

### Fixed

- Rejected non-finite and negative bookmark timestamps before writing or rendering a dry run,
  preserving valid JSON output and restorable catalog backups.
- Preserved local paths and richer nullable metadata during remote re-indexing.
- Made chapter, transcript, and playlist refresh authoritative only after their source was
  inspected, and made fallback playlist IDs deterministic.
- Prevented transcript context from crossing subtitle tracks, stale subtitle-cache contamination,
  non-finite clip ranges, archive-key case mismatches, and query leakage in verbose logs.
- Closed catalog and queue SQLite handles after context-managed operations, including on errors.
- Made file-permission tests independent of the process `umask`.
- Fixed queued `download` jobs crashing on missing SponsorBlock or events arguments, and added
  direct `sync` dispatch for saved-source queue jobs.

### Security

- Escaped `%` in `yt-dlp` output templates and constrained default preview and generated-transcript
  paths using sanitized video IDs.
- Hardened artifact permission updates with `O_NOFOLLOW`, regular-file and hardlink checks, and
  `fchmod`; preserved permissions on pre-existing `--output-dir` directories and sibling files.
- Sanitized terminal escape sequences on stdout exports.

### Changed

- Bumped the package version to `0.4.0`.
- Raised the `doctor --deep` minimum safe `yt-dlp` version to `2026.12.12`.
- Long downloads no longer inherit the metadata extraction timeout.
- The TUI pages results 50 rows at a time, opens local media, and adds download jobs to the
  persistent queue.
- Catalog search stays on deterministic local FTS; semantic search is not enabled.

### CI

- Added Python 3.15 to the macOS/Linux test matrix and a Docker build with non-root runtime,
  required-tool, and CLI smoke checks.
- Pinned `actions/checkout`, `actions/setup-python`, and `astral-sh/setup-uv` in the release
  workflow to the same commit SHAs as the CI workflow.
- Updated `Dockerfile` to `uv 0.14.0`, `yt-dlp[default] 2026.12.12`, and a non-root `ytuser`
  runtime user.
- Updated CI and release Actions (including `gh-action-pypi-publish v1.14.3`), `gitleaks 8.30.1`,
  `twine 7.0.0 --strict`, locked `uv sync`, separate release build and OIDC publish jobs, and
  switched Dependabot to `uv`.

### Documentation

- Distinguished the 0.4.0 source installation from the published 0.3.0 package and aligned agent
  recipes with command-specific `--quiet`, repair preview, and overwrite flags.
- Rewrote `skills/yt-agent/SKILL.md` for the 0.4.0 command surface. Agents run requested
  downloads, audio extractions, and clips directly and preview destructive or broad operations
  with `--dry-run`. The skill no longer depends on relative links into `docs/`.
- Renamed `examples/agents/antigraviti.md` to `examples/agents/antigravity.md` and removed
  routine approval waits from the prompt starters. `examples/agents/approval-safe-download.md`
  remains as an opt-in confirmation-first recipe.
- Refreshed the command reference, workflows, recipes, concepts, architecture diagrams, support
  matrix, and getting-started guide for the new download and audio flags, `mpv` playback, and
  the interactive TUI.
- Corrected `export` examples to use `--dest` and removed a nonexistent `comments search
  --video-id` flag from the command reference.

## [0.3.0] - 2026-03-14

### Added

- History-level secret scanning in CI with a pinned `gitleaks` CLI install and checksum verification, plus contributor and release-checklist guidance for local secret scans.
- Audio-only download mode via `--audio` flag on `download` and `grab`, backed by the `audio_format` and `default_mode` config keys.
- `--fetch-subs` and `--auto-subs` flags on `download` and `grab` to save subtitle files during download.
- `--from-file FILE` option on `download` for batch URL input from a text file.
- `yt-agent export` and `yt-agent import` for catalog portability.
- `yt-agent history` to inspect recent manifest-backed downloads.
- `yt-agent cleanup` to remove orphaned subtitle cache directories, empty channel directories, and leftover `.part` files.
- `yt-agent library channels` to list distinct channels in the catalog.
- `yt-agent library playlists` to list indexed playlists with video counts.
- `yt-agent library remove` to delete videos from the catalog by ID.
- `yt-agent config validate` to check a config file for errors.
- Shell completion setup support, `--verbose` / `-v` CLI logging, a TUI search/filter bar, and config environment variable overrides.
- Timestamped YouTube URLs (`?t=NNN`) in clip search and show output.

### Changed

- Enabled SQLite WAL mode for the catalog to reduce contention during local mutations.
- Upgraded library search from `LIKE` matching to FTS5-backed queries for faster catalog browsing.
- Expanded architecture documentation with module roles and end-to-end data-flow diagrams.
- Polished package metadata and PyPI release readiness for the `0.3.x` line.

### Fixed

- Replaced fragile `assert`-based validation paths in clip and CLI flows with explicit user-facing errors.
- Narrowed `grab` lock scope and removed duplicate catalog lookups in clip workflows.
- Added subprocess timeouts around subtitle sidecar fetches.
- Pruned stale subtitle cache directories when removing catalog entries.

### CI

- Added a tag-triggered PyPI release workflow.
- Reworked CI with separate lint and security stages, expanded macOS coverage in the test matrix, Codecov uploads, and stricter build ordering.
- Raised the coverage floor to 85%, expanded property-based and module coverage, and enabled broader Ruff rule sets.

### Documentation

- Expanded command reference, architecture, support-matrix, troubleshooting, workflow, recipe, and release-checklist docs.
- Improved getting-started guidance for shell completions and environment-driven configuration.
- Added broader module docstrings across the public API surface.

## [0.2.0] - 2026-03-09

### Added

- Public-readiness docs for getting started, concepts, and agent workflows.
- Public community files including contributing, security, support, code of conduct, issue templates, and a PR template.
- `yt-agent --version`, `yt-agent config init`, and `yt-agent config path`.
- `--output table|json|plain` for read-oriented commands.
- `--select 1,3` for non-interactive search and playlist selection.
- `yt-agent library stats`.
- Cross-platform local-media opening in the TUI.

### Changed

- Lowered the supported Python floor to 3.11.
- Expanded CI to a multi-platform, multi-Python matrix and added distribution build checks.
- Reworked the README around quickstart, golden paths, support matrix, and responsible-use guidance.
- Clarified that the TUI is a read-mostly catalog browser.
- Shipped `youtube-cli` as a transitional alias for the `0.2.x` line (removed in `0.3.x`).

### Removed

- The duplicate sample config file. `config/config.sample.toml` is now the single canonical example.

## [0.1.0] - 2026-03-08

### Added

- Initial private release of `yt-agent` with terminal search, download, catalog, clip, and TUI workflows.
