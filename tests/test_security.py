import json
import os
import stat
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from yt_agent.archive import ensure_archive_file
from yt_agent.catalog import CatalogStore
from yt_agent.config import Settings
from yt_agent.errors import StateLockError
from yt_agent.manifest import ensure_manifest_file
from yt_agent.security import (
    _chmod,
    atomic_write_artifact_text,
    atomic_write_text,
    ensure_private_directory,
    ensure_private_file,
    operation_lock,
    protect_private_tree,
    sanitize_json_payload,
    sanitize_terminal_text,
)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_private_helpers_apply_expected_modes(tmp_path: Path) -> None:
    private_dir = tmp_path / "state"
    private_file = private_dir / "demo.txt"

    ensure_private_directory(private_dir)
    ensure_private_file(private_file)

    assert stat.S_IMODE(private_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(private_file.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlink semantics")
def test_private_helpers_refuse_symlinked_paths(tmp_path: Path) -> None:
    target_dir = tmp_path / "target-dir"
    target_dir.mkdir()
    dir_link = tmp_path / "dir-link"
    dir_link.symlink_to(target_dir, target_is_directory=True)

    with pytest.raises(OSError, match="symlink"):
        ensure_private_directory(dir_link)

    target_file = tmp_path / "target-file"
    target_file.write_text("demo", encoding="utf-8")
    file_link = tmp_path / "file-link"
    file_link.symlink_to(target_file)

    with pytest.raises(OSError, match="symlink"):
        ensure_private_file(file_link)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX hardlink semantics")
def test_private_file_refuses_hardlinked_paths(tmp_path: Path) -> None:
    original = tmp_path / "original"
    original.write_text("demo", encoding="utf-8")
    hardlink = tmp_path / "hardlink"
    hardlink.hardlink_to(original)

    with pytest.raises(OSError, match="hardlinked"):
        ensure_private_file(hardlink)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_atomic_write_text_creates_private_file(tmp_path: Path) -> None:
    target = tmp_path / "state" / "config.toml"

    atomic_write_text(target, "demo\n")

    assert target.read_text(encoding="utf-8") == "demo\n"
    assert stat.S_IMODE(target.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(target.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_atomic_artifact_writer_does_not_change_parent_or_siblings(tmp_path: Path) -> None:
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    shared.chmod(0o755)
    sibling = shared / "sibling.txt"
    sibling.write_text("keep\n", encoding="utf-8")
    sibling.chmod(0o644)

    target = shared / "artifact.txt"
    atomic_write_artifact_text(target, "artifact\n")

    assert stat.S_IMODE(shared.stat().st_mode) == 0o755
    assert stat.S_IMODE(sibling.stat().st_mode) == 0o644
    assert stat.S_IMODE(target.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlink semantics")
def test_atomic_write_text_refuses_existing_symlink(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.write_text("keep\n", encoding="utf-8")
    link = tmp_path / "link"
    link.symlink_to(target)

    with pytest.raises(OSError, match="symlink"):
        atomic_write_text(link, "replace\n")

    assert target.read_text(encoding="utf-8") == "keep\n"


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_catalog_and_state_files_are_private(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    archive_path = state_root / "archive.txt"
    manifest_path = state_root / "downloads.jsonl"
    catalog_path = state_root / "catalog.sqlite"

    ensure_archive_file(archive_path)
    ensure_manifest_file(manifest_path)
    CatalogStore(catalog_path).ensure_schema()

    assert stat.S_IMODE(state_root.stat().st_mode) == 0o700
    assert stat.S_IMODE(archive_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(manifest_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(catalog_path.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_settings_ensure_storage_paths_protects_media_roots(tmp_path: Path) -> None:
    settings = Settings(
        config_path=tmp_path / "config" / "config.toml",
        download_root=tmp_path / "downloads",
        archive_file=tmp_path / "state" / "archive.txt",
        manifest_file=tmp_path / "state" / "downloads.jsonl",
        catalog_file=tmp_path / "state" / "catalog.sqlite",
        clips_root=tmp_path / "downloads" / "_clips",
    )

    settings.ensure_storage_paths()

    assert stat.S_IMODE(settings.download_root.stat().st_mode) == 0o700
    assert stat.S_IMODE(settings.clips_root.stat().st_mode) == 0o700


def test_sanitize_terminal_text_strips_control_sequences() -> None:
    value = "hello\x1b[31m\r\nworld\t\x07"
    assert sanitize_terminal_text(value) == "hello world"


def test_sanitize_json_payload_recursively_cleans_nested_strings() -> None:
    payload = {
        "ti\tle": "bad\nline\x1b[31m",
        "items": ["ok", {"nested": "more\r\nnoise"}],
        "tuple": ("alpha\tbeta", 2),
    }

    assert sanitize_json_payload(payload) == {
        "ti le": "bad line",
        "items": ["ok", {"nested": "more noise"}],
        "tuple": ["alpha beta", 2],
    }


def test_chmod_ignores_missing_files() -> None:
    _chmod(Path("/definitely/missing/file"), 0o600)


def test_chmod_is_noop_on_windows(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[tuple[Path, int]] = []
    monkeypatch.setattr("yt_agent.security.os.name", "nt", raising=False)
    monkeypatch.setattr(
        "yt_agent.security.os.chmod", lambda path, mode: calls.append((Path(path), mode))
    )

    _chmod(tmp_path / "demo.txt", 0o600)

    assert calls == []


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_protect_private_tree_reapplies_private_modes(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    nested_dir = state_root / "nested"
    nested_file = nested_dir / "demo.txt"
    nested_dir.mkdir(parents=True, mode=0o755)
    nested_file.write_text("demo", encoding="utf-8")
    state_root.chmod(0o755)
    nested_dir.chmod(0o755)
    nested_file.chmod(0o644)

    protect_private_tree(state_root)

    assert stat.S_IMODE(state_root.stat().st_mode) == 0o700
    assert stat.S_IMODE(nested_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(nested_file.stat().st_mode) == 0o600


def test_protect_private_tree_ignores_missing_paths(tmp_path: Path) -> None:
    protect_private_tree(tmp_path / "missing")


def test_operation_lock_raises_when_already_held(tmp_path: Path) -> None:
    lock_path = tmp_path / "state" / "operation.lock"

    with operation_lock(lock_path):
        with pytest.raises(StateLockError, match="already running"):
            with operation_lock(lock_path):
                pass


def test_operation_lock_overwrites_stale_lock_contents(tmp_path: Path) -> None:
    lock_path = tmp_path / "state" / "operation.lock"
    ensure_private_file(lock_path)
    lock_path.write_text("999999", encoding="utf-8")

    with operation_lock(lock_path):
        assert lock_path.read_text(encoding="utf-8") == str(os.getpid())


def test_operation_lock_windows_branch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[tuple[int, int]] = []
    fake_msvcrt = SimpleNamespace(
        LK_NBLCK=1,
        LK_UNLCK=2,
        locking=lambda fd, mode, size: calls.append((mode, size)),
    )
    monkeypatch.setattr("yt_agent.security.os.name", "nt", raising=False)
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)

    lock_path = tmp_path / "state" / "operation.lock"
    with operation_lock(lock_path):
        assert lock_path.read_text(encoding="utf-8") == str(os.getpid())

    assert calls == [(1, 1), (2, 1)]


def test_operation_lock_windows_branch_raises_state_lock(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fail_lock(fd: int, mode: int, size: int) -> None:
        raise OSError("busy")

    fake_msvcrt = SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=fail_lock)
    monkeypatch.setattr("yt_agent.security.os.name", "nt", raising=False)
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)

    with pytest.raises(StateLockError, match="already running"):
        with operation_lock(tmp_path / "state" / "operation.lock"):
            pass


def test_operation_lock_ignores_windows_unlock_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[tuple[int, int]] = []

    def fake_lock(fd: int, mode: int, size: int) -> None:
        calls.append((mode, size))
        if mode == 2:
            raise OSError("unlock failed")

    fake_msvcrt = SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=fake_lock)
    monkeypatch.setattr("yt_agent.security.os.name", "nt", raising=False)
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)

    with operation_lock(tmp_path / "state" / "operation.lock"):
        pass

    assert calls == [(1, 1), (2, 1)]


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlink semantics")
@pytest.mark.parametrize("command", ["download", "grab"])
@pytest.mark.parametrize("dangling", [False, True])
def test_cli_rejects_symlink_output_dir(
    settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str, dangling: bool
) -> None:
    from typer.testing import CliRunner

    from yt_agent.cli import app

    target_dir = tmp_path / "real-target"
    if not dangling:
        target_dir.mkdir()
    link = tmp_path / "output-link"
    link.symlink_to(target_dir, target_is_directory=True)
    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)

    args = (
        [command, "abc123def45", "--output-dir", str(link), "--dry-run", "--output", "json"]
        if command == "download"
        else [command, "demo", "--output-dir", str(link), "--dry-run", "--output", "json"]
    )
    result = CliRunner().invoke(app, args)

    assert result.exit_code == 4
    payload = json.loads(result.stderr)
    assert "symlink" in payload["message"]
    assert not target_dir.exists() or list(target_dir.iterdir()) == []


def test_download_rejects_events_jsonl_inside_custom_output_dir(
    settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from typer.testing import CliRunner

    from yt_agent.cli import app

    custom_dir = tmp_path / "custom-media"
    events_path = custom_dir / "events.jsonl"
    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)

    result = CliRunner().invoke(
        app,
        [
            "download",
            "abc123def45",
            "--output-dir",
            str(custom_dir),
            "--events-jsonl",
            str(events_path),
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 4
    payload = json.loads(result.stderr)
    assert "outside media and clip directories" in payload["message"]


@pytest.mark.parametrize(
    "extra_args",
    [
        ["--audio", "--audio-codec", "mp3;rm -rf /"],
        ["--audio", "--audio-codec", "mp3\n--exec"],
        ["--audio", "--audio-quality", "192K;id"],
        ["--audio", "--audio-quality", "0\n"],
    ],
)
def test_download_rejects_audio_flag_injection(
    settings, monkeypatch: pytest.MonkeyPatch, extra_args: list[str]
) -> None:
    from typer.testing import CliRunner

    from yt_agent.cli import app

    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)
    result = CliRunner().invoke(
        app, ["download", "abc123def45", *extra_args, "--dry-run", "--output", "json"]
    )

    assert result.exit_code == 4


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_download_output_dir_preserves_existing_shared_dir_and_sibling_permissions(
    settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from typer.testing import CliRunner

    from yt_agent.cli import app
    from yt_agent.models import DownloadTarget, VideoInfo
    from yt_agent.yt_dlp import DownloadExecution

    shared = tmp_path / "shared-music"
    shared.mkdir(mode=0o755)
    shared.chmod(0o755)
    channel_dir = shared / "Demo Channel"
    channel_dir.mkdir(mode=0o755)
    channel_dir.chmod(0o755)
    sibling = channel_dir / "keep.txt"
    sibling.write_text("existing\n", encoding="utf-8")
    sibling.chmod(0o644)

    info = VideoInfo(
        video_id="abc123def45",
        title="Demo",
        channel="Demo Channel",
        upload_date="20260308",
        duration_seconds=90,
        extractor_key="youtube",
        webpage_url="https://www.youtube.com/watch?v=abc123def45",
        original_url="https://www.youtube.com/watch?v=abc123def45",
    )
    target = DownloadTarget(original_input="abc123def45", info=info)
    downloaded_file = channel_dir / "20260308 - Demo [abc123def45].mp3"
    info_json = channel_dir / "20260308 - Demo [abc123def45].info.json"

    def fake_run_download(args: list[str]) -> DownloadExecution:
        downloaded_file.write_bytes(b"mp3-bytes")
        downloaded_file.chmod(0o644)
        info_json.write_text("{}", encoding="utf-8")
        info_json.chmod(0o644)
        return DownloadExecution(output_path=downloaded_file, stdout=str(downloaded_file))

    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)
    monkeypatch.setattr(
        "yt_agent.cli._resolve_download_inputs",
        lambda inputs, current_settings, **kwargs: ([target], []),
    )
    monkeypatch.setattr("yt_agent.yt_dlp.command_path", lambda: "/usr/bin/yt-dlp")
    monkeypatch.setattr("yt_agent.yt_dlp._run_download", fake_run_download)
    monkeypatch.setattr("yt_agent.cli.index_manifest_record", lambda *args, **kwargs: None)

    result = CliRunner().invoke(
        app,
        [
            "download",
            "abc123def45",
            "--audio",
            "--output-dir",
            str(shared),
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 0, result.stderr
    assert stat.S_IMODE(shared.stat().st_mode) == 0o755
    assert stat.S_IMODE(channel_dir.stat().st_mode) == 0o755
    assert stat.S_IMODE(sibling.stat().st_mode) == 0o644
    assert stat.S_IMODE(downloaded_file.stat().st_mode) == 0o600
    assert stat.S_IMODE(info_json.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission/link semantics")
def test_protect_artifact_file_rejects_symlink_and_hardlink(tmp_path: Path) -> None:
    from yt_agent.security import protect_artifact_file

    target = tmp_path / "artifact.txt"
    target.write_text("demo", encoding="utf-8")
    link = tmp_path / "link.txt"
    link.symlink_to(target)
    with pytest.raises(OSError, match="symlink"):
        protect_artifact_file(link)

    hardlink = tmp_path / "hardlink.txt"
    hardlink.hardlink_to(target)
    with pytest.raises(OSError, match="hardlinked"):
        protect_artifact_file(hardlink)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_protect_downloaded_artifacts_preserves_preexisting_matching_sibling(
    settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from yt_agent.models import DownloadTarget, VideoInfo
    from yt_agent.yt_dlp import DownloadExecution, download_target

    channel_dir = settings.download_root / "Demo Channel"
    channel_dir.mkdir(parents=True, mode=0o755)
    channel_dir.chmod(0o755)
    preexisting_sibling = channel_dir / "20260308 - Demo [abc123def45].backup.txt"
    preexisting_sibling.write_text("keep\n", encoding="utf-8")
    preexisting_sibling.chmod(0o644)

    info = VideoInfo(
        video_id="abc123def45",
        title="Demo",
        channel="Demo Channel",
        upload_date="20260308",
        duration_seconds=90,
        extractor_key="youtube",
        webpage_url="https://www.youtube.com/watch?v=abc123def45",
        original_url="https://www.youtube.com/watch?v=abc123def45",
    )
    target = DownloadTarget(original_input="abc123def45", info=info)
    downloaded_file = channel_dir / "20260308 - Demo [abc123def45].mp4"
    info_json = channel_dir / "20260308 - Demo [abc123def45].info.json"
    new_sidecar = channel_dir / "20260308 - Demo [abc123def45].en.vtt"

    def fake_run_download(args: list[str]) -> DownloadExecution:
        downloaded_file.write_bytes(b"mp4-bytes")
        downloaded_file.chmod(0o644)
        info_json.write_text("{}", encoding="utf-8")
        info_json.chmod(0o644)
        new_sidecar.write_text("WEBVTT\n", encoding="utf-8")
        new_sidecar.chmod(0o644)
        return DownloadExecution(output_path=downloaded_file, stdout=str(downloaded_file))

    monkeypatch.setattr("yt_agent.yt_dlp.command_path", lambda: "/usr/bin/yt-dlp")
    monkeypatch.setattr("yt_agent.yt_dlp._run_download", fake_run_download)

    download_target(target, settings, preserve_dir_permissions=True)

    assert stat.S_IMODE(preexisting_sibling.stat().st_mode) == 0o644
    assert stat.S_IMODE(downloaded_file.stat().st_mode) == 0o600
    assert stat.S_IMODE(info_json.stat().st_mode) == 0o600
    assert stat.S_IMODE(new_sidecar.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission modes only")
def test_output_dir_preserves_existing_download_root_and_creates_new_dir_private(
    settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from typer.testing import CliRunner

    from yt_agent.cli import app
    from yt_agent.models import DownloadTarget, VideoInfo
    from yt_agent.yt_dlp import DownloadExecution

    settings.download_root.mkdir(parents=True, mode=0o755)
    settings.download_root.chmod(0o755)
    settings.clips_root.mkdir(parents=True, mode=0o755)
    settings.clips_root.chmod(0o755)

    info = VideoInfo(
        video_id="abc123def45",
        title="Demo",
        channel="Demo Channel",
        upload_date="20260308",
        duration_seconds=90,
        extractor_key="youtube",
        webpage_url="https://www.youtube.com/watch?v=abc123def45",
        original_url="https://www.youtube.com/watch?v=abc123def45",
    )
    target = DownloadTarget(original_input="abc123def45", info=info)

    def make_fake_run(base_dir: Path):
        def _fake(args: list[str]) -> DownloadExecution:
            media = base_dir / "Demo Channel" / "20260308 - Demo [abc123def45].mp4"
            media.parent.mkdir(parents=True, exist_ok=True)
            media.write_bytes(b"mp4")
            return DownloadExecution(output_path=media, stdout=str(media))

        return _fake

    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)
    monkeypatch.setattr(
        "yt_agent.cli._resolve_download_inputs",
        lambda inputs, current_settings, **kwargs: ([target], []),
    )
    monkeypatch.setattr("yt_agent.yt_dlp.command_path", lambda: "/usr/bin/yt-dlp")
    monkeypatch.setattr("yt_agent.cli.index_manifest_record", lambda *args, **kwargs: None)

    monkeypatch.setattr("yt_agent.yt_dlp._run_download", make_fake_run(settings.download_root))
    same_result = CliRunner().invoke(
        app,
        [
            "download",
            "abc123def45",
            "--output-dir",
            str(settings.download_root),
            "--output",
            "json",
        ],
    )
    assert same_result.exit_code == 0, same_result.stderr
    assert stat.S_IMODE(settings.download_root.stat().st_mode) == 0o755
    assert stat.S_IMODE(settings.clips_root.stat().st_mode) == 0o755

    brand_new_dir = tmp_path / "new-private-output"
    monkeypatch.setattr("yt_agent.yt_dlp._run_download", make_fake_run(brand_new_dir))
    new_result = CliRunner().invoke(
        app,
        [
            "download",
            "abc123def45",
            "--output-dir",
            str(brand_new_dir),
            "--output",
            "json",
        ],
    )
    assert new_result.exit_code == 0, new_result.stderr
    assert stat.S_IMODE(brand_new_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(settings.download_root.stat().st_mode) == 0o755


@pytest.mark.parametrize("malicious_id", ["/audit/escaped", "../../etc/evil"])
def test_preview_and_transcription_default_paths_contain_video_id(
    settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, malicious_id: str
) -> None:
    from datetime import UTC, datetime

    from yt_agent.catalog import VideoUpsert
    from yt_agent.media_tools import plan_preview
    from yt_agent.transcript_tools import plan_local_transcription

    media = settings.download_root / "Channel" / "demo.mp4"
    media.parent.mkdir(parents=True, exist_ok=True)
    media.write_bytes(b"video")
    model = tmp_path / "model.bin"
    model.write_bytes(b"model")
    store = CatalogStore(settings.catalog_file)
    store.ensure_schema()
    store.upsert_video(
        VideoUpsert(
            video_id=malicious_id,
            title="Demo",
            channel="Channel",
            upload_date="2026-07-10",
            duration_seconds=60,
            extractor_key="youtube",
            webpage_url="https://www.youtube.com/watch?v=abc123def45",
            requested_input=None,
            source_query=None,
            output_path=media,
            info_json_path=None,
            downloaded_at=datetime.now(UTC).isoformat(),
            indexed_at=datetime.now(UTC).isoformat(),
        )
    )
    monkeypatch.setattr("yt_agent.media_tools.optional_tool_path", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        "yt_agent.transcript_tools.optional_tool_path", lambda name: f"/usr/bin/{name}"
    )

    preview_plan = plan_preview(settings, malicious_id)
    tx_plan = plan_local_transcription(settings, malicious_id, model_path=model)

    preview_root = (settings.clips_root / "previews").resolve(strict=False)
    tx_root = (settings.catalog_file.parent / "generated-transcripts").resolve(strict=False)
    assert preview_plan.contact_sheet_path.resolve(strict=False).relative_to(preview_root)
    assert tx_plan.output_path.resolve(strict=False).relative_to(tx_root)


def test_sanitize_multiline_terminal_text_and_stdout_exports(
    settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    from yt_agent.catalog import VideoUpsert
    from yt_agent.cli import app
    from yt_agent.models import SubtitleTrack, TranscriptSegment
    from yt_agent.security import sanitize_multiline_terminal_text

    osc52 = "\x1b]52;c;ZXZpbA==\x07"
    raw = f"line1{osc52}\tcol2\r\n\x1b[31mline2\x00"
    assert sanitize_multiline_terminal_text(raw) == "line1\tcol2\nline2"

    store = CatalogStore(settings.catalog_file)
    store.ensure_schema()
    store.upsert_video(
        VideoUpsert(
            video_id="abc123def45",
            title=f"Hello{osc52}World",
            channel="Channel",
            upload_date="2026-07-10",
            duration_seconds=60,
            extractor_key="youtube",
            webpage_url="https://www.youtube.com/watch?v=abc123def45",
            requested_input=None,
            source_query=None,
            output_path=None,
            info_json_path=None,
            downloaded_at="2026-07-10T00:00:00Z",
            indexed_at="2026-07-10T00:00:00Z",
        )
    )
    store.replace_transcripts(
        "abc123def45",
        [
            (
                SubtitleTrack(
                    "en", "manual", False, "vtt", settings.catalog_file.parent / "demo.en.vtt"
                ),
                [
                    TranscriptSegment(0, 0.0, 1.0, f"First{osc52} line"),
                    TranscriptSegment(1, 1.0, 2.0, "Second line"),
                ],
            )
        ],
    )
    monkeypatch.setattr("yt_agent.cli._load_settings", lambda config=None: settings)

    csv_result = CliRunner().invoke(app, ["export", "--format", "csv"])
    assert csv_result.exit_code == 0, csv_result.stderr
    assert "\x1b" not in csv_result.stdout
    assert "\x07" not in csv_result.stdout
    assert "\n" in csv_result.stdout
    assert "HelloWorld" in csv_result.stdout

    tx_result = CliRunner().invoke(app, ["transcripts", "export", "abc123def45"])
    assert tx_result.exit_code == 0, tx_result.stderr
    assert "\x1b" not in tx_result.stdout
    assert "\x07" not in tx_result.stdout
    assert "First line\n" in tx_result.stdout
    assert "Second line" in tx_result.stdout
