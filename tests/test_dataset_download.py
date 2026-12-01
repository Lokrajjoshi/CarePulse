import hashlib
import io
import zipfile

import pytest

from scripts import download_uci_dataset


def archive_bytes():
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("incident_event_log.csv", "number,incident_state\nINC-1,Closed\n")
    return output.getvalue()


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.stream = io.BytesIO(payload)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.stream.close()

    def read(self, size=-1):
        return self.stream.read(size)


def test_existing_archive_is_accepted_only_when_zip_and_hash_match(tmp_path, monkeypatch):
    path = tmp_path / "uci.zip"
    payload = archive_bytes()
    path.write_bytes(payload)
    monkeypatch.setattr(download_uci_dataset, "EXPECTED_SHA256", hashlib.sha256(payload).hexdigest().upper())
    assert download_uci_dataset.download(path) == path

    monkeypatch.setattr(download_uci_dataset, "EXPECTED_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        download_uci_dataset.download(path)


def test_download_verifies_and_preserves_the_published_archive(tmp_path, monkeypatch):
    path = tmp_path / "uci.zip"
    payload = archive_bytes()
    monkeypatch.setattr(download_uci_dataset, "EXPECTED_SHA256", hashlib.sha256(payload).hexdigest().upper())
    monkeypatch.setattr(download_uci_dataset.urllib.request, "urlopen", lambda *_args, **_kwargs: FakeResponse(payload))

    result = download_uci_dataset.download(path, force=True)
    assert result.read_bytes() == payload
    assert download_uci_dataset.archive_sha256(result) == download_uci_dataset.EXPECTED_SHA256


def test_download_rejects_an_unexpected_archive_hash(tmp_path, monkeypatch):
    payload = archive_bytes()
    monkeypatch.setattr(download_uci_dataset, "EXPECTED_SHA256", "0" * 64)
    monkeypatch.setattr(download_uci_dataset.urllib.request, "urlopen", lambda *_args, **_kwargs: FakeResponse(payload))

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        download_uci_dataset.download(tmp_path / "uci.zip", force=True)
    assert not (tmp_path / "uci.zip").exists()
