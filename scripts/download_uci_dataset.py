"""Download UCI dataset #498 without modifying the source archive."""

from __future__ import annotations

import argparse
import hashlib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/498/incident%2Bmanagement%2Bprocess%2Benriched%2Bevent%2Blog.zip"
EXPECTED_SHA256 = "6294E29A311647306BFDFC85783F7DF66517C197B9CD49AA5EE36BA9C525D1D6"
DEFAULT_DESTINATION = ROOT / "data" / "raw" / "incident_management_process_enriched_event_log.zip"


def archive_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def download(destination: Path = DEFAULT_DESTINATION, force: bool = False) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        with zipfile.ZipFile(destination) as archive:
            if archive.testzip() is None and any(Path(name).name == "incident_event_log.csv" for name in archive.namelist()):
                observed_hash = archive_sha256(destination)
                if observed_hash != EXPECTED_SHA256:
                    raise ValueError(f"Existing UCI archive SHA-256 mismatch: {observed_hash}.")
                return destination
        raise ValueError(f"Existing archive is invalid; move it aside or pass --force: {destination}")

    temporary = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(URL, headers={"User-Agent": "CarePulse academic dataset preparation"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as output:
            if response.status != 200:
                raise RuntimeError(f"UCI returned HTTP {response.status}.")
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        with zipfile.ZipFile(temporary) as archive:
            bad_member = archive.testzip()
            if bad_member or not any(Path(name).name == "incident_event_log.csv" for name in archive.namelist()):
                raise ValueError("Downloaded file is not the expected UCI incident event-log archive.")
        observed_hash = archive_sha256(temporary)
        if observed_hash != EXPECTED_SHA256:
            raise ValueError(f"Downloaded UCI archive SHA-256 mismatch: {observed_hash}.")
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the public UCI incident event log #498.")
    parser.add_argument("--force", action="store_true", help="Replace the local raw archive with the UCI download.")
    parser.add_argument("--destination", type=Path, default=DEFAULT_DESTINATION)
    args = parser.parse_args()
    path = download(args.destination, args.force)
    print(f"UCI raw archive ready: {path}")
    print("The original ZIP is preserved unchanged; derived files are written separately by src.data_preparation.")


if __name__ == "__main__":
    main()
