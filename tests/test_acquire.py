"""Exercise public-download validation and receipt custody with synthetic bytes."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from kinship.cli.research import main
from kinship.research.acquire import FILES, retain, validate_payload


@pytest.mark.parametrize("format", ["pdf", "xlsx", "csv"])
def test_challenge_is_not_a_document(format: str) -> None:
    with pytest.raises(ValueError):
        validate_payload(b"<!DOCTYPE html><title>Please log in</title>", format)


@pytest.mark.parametrize(
    "body",
    [b"NY,2020,5,120\n", b"NY,2020,1,nan\n", b"NY,2020,1,120\nNY,2020,1,121\n", b"NY,2020,1\n"],
)
def test_malformed_housing_observations_fail(body: bytes) -> None:
    with pytest.raises(ValueError):
        validate_payload(body, "csv")


def test_supported_containers() -> None:
    validate_payload(b"%PDF-1.7\nsynthetic\n%%EOF\n", "pdf")
    validate_payload(b"NY,2020,1,120\r\nNY,2020,2,121\r\n", "csv")
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", "<workbook/>")
    validate_payload(stream.getvalue(), "xlsx")


def test_receipt_matches_content_and_preserves_prior_versions(tmp_path: Path) -> None:
    key = "fhfa-state-hpi"
    first = b"NY,2020,1,120\n"
    later = b"NY,2020,1,121\n"
    receipt = retain(tmp_path, key, first, FILES[key].url, "2026-12-05T00:00:00+00:00")
    revised = retain(tmp_path, key, later, FILES[key].url, "2026-12-06T00:00:00+00:00")
    assert receipt.sha256 == hashlib.sha256(first).hexdigest()
    assert (tmp_path / receipt.file).read_bytes() == first
    assert (tmp_path / revised.file).read_bytes() == later
    assert receipt.file != revised.file
    receipts = list((tmp_path / ".cache/research/downloads").rglob("receipt-*.json"))
    assert len(receipts) == 2
    assert {json.loads(path.read_text())["bytes"] for path in receipts} == {len(first)}


def test_invalid_response_creates_no_cache(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        retain(tmp_path, "nara-m334", b"login", FILES["nara-m334"].url, "2026-12-05")
    assert not list(tmp_path.iterdir())


def test_catalog_is_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def reject_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("Listing sources must not contact a server")

    monkeypatch.setattr("kinship.research.acquire.urlopen", reject_network)
    assert main(["--root", str(tmp_path), "acquire", "--list"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == set(FILES)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("name", ["../escape.txt", "/absolute.txt", "windows\\escape.txt", "C:escape.txt"])
def test_public_zip_rejects_unsafe_member_paths(name: str) -> None:
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr(name, "synthetic")
    with pytest.raises(ValueError, match="unsafe member"):
        validate_payload(stream.getvalue(), "zip")


def test_public_zip_and_gazetteer_validation() -> None:
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("data/places.txt", "synthetic")
    validate_payload(stream.getvalue(), "zip")
    validate_payload(b"GEOID\tNAME\tINTPTLAT\tINTPTLONG\n01\tExample\t10\t20\n", "tsv")
    for payload in (b"\n", b"not GEOID NAME INTPTLAT INTPTLONG", b"<html>login</html>"):
        with pytest.raises(ValueError):
            validate_payload(payload, "tsv")


def test_sparse_large_archive_validation_and_size_boundary(tmp_path: Path) -> None:
    """Validate a sparse archive above the former limit without reading it all."""
    from kinship.research.acquire import validate_file
    from kinship.research.limits import MAX_ARCHIVE_BYTES

    path = tmp_path / "large.pdf"
    with path.open("wb") as stream:
        stream.write(b"%PDF-1.7\n")
        stream.seek(60 * 1024**2)
        stream.write(b"\n%%EOF\n")
    validate_file(path, "pdf")
    with path.open("r+b") as stream:
        stream.truncate(MAX_ARCHIVE_BYTES + 1)
    with pytest.raises(ValueError, match="5 GiB"):
        validate_file(path, "pdf")


def test_download_streams_and_rejects_actual_overflow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Check actual transferred bytes even when an advertised length is missing."""
    from email.message import Message

    from kinship.research.acquire import download

    class Response(io.BytesIO):
        """Provide an unauthenticated synthetic response with bounded read calls."""

        headers = Message()

        def read(self, size: int | None = -1) -> bytes:
            assert size is not None and 0 < size <= 8
            return super().read(size)

        def geturl(self) -> str:
            return "https://example.org/document"

    monkeypatch.setattr("kinship.research.acquire.STREAM_CHUNK_BYTES", 8)
    monkeypatch.setattr("kinship.research.acquire.MAX_ARCHIVE_BYTES", 32)
    monkeypatch.setattr("kinship.research.acquire.urlopen", lambda *args, **kwargs: Response(b"%PDF-1.7\nexample\n%%EOF"))
    path = tmp_path / "source.pdf"
    assert download(FILES["nara-m334"], path) == "https://example.org/document"
    assert path.read_bytes().endswith(b"%%EOF")
    monkeypatch.setattr("kinship.research.acquire.urlopen", lambda *args, **kwargs: Response(b"x" * 33))
    with pytest.raises(ValueError, match="5 GiB"):
        download(FILES["nara-m334"], tmp_path / "overflow.pdf")


def test_interrupted_retention_never_exposes_partial_digest_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep failed copies out of content-addressed files and committed receipts."""
    from typing import BinaryIO

    def interrupted(source: BinaryIO, destination: BinaryIO) -> tuple[int, str]:
        destination.write(b"partial")
        raise OSError("synthetic interrupted transfer")

    monkeypatch.setattr("kinship.research.acquire._copy_stream", interrupted)
    with pytest.raises(OSError, match="interrupted"):
        retain(tmp_path, "nara-m334", b"%PDF-1.7\n%%EOF", FILES["nara-m334"].url, "2026-12-05")
    assert not list(tmp_path.rglob("source.*"))
    assert not list(tmp_path.rglob("receipt-*.json"))
    assert not list(tmp_path.rglob(".incoming-*"))
