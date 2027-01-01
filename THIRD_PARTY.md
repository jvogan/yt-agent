# Third-Party Software

`yt-agent` orchestrates existing tools and libraries. This repository and the published package do not bundle `yt-dlp` or `ffmpeg` binaries; users install them separately.

## Runtime Tools

- `yt-dlp`
  - Purpose: search, metadata extraction, downloads, remote section downloads
  - Upstream: <https://github.com/yt-dlp/yt-dlp>
  - License: Unlicense

- `ffmpeg`
  - Purpose: local clip extraction and some post-processing
  - Upstream: <https://ffmpeg.org/>
  - License: varies by build; see upstream licensing guidance

## Python Libraries

- `Typer`
  - Upstream: <https://github.com/fastapi/typer>
  - License: MIT

- `Rich`
  - Upstream: <https://github.com/Textualize/rich>
  - License: MIT

- `Textual`
  - Upstream: <https://github.com/Textualize/textual>
  - License: MIT

## Notes

- Each tool and library keeps its upstream license, listed in the preceding sections.
- Bundling `yt-dlp`, `ffmpeg`, or other binaries in a release requires a redistribution license review before that release ships.
