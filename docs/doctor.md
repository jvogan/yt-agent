# Deep runtime diagnostics

The default `yt-agent doctor` check covers required tools and data paths. Add `--deep` to inspect optional capabilities:

```bash
yt-agent doctor --deep
yt-agent doctor --deep --output json
```

Deep diagnostics report the installed `yt-dlp` version against the minimum safe version
`2026.12.12`, `ffprobe` availability, Node and Deno readiness for external JavaScript
challenges, local `whisper-cli` availability, and whether a known external PO-token provider
executable is present.

The cookie diagnostic is informational. `yt-agent` never reads, stores, or prints browser cookies
or tokens. To use authenticated extraction, configure cookies in an external `yt-dlp` config
file with private permissions, outside any repository.
