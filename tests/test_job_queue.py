import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from yt_agent.errors import InvalidInputError
from yt_agent.job_queue import JobQueue


def test_queue_connection_context_closes_handle(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path / "jobs.sqlite")
    queue.ensure_schema()

    with queue.connect() as conn:
        conn.execute("SELECT 1").fetchone()

    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        conn.execute("SELECT 1")


def test_queue_persists_and_claims_only_once(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path / "jobs.sqlite")
    queue.ensure_schema()
    added = queue.add(
        "download",
        "abc123def45",
        options={"audio": True},
        max_retries=2,
    )

    reopened = JobQueue(queue.path)
    job = reopened.get(added.job_id)
    assert job is not None
    assert job.options == {"audio": True}
    assert job.max_attempts == 3

    claimed = reopened.claim_next()
    assert claimed is not None
    assert claimed.status == "running"
    assert claimed.attempts == 1
    assert reopened.claim_next() is None

    completed = reopened.complete(claimed.job_id)
    assert completed.status == "completed"


def test_queue_recovers_job_abandoned_by_interrupted_worker(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path / "jobs.sqlite")
    queue.ensure_schema()
    queue.add("sync", "abc123def45")
    claimed = queue.claim_next()
    assert claimed is not None and claimed.status == "running"

    assert queue.recover_running() == 1
    recovered = queue.peek_next()
    assert recovered is not None
    assert recovered.status == "pending"
    assert recovered.attempts == 1
    assert recovered.last_error == "Recovered after an interrupted queue worker."


def test_queue_failure_uses_bounded_backoff_and_manual_retry(tmp_path: Path, monkeypatch) -> None:
    import yt_agent.job_queue as job_queue

    current = datetime(2026, 7, 10, tzinfo=UTC)
    monkeypatch.setattr(job_queue, "_now", lambda: current)
    queue = JobQueue(tmp_path / "jobs.sqlite")
    queue.ensure_schema()
    added = queue.add("index", "abc123def45", max_retries=1)
    claimed = queue.claim_next()
    assert claimed is not None

    pending = queue.fail(claimed.job_id, "temporary failure")
    assert pending.status == "pending"
    assert pending.available_at == (current + timedelta(seconds=1)).isoformat()
    assert queue.peek_next() is None

    current += timedelta(seconds=1)
    second = queue.claim_next()
    assert second is not None
    failed = queue.fail(second.job_id, "permanent failure")
    assert failed.status == "failed"
    assert failed.retries_remaining == 0

    retried = queue.retry(added.job_id)
    assert retried.status == "pending"
    assert retried.attempts == 0
    assert retried.last_error is None


def test_queue_cancel_and_input_validation(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path / "jobs.sqlite")
    queue.ensure_schema()
    job = queue.add("sync", "https://www.youtube.com/playlist?list=PL123")
    assert queue.cancel(job.job_id).status == "cancelled"

    with pytest.raises(InvalidInputError, match="operation"):
        queue.add("shell", "echo unsafe")
    with pytest.raises(InvalidInputError, match="between 0 and 10"):
        queue.add("download", "abc123def45", max_retries=11)
    retried = queue.retry(job.job_id)
    claimed = queue.claim_next()
    assert claimed is not None and claimed.job_id == retried.job_id
    queue.complete(claimed.job_id)
    with pytest.raises(InvalidInputError, match="cannot be cancelled"):
        queue.cancel(claimed.job_id)


def test_execute_queue_job_download_succeeds_without_type_error(settings, monkeypatch) -> None:
    from yt_agent import cli
    from yt_agent.models import DownloadTarget, VideoInfo
    from yt_agent.yt_dlp import DownloadExecution

    info = VideoInfo(
        video_id="abc123def45",
        title="Queued Demo",
        channel="Demo Channel",
        upload_date="2026-07-10",
        duration_seconds=30,
        extractor_key="youtube",
        webpage_url="https://www.youtube.com/watch?v=abc123def45",
        original_url="https://www.youtube.com/watch?v=abc123def45",
    )
    target = DownloadTarget(original_input="abc123def45", info=info)
    downloaded_file = settings.download_root / "Demo Channel" / "queued.mp4"

    def fake_download_target(item, current_settings, **kwargs):
        downloaded_file.parent.mkdir(parents=True, exist_ok=True)
        downloaded_file.write_bytes(b"video")
        return DownloadExecution(output_path=downloaded_file, stdout=str(downloaded_file))

    monkeypatch.setattr(
        "yt_agent.cli._resolve_download_inputs",
        lambda inputs, current_settings, **kwargs: ([target], []),
    )
    monkeypatch.setattr("yt_agent.yt_dlp.download_target", fake_download_target)
    monkeypatch.setattr("yt_agent.cli.index_manifest_record", lambda *args, **kwargs: None)

    queue = JobQueue(settings.catalog_file.parent / "jobs.sqlite")
    queue.ensure_schema()
    added = queue.add("download", "abc123def45", options={"audio": False})
    claimed = queue.claim_next()
    assert claimed is not None and claimed.job_id == added.job_id

    cli._execute_queue_job(claimed, settings)

    assert downloaded_file.is_file()


def test_execute_queue_job_sync_dispatches_saved_source_and_falls_back_for_url(
    settings, monkeypatch
) -> None:
    from yt_agent import cli
    from yt_agent.sync import SourceStore, SyncReport, source_store_path

    store = SourceStore(source_store_path(settings))
    store.add(
        "my-channel",
        "channel",
        "https://www.youtube.com/@example",
    )
    sync_calls: list[dict[str, object]] = []
    index_calls: list[tuple[str, dict[str, object]]] = []

    def fake_run_sync(current_settings, **kwargs):
        sync_calls.append(kwargs)
        return SyncReport(
            dry_run=False,
            index=bool(kwargs.get("index", True)),
            download=bool(kwargs.get("download", False)),
            sources=1,
            items=(),
        )

    monkeypatch.setattr("yt_agent.cli.run_sync", fake_run_sync)
    monkeypatch.setattr(
        "yt_agent.cli.index_target",
        lambda current_settings, target, **kwargs: index_calls.append((target, kwargs)),
    )

    queue = JobQueue(settings.catalog_file.parent / "jobs.sqlite")
    queue.ensure_schema()
    saved_job = queue.add("sync", "my-channel", options={"download": True})
    url_job = queue.add(
        "sync",
        "https://www.youtube.com/watch?v=abc123def45",
        options={"fetch_subs": True, "auto_subs": False, "lang": "en.*"},
    )

    claimed_saved = queue.claim_next()
    assert claimed_saved is not None and claimed_saved.job_id == saved_job.job_id
    cli._execute_queue_job(claimed_saved, settings)

    claimed_url = queue.claim_next()
    assert claimed_url is not None and claimed_url.job_id == url_job.job_id
    cli._execute_queue_job(claimed_url, settings)

    assert sync_calls == [{"names": ["my-channel"], "index": True, "download": True}]
    assert index_calls == [
        (
            "https://www.youtube.com/watch?v=abc123def45",
            {"fetch_subs": True, "auto_subs": False, "lang": "en.*"},
        )
    ]
