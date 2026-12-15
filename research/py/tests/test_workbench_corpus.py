"""真实归档只读集成与不依赖本机语料的破坏性负例。"""

import json
import shutil
from pathlib import Path

import pytest

from nq_research.workbench import corpus
from nq_research.workbench.evidence import (
    DOCUMENT,
    KIB,
    TOTAL,
    Invalid,
    Reader,
    checked,
    decode,
    digest,
    document,
    members,
)

ARCHIVE = Path(__file__).resolve().parents[3] / "artifacts/nq-v108-next-research"
MANIFEST = "data-manifest.json"
CSV_IDS = {
    "BTC-USDT": "daecffcd48d5dc557f777c6bf662ffb819b87ade68a6353fbf1af3d16e5f1b28",
    "ETH-USDT": "c8e265103883899102bd81105b93b01d640eae835256929f20015fbdc6bd86ef",
}


def snapshot(root):
    return {f.relative_to(root).as_posix(): digest(f.read_bytes()) for f in root.rglob("*") if f.is_file()}


@pytest.mark.skipif(not ARCHIVE.exists(), reason="本机无外部三年语料")
def test_real_archive_and_relocation(tmp_path):
    before = snapshot(ARCHIVE)
    assert len([k for k in before if k.startswith("raw/")]) == 534
    assert before[MANIFEST] == corpus.ORIGINAL_SHA
    with pytest.raises(Invalid, match="IDENTITY_MISMATCH"):
        corpus.register(ARCHIVE / MANIFEST, "a" * 64, tmp_path / "bad")
    first = tmp_path / "first"
    second = tmp_path / "second"
    result = corpus.register(ARCHIVE / MANIFEST, corpus.ORIGINAL_SHA, first)
    copy = tmp_path / "copy"
    copy.mkdir()
    for name in [MANIFEST, MANIFEST + ".sha256", *document(ARCHIVE / MANIFEST)["sha256"]]:
        (copy / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ARCHIVE / name, copy / name)
    shutil.copytree(ARCHIVE / "raw", copy / "raw")
    other = corpus.register(copy / MANIFEST, corpus.ORIGINAL_SHA, second)
    assert result["corpusId"] == other["corpusId"] == corpus.EXPOSURE_CORPUS
    assert result["registrationSha256"] != other["registrationSha256"]
    assert result["totalBars"] == 52608
    assert (result["clientCalls"], result["successfulPages"], result["failedCalls"]) == (178, 176, 2)
    assert document(first / "registration.json")["csvSha256"] == CSV_IDS
    for name in corpus.OUTPUTS - {"registration.json"}:
        assert (first / name).read_bytes() == (second / name).read_bytes()
    quality = document(first / "quality.json")["symbols"]
    for symbol in CSV_IDS:
        assert quality[symbol]["bars"] == quality[symbol]["unique"] == 26304
        assert all(quality[symbol][k] == 0 for k in corpus.ANOMALIES)
    calls = document(first / "pages.json")["attempts"]
    assert [(p["symbol"], p["page"], p["attempt"]) for p in calls if p["error"]] == [
        ("BTC-USDT", 66, 1),
        ("BTC-USDT", 79, 1),
    ]
    assert [p["page"] for p in calls if p["attempt"] == 2 and p["count"] == 300] == [66, 79]
    for call in calls:
        for file, fact in call["files"].items():
            assert fact == {"sha256": before[file], "bytes": (ARCHIVE / file).stat().st_size}
    frozen = snapshot(first)
    with pytest.raises(FileExistsError):
        corpus.register(copy / MANIFEST, corpus.ORIGINAL_SHA, first)
    with pytest.raises(Invalid, match="READ_ONLY_ARCHIVE"):
        corpus.register(copy / MANIFEST, corpus.ORIGINAL_SHA, copy / "new")
    broken = copy / "raw/BTC-USDT-001-1.response.txt"
    broken.write_bytes(b"corrupted")
    with pytest.raises(Invalid, match="IDENTITY_MISMATCH"):
        corpus.register(copy / MANIFEST, corpus.ORIGINAL_SHA, tmp_path / "bad")
    broken.unlink()
    with pytest.raises(Invalid, match="RAW_MEMBERS"):
        corpus.register(copy / MANIFEST, corpus.ORIGINAL_SHA, tmp_path / "bad")
    changed = (copy / MANIFEST).read_bytes() + b"\n"
    (copy / MANIFEST).write_bytes(changed)
    with pytest.raises(Invalid, match="VERSION_CONFLICT"):
        corpus.register(copy / MANIFEST, digest(changed), tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    assert before == snapshot(ARCHIVE) and frozen == snapshot(first)


@pytest.mark.parametrize(
    "column,bad",
    [
        (0, "3600000"),
        (0, "1"),
        (1, "1e0"),
        (1, "1."),
        (2, "NaN"),
        (3, "0"),
        (4, "3"),
        (5, "-1"),
        (6, "1" * 65),
        (7, 1.1),
        (8, "0"),
    ],
)
def test_decimal_grid_and_close(column, bad):
    row = ["0", "1.000", "2", "1", "1.01", "0", "3.0100", "0.0", "1"]
    precision = dict.fromkeys(corpus.FIELDS, 0)
    assert corpus.normalized_row(row, 0, precision) == b"0,1,2,1,1.01,0,3.01,0,1\n"
    row[column] = bad
    with pytest.raises(Invalid):
        corpus.normalized_row(row, 0, precision)


@pytest.mark.parametrize(
    "raw", [b'{"x":{"k":1,"k":2}}', b"[" * 17 + b"]" * 17, b"1.2", b"NaN", b'{"data":[[' + b" " * 2048 + b"]]}"]
)
def test_json(raw):
    with pytest.raises(Invalid):
        decode(raw, page=True)


def test_unsafe_paths_and_limits(tmp_path):
    path = tmp_path / "input"
    path.write_bytes(b"PK\x03\x04data")
    with pytest.raises(Invalid, match="COMPRESSED"):
        Reader().read(path)
    with pytest.raises(Invalid, match="UNSAFE_PATH"):
        checked(tmp_path / ".." / "input")
    for stem in ("../raw/BTC-USDT-001-1", "raw/btc-usdt-001-1", "raw/BTC-USDT-001-4"):
        with pytest.raises(Invalid, match="UNSAFE_PATH"):
            corpus.inventory(
                tmp_path,
                json.dumps([{stem + x: "a" * 64 for x in (".request.json", ".ok.json", ".response.txt")}]).encode(),
            )
    for limit in (16 * KIB, 256 * KIB, DOCUMENT, 8 * 1024 * KIB):
        with path.open("wb") as stream:
            stream.truncate(limit + 1)
        with pytest.raises(Invalid, match="LIMIT_EXCEEDED"):
            Reader().read(path, limit)
    with path.open("wb") as stream:
        stream.truncate(DOCUMENT)
    reader = Reader()
    for _ in range(TOTAL // DOCUMENT):
        reader.reserve(path, DOCUMENT)
    with pytest.raises(Invalid, match="LIMIT_EXCEEDED"):
        reader.reserve(path, DOCUMENT)
    with pytest.raises(Invalid, match="LIMIT_EXCEEDED"):
        members(tmp_path, 0)
    alias = tmp_path / "alias"
    alias.hardlink_to(path)
    with pytest.raises(Invalid, match="UNSAFE_PATH"):
        checked(alias)
