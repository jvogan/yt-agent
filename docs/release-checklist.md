# Release Checklist

Use this checklist before each tagged release.

## Public hygiene gate

- Confirm `config/config.sample.toml` is the only canonical sample config in the repository.
- Confirm the repository contains no cookies, exported browser sessions, local media, subtitle caches, or personal state files.
- Run `gitleaks git . --no-banner --redact` to scan for secrets and personal data.
- Confirm screenshots and brand assets are intentional public artifacts.

## Release validation

- Run `uv sync --locked --dev`.
- Run `uv run ruff check .`.
- Run `uv run ruff format --check .`.
- Run `uv run mypy`.
- Run `uv run pytest --cov`.
- Run `uv build`.
- Run `uv tool run --from twine==7.0.0 twine check --strict dist/*`.
- Run `uv tool run --from . yt-agent --help`.
- Confirm the GitHub Actions `Secret Scan` job passed on the release candidate branch or `main`.

## Documentation check

- README quickstart works from a clean machine.
- Install guidance covers `uv`, `pipx`, `yt-dlp`, `ffmpeg`, and `fzf`.
- Confirm `youtube-cli` is no longer installed (entry point was removed in 0.3.x).
- Platform support is explicit: macOS and Linux first-class, Windows experimental.
- The README public notice states non-affiliation with YouTube and Google, and the repository contains no private data.

## GitHub release prep

- Draft release notes from `CHANGELOG.md`.
- Replace the 0.4.0 source-install notices in the README, getting-started guide, agent workflows, and skill once that version is published to PyPI; update the changelog's release date at tagging time.
- Clean `dist/` before building and verify `twine check dist/*` against only the current release artifacts.
- Delete stale merged remote branches after confirming they are no longer needed.
- Verify repository description, topics, and social preview image are up to date.
- Confirm branch protection on `main` requires passing CI.

## Post-tag follow-up

- Push the version tag.
- Publish the GitHub release.
- Record any known limitations or platform-specific caveats in the release notes.
