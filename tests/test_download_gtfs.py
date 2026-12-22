from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, Mock
from zipfile import BadZipFile, ZipFile, ZIP_STORED

import pytest
import requests

from ingestion import download_gtfs as downloader


GTFS_FILES = {
    "source/routes.txt": b"route-content",
    "source/stops.txt": b"stop-content",
    "trips.txt": b"trip-content",
    "stop_times.txt": b"stop-time-content",
    "source/agency.TXT": b"agency-content",
    "readme.md": b"ignore-me",
    "empty/": b""
}


def _zip_bytes(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


@pytest.fixture
def fake_http(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    response = MagicMock()
    response.__enter__.return_value = response
    request = Mock(return_value=response)
    monkeypatch.setattr(downloader.requests, "get", request)
    return request, response


def _provide_response(response, payload, content_length=True):
    response.headers = {"Content-Length": str(len(payload))} if content_length else {}
    response.iter_content.return_value = iter([
        payload[:100], b"", payload[100:]
    ])


@pytest.fixture
def old_gtfs(tmp_path):
    destination = tmp_path / "data/raw/gtfs"
    destination.mkdir(parents=True)
    (destination / "old.txt").write_bytes(b"old-data")
    return destination


def _assert_old_data_preserved(old_gtfs):
    assert {file.name: file.read_bytes() for file in old_gtfs.iterdir()} == {
        "old.txt": b"old-data"
    }
    assert list(old_gtfs.parent.iterdir()) == [old_gtfs]


@pytest.mark.parametrize("existing", [True, False])
@pytest.mark.parametrize("content_length", [True, False])
def test_download_gtfs_success(fake_http, tmp_path, existing, content_length):
    request, response = fake_http
    destination = tmp_path / "data/raw/gtfs"
    if existing:
        destination.mkdir(parents=True)
        (destination / "old.txt").write_bytes(b"old-data")

    _provide_response(response, _zip_bytes(GTFS_FILES), content_length)

    assert downloader.download_gtfs() is True

    assert {file.name: file.read_bytes() for file in destination.iterdir()} == {
        Path(name).name: content for name, content in GTFS_FILES.items()
        if name.lower().endswith(".txt")
    }
    assert list(destination.parent.iterdir()) == [destination]
    request.assert_called_once_with(downloader.GTFS_URL, stream=True, timeout=(10, 300))
    response.raise_for_status.assert_called_once_with()
    response.iter_content.assert_called_once_with(chunk_size=1024 * 1024)


@pytest.mark.parametrize("defect, error_type, message", [
    ("missing_file", ValueError, "Fichiers GTFS manquants"),
    ("duplicate_file", ValueError, "Fichier GTFS en double"),
    ("invalid_zip", BadZipFile, "File is not a zip file"),
    ("corrupt_zip", ValueError, "Archive ZIP corrompue"),
    ("incomplete", ValueError, "Téléchargement incomplet")
])
def test_invalid_archive_preserves_old_data(fake_http, old_gtfs, defect, error_type, message):
    _, response = fake_http
    files = GTFS_FILES.copy()
    if defect == "missing_file":
        files.pop("source/routes.txt")
    if defect == "duplicate_file":
        files["another/routes.txt"] = b"duplicate"

    payload = _zip_bytes(files)
    if defect == "invalid_zip":
        payload = b"not-a-zip"
    if defect == "corrupt_zip":
        payload = payload.replace(b"route-content", b"route-corrupt", 1)

    _provide_response(response, payload)
    if defect == "incomplete":
        response.headers["Content-Length"] = str(len(payload) + 1)

    with pytest.raises(error_type, match=message):
        downloader.download_gtfs()

    _assert_old_data_preserved(old_gtfs)


def test_http_error_preserves_old_data(fake_http, old_gtfs):
    _, response = fake_http
    response.raise_for_status.side_effect = requests.HTTPError("HTTP error")

    with pytest.raises(requests.HTTPError):
        downloader.download_gtfs()

    _assert_old_data_preserved(old_gtfs)


def test_interrupted_download_preserves_old_data(fake_http, old_gtfs):
    _, response = fake_http
    response.headers = {}

    def interrupted_stream():
        yield b"partial archive"
        raise requests.ConnectionError("Interrupted download")

    response.iter_content.return_value = interrupted_stream()

    with pytest.raises(requests.ConnectionError):
        downloader.download_gtfs()

    _assert_old_data_preserved(old_gtfs)


def test_failed_extraction_preserves_old_data(fake_http, old_gtfs, monkeypatch):
    _, response = fake_http
    _provide_response(response, _zip_bytes(GTFS_FILES))
    monkeypatch.setattr(downloader.shutil, "copyfileobj", Mock(side_effect=OSError("Extraction failed")))

    with pytest.raises(OSError, match="Extraction failed"):
        downloader.download_gtfs()

    _assert_old_data_preserved(old_gtfs)


@pytest.mark.parametrize("existing", [True, False])
def test_failed_replacement_preserves_old_data(fake_http, tmp_path, monkeypatch, existing):
    _, response = fake_http
    _provide_response(response, _zip_bytes(GTFS_FILES))

    destination = tmp_path / "data/raw/gtfs"
    if existing:
        destination.mkdir(parents=True)
        (destination / "old.txt").write_bytes(b"old-data")

    original_replace = Path.replace

    def replace(path, target):
        if path.name == "gtfs_new":
            raise OSError("Replacement failed")
        return original_replace(path, target)

    monkeypatch.setattr(Path, "replace", replace)

    with pytest.raises(OSError, match="Replacement failed"):
        downloader.download_gtfs()

    if existing:
        _assert_old_data_preserved(destination)
    else:
        assert not destination.exists()
        assert list(destination.parent.iterdir()) == []


def test_failed_replacement_and_restoration_preserve_backup(
    fake_http, old_gtfs, monkeypatch
):
    _, response = fake_http
    _provide_response(response, _zip_bytes(GTFS_FILES))
    backup = old_gtfs.parent / "gtfs_previous"
    original_replace = Path.replace

    def replace(path, target):
        if path.name == "gtfs_new":
            raise OSError("Replacement failed")
        if path.name == "gtfs_previous":
            raise OSError("Restoration failed")
        return original_replace(path, target)

    monkeypatch.setattr(Path, "replace", replace)

    with pytest.raises(OSError) as error:
        downloader.download_gtfs()

    assert backup.is_dir()
    assert (backup / "old.txt").read_bytes() == b"old-data"
    assert not old_gtfs.exists()
    assert list(backup.parent.iterdir()) == [backup]
    assert "gtfs_previous" in str(error.value)
    assert "Replacement failed" in str(error.value)
    assert "Restoration failed" in str(error.value)

    # La sauvegarde reste utilisable lorsque le probleme disque est resolu.
    monkeypatch.setattr(Path, "replace", original_replace)
    backup.replace(old_gtfs)
    _assert_old_data_preserved(old_gtfs)


@pytest.mark.parametrize("existing", [True, False])
def test_pending_backup_blocks_download(fake_http, tmp_path, existing):
    request, response = fake_http
    _provide_response(response, _zip_bytes(GTFS_FILES))

    destination = tmp_path / "data/raw/gtfs"
    backup = destination.parent / "gtfs_previous"
    backup.mkdir(parents=True)
    (backup / "old.txt").write_bytes(b"old-data")

    if existing:
        destination.mkdir()
        (destination / "current.txt").write_bytes(b"current-data")

    with pytest.raises(FileExistsError, match="gtfs_previous"):
        downloader.download_gtfs()

    request.assert_not_called()
    assert (backup / "old.txt").read_bytes() == b"old-data"
    if existing:
        assert (destination / "current.txt").read_bytes() == b"current-data"
    else:
        assert not destination.exists()


def test_backup_appearing_during_download_is_not_overwritten(fake_http, old_gtfs):
    _, response = fake_http
    payload = _zip_bytes(GTFS_FILES)
    backup = old_gtfs.parent / "gtfs_previous"
    response.headers = {"Content-Length": str(len(payload))}

    def stream():
        yield payload[:100]
        backup.mkdir()
        (backup / "older.txt").write_bytes(b"older-data")
        yield payload[100:]

    response.iter_content.return_value = stream()

    with pytest.raises(FileExistsError, match="gtfs_previous"):
        downloader.download_gtfs()

    assert (old_gtfs / "old.txt").read_bytes() == b"old-data"
    assert (backup / "older.txt").read_bytes() == b"older-data"
    assert set(old_gtfs.parent.iterdir()) == {old_gtfs, backup}


def test_backup_cleanup_failure_keeps_new_data_and_blocks_retry(
    fake_http, old_gtfs, monkeypatch
):
    request, response = fake_http
    _provide_response(response, _zip_bytes(GTFS_FILES))
    backup = old_gtfs.parent / "gtfs_previous"
    original_rmtree = downloader.shutil.rmtree

    def rmtree(path, *args, **kwargs):
        if Path(path).name == "gtfs_previous":
            raise OSError("Backup cleanup failed")
        return original_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(downloader.shutil, "rmtree", rmtree)

    with pytest.raises(OSError, match="Backup cleanup failed") as error:
        downloader.download_gtfs()

    assert "Nouvelles données GTFS installées" in str(error.value)
    assert "gtfs_previous" in str(error.value)
    assert (backup / "old.txt").read_bytes() == b"old-data"
    assert (old_gtfs / "routes.txt").read_bytes() == b"route-content"
    assert not (old_gtfs / "old.txt").exists()
    assert set(old_gtfs.parent.iterdir()) == {old_gtfs, backup}

    with pytest.raises(FileExistsError, match="gtfs_previous"):
        downloader.download_gtfs()

    request.assert_called_once()
