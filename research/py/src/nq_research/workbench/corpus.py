"""核验 OKX 小时归档。全窗只做质量检查，探索阶段按天限长读取。"""

from __future__ import annotations

import hashlib
import os
import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, BinaryIO

from .evidence import (
    CSV_LIMIT,
    KIB,
    Document,
    Reader,
    canonical,
    check_hash,
    checked,
    decode,
    document,
    fresh_directory,
    identity,
    members,
    require,
    write_doc,
)

SYMBOLS = ("BTC-USDT", "ETH-USDT")
FIELDS = "ts o h l c vol volCcy volCcyQuote confirm".split()
HEADER = (",".join(FIELDS) + "\n").encode()
ENDPOINT = "https://www.okx.com/api/v5/market/history-candles"
HOUR = 3_600_000
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
ARCHIVE = "okx-hourly-archive.v1"
ORIGINAL = "okx-spot-hourly-offline.20261209.v1"
ORIGINAL_SHA = "f467d6ce999462a6de2ecb7f1c2dcd7e11fa076155f38aa1d8e5001c9959d7f6"
# 既有暴露登记仅适用于这个已核对的内容身份，包含逐日哈希和字节位置，不含本机目录。
EXPOSURE_CORPUS = "80d7f80391301394fea2a2e5909e1d94b6ce0e3e5f9721cd1a5d0cea8c82a04a"
REGISTRATION = "research-corpus-registration.v1"
OUTPUTS = {"registration.json", "pages.json", "quality.json", "day-index.json"}
ANOMALIES = ("missing", "duplicate", "unexpected", "invalid", "unclosed")


def instant(value: str) -> datetime:
    require(
        isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|\+00:00)", value),
        "UTC_REQUIRED",
    )
    return datetime.fromisoformat(value)


def millis(value: datetime) -> int:
    return (value - EPOCH) // timedelta(milliseconds=1)


def check_manifest(m: Document) -> tuple[int, int]:
    keys = {
        "authority",
        "clocks",
        "contractGitBlob",
        "endpoint",
        "fieldOrder",
        "hoursPerSymbol",
        "interval",
        "market",
        "numericIdentity",
        "pageRecovery",
        "sha256",
        "source",
        "status",
        "symbols",
        "transport",
        "units",
        "utcHalfOpen",
        "version",
    }
    require(
        set(m) == keys
        and m["market"] == "SPOT"
        and m["source"] == "OKX_OFFICIAL_PUBLIC"
        and m["status"] == "FROZEN"
        and m["interval"] == "1H"
        and m["endpoint"] == ENDPOINT
        and m["units"] == "ts Unix ms; OHLC USDT per base; vol base; volCcy and volCcyQuote USDT; confirm=1"
        and m["numericIdentity"]
        == "Decimal exact; CSV UTF-8 LF canonical fixed point without fractional trailing zeroes"
        and m["symbols"] == list(SYMBOLS)
        and m["fieldOrder"] == FIELDS,
        "ARCHIVE_CONTRACT",
    )
    require(re.fullmatch(r"okx-spot-hourly-offline\.\d{8}\.v[1-9]\d{0,5}", m["version"]), "ARCHIVE_VERSION")
    require(
        m["clocks"]
        == {
            "observed": "per-attempt receipt observedAt, actual connector acquisition",
            "closeBoundary": "ts+3600000 ms exclusive; final included instant boundary minus 1ms",
            "assumedAvailability": "closed hour boundary in retrospective designs only; original delivery latency unknown",
        },
        "CLOCK_CONTRACT",
    )
    start, end = map(instant, m["utcHalfOpen"])
    hours = m["hoursPerSymbol"]
    require(
        type(hours) is int
        and 0 < hours <= 26304
        and start.time() == end.time() == datetime.min.time()
        and end - start == timedelta(hours=hours),
        "COVERAGE",
    )
    expected = {
        "verify_corpus.py",
        "okx-api-contract.md",
        "raw-inventory.json",
        "data-quality-report.json",
        *(f"normalized/{s}.csv" for s in SYMBOLS),
    }
    require(isinstance(m["sha256"], dict) and set(m["sha256"]) == expected, "MANIFEST_MEMBERS")
    for value in m["sha256"].values():
        check_hash(value)
    return millis(start), hours


def inventory(root: Path, raw: bytes) -> dict[str, str]:
    entries = decode(raw)
    require(isinstance(entries, list) and len(entries) <= 600, "LIMIT_EXCEEDED")
    hashes: dict[str, str] = {}
    counts = dict.fromkeys(SYMBOLS, 0)
    for group in entries:
        require(isinstance(group, dict) and len(group) == 3, "INVENTORY_GROUP")
        names = sorted(group)
        stem = names[0].split(".")[0]
        match = re.fullmatch(r"raw/(BTC-USDT|ETH-USDT)-[0-9]{3}-[1-3]", stem)
        require(match, "UNSAFE_PATH")
        counts[stem[4:12]] += 1
        require(counts[stem[4:12]] <= 300, "LIMIT_EXCEEDED")
        require(
            any(
                set(names) == {stem + ".request.json", stem + ".response.txt", stem + suffix}
                for suffix in (".ok.json", ".error.json")
            ),
            "INVENTORY_GROUP",
        )
        for name, h in group.items():
            check_hash(h)
            require(name not in hashes, "DUPLICATE_MEMBER")
            hashes[name] = h
    require(members(root / "raw", 1800) == {k[4:] for k in hashes}, "RAW_MEMBERS")
    return hashes


def normalized_row(row: list[str], timestamp: int, precision: dict[str, int]) -> bytes:
    require(isinstance(row, list) and len(row) == 9 and all(isinstance(v, str) for v in row), "BAR_FIELDS")
    require(row[0] == str(timestamp) and timestamp % HOUR == 0, "HOUR_ORDER")
    require(row[-1] == "1", "UNCLOSED")
    fields = [row[0]]
    for key, value in zip(FIELDS[1:8], row[1:8], strict=True):
        require(len(value) <= 64 and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value), "INVALID_DECIMAL")
        digits = len(value.partition(".")[2])
        precision[key] = max(precision[key], digits)
        exact = format(Decimal(value), "f")
        fields.append(exact.rstrip("0").rstrip(".") if digits else exact)
    o, h, low, c = map(Decimal, fields[1:5])
    require(0 < low <= min(o, c) <= max(o, c) <= h, "INVALID_OHLC")
    return (",".join([*fields, "1"]) + "\n").encode("ascii")


def page_attempt(
    root: Path, reader: Reader, hashes: dict[str, str], symbol: str, page: int, attempt: int, lo: int, size: int
) -> tuple[Document, list[list[str]]]:
    stem = f"raw/{symbol}-{page:03}-{attempt}"
    ok = stem + ".ok.json" in hashes
    terminal = stem + (".ok.json" if ok else ".error.json")
    request = stem + ".request.json"
    response = stem + ".response.txt"
    require(request in hashes, "MISSING_PAGE")
    req_data = reader.read(root / request, 16 * KIB, hashes[request])
    receipt_data = reader.read(root / terminal, 16 * KIB, hashes[terminal])
    body = reader.read(root / response, 256 * KIB, hashes[response])
    q, receipt = decode(req_data), decode(receipt_data)
    hi = lo + size * HOUR
    args = dict(instId=symbol, bar="1H", history=True, before=str(lo - 1), after=str(hi), limit=size)
    expected = dict(
        file=stem,
        requestAt=q["requestAt"],
        attempt=attempt,
        sequence=q["sequence"],
        page=page,
        lo=lo,
        hi=hi,
        args=args,
        method="GET",
        publicEndpoint=ENDPOINT,
        transport="OKX official public MCP market_get_candles",
    )
    require(type(q["sequence"]) is int and canonical(q) == canonical(expected), "REQUEST_MISMATCH")
    observed = instant(receipt["observedAt"])
    require(instant(q["requestAt"]) <= observed and millis(observed) >= hi, "OBSERVATION_TIME")
    expected_receipt = dict(
        observedAt=receipt["observedAt"],
        sha256=hashes[response],
        byteCount=len(body),
        count=size if ok else 0,
        error=None if ok else "CONNECTOR_ERROR",
        sourceBytes="connector response text / origin HTTP headers unavailable",
    )
    require(canonical(receipt) == canonical(expected_receipt), "RECEIPT_MISMATCH")
    rows = []
    if ok:
        value = decode(body, page=True)
        require(
            value["code"] == "0"
            and value["msg"] == ""
            and isinstance(value["data"], list)
            and len(value["data"]) == size,
            "RESPONSE_COUNT",
        )
        rows = value["data"]
    else:
        failure = body.decode("utf-8").strip()
        require(failure, "EMPTY_FAILURE")
        if failure.startswith("{"):
            require(decode(body).get("code") != "0", "FAILURE_CONTAINS_SUCCESS")
    record = dict(
        symbol=symbol,
        page=page,
        attempt=attempt,
        sequence=q["sequence"],
        lo=lo,
        hi=hi,
        requested=q["requestAt"],
        observed=receipt["observedAt"],
        count=len(rows),
        error=receipt["error"],
        files={
            name: dict(sha256=hashes[name], bytes=len(raw))
            for name, raw in ((request, req_data), (response, body), (terminal, receipt_data))
        },
    )
    return record, rows


def compare_csv(stream: BinaryIO, expected: bytes, checksum: Any) -> None:
    actual = stream.readline(2 * KIB + 1)
    require(len(actual) <= 2 * KIB, "LIMIT_EXCEEDED")
    require(actual == expected, "CSV_MISMATCH")
    checksum.update(actual)


def verify_symbol(
    root: Path, reader: Reader, hashes: dict[str, str], symbol: str, start: int, hours: int, csv_sha: str
) -> tuple[Document, list[Document], list[Document]]:
    csv_file = root / "normalized" / (symbol + ".csv")
    length = reader.reserve(csv_file, CSV_LIMIT)
    pages: list[Document] = []
    days: list[Document] = []
    failures = []
    precision = dict.fromkeys(FIELDS[1:8], 0)
    checksum = hashlib.sha256()
    day_hash = hashlib.sha256()
    # 探测和重试可能早于前一页；按页号拼接，保留调用序号独立核查。
    with csv_file.open("rb") as stream:
        compare_csv(stream, HEADER, checksum)
        offset = stream.tell()
        for index in range(0, hours, 300):
            count = min(300, hours - index)
            page = index // 300 + 1
            for attempt in range(1, 4):
                entry, rows = page_attempt(root, reader, hashes, symbol, page, attempt, start + index * HOUR, count)
                pages.append(entry)
                if rows:
                    break
                failures.append(dict(page=page, attempt=attempt, error=entry["error"]))
            require(rows, "NO_SUCCESSFUL_PAGE")
            for j, row in enumerate(reversed(rows)):
                hour = index + j
                expected = normalized_row(row, start + hour * HOUR, precision)
                compare_csv(stream, expected, checksum)
                day_hash.update(expected)
                if (hour + 1) % 24 == 0:
                    days.append(
                        dict(
                            firstRow=hour - 23,
                            startMs=start + (hour - 23) * HOUR,
                            offset=offset,
                            length=stream.tell() - offset,
                            sha256=day_hash.hexdigest(),
                        )
                    )
                    offset = stream.tell()
                    day_hash = hashlib.sha256()
        require(stream.tell() == length and not stream.read(1) and checksum.hexdigest() == csv_sha, "CSV_DIGEST")
    ordered = sorted(pages, key=lambda x: x["sequence"])
    require([p["sequence"] for p in ordered] == list(range(1, len(pages) + 1)), "REQUEST_SEQUENCE")
    for prev, nxt in zip(ordered, ordered[1:]):
        require(instant(prev["requested"]) <= instant(nxt["requested"]), "REQUEST_ORDER")
    for left, right in zip(pages, pages[1:]):
        if left["page"] == right["page"]:
            require(
                left["sequence"] < right["sequence"] and instant(left["observed"]) <= instant(right["requested"]),
                "RETRY_ORDER",
            )
    quality = dict.fromkeys(ANOMALIES, 0)
    stats = dict(
        **quality,
        bars=hours,
        unique=hours,
        pages=(hours + 299) // 300,
        attempts=len(pages),
        retries=len(failures),
        failedAttempts=failures,
        firstRequest=ordered[0]["requested"],
        status="PASS",
        maxRawFractionDigits=precision,
        firstObservation=min(p["observed"] for p in pages),
        lastObservation=max(p["observed"] for p in pages),
        firstOpen=(EPOCH + timedelta(milliseconds=start)).isoformat(),
        lastOpen=(EPOCH + timedelta(milliseconds=start + (hours - 1) * HOUR)).isoformat(),
        responseBytesIncludingFailures=sum(
            f["bytes"] for p in pages for k, f in p["files"].items() if k.endswith(".response.txt")
        ),
        canonicalCsvSha256=csv_sha,
    )
    return stats, pages, days


def register(manifest: Path, expected: str, output: Path) -> Document:
    check_hash(expected)
    root = checked(manifest).parent
    require(manifest.name == "data-manifest.json", "MANIFEST_NAME")
    require(not output.absolute().is_relative_to(root), "READ_ONLY_ARCHIVE")
    reader = Reader()
    raw = reader.read(manifest, expected=expected)
    m = decode(raw)
    start, hours = check_manifest(m)
    require(m["version"] != ORIGINAL or expected == ORIGINAL_SHA, "VERSION_CONFLICT")
    if os.path.lexists(output):
        existing = document(output / "registration.json")
        require(
            existing["corpusVersion"] != m["version"] or existing["sourceManifestSha256"] == expected,
            "VERSION_CONFLICT",
        )
        raise FileExistsError
    require(
        reader.read(root / "data-manifest.json.sha256") == f"{expected}  data-manifest.json\n".encode(),
        "SIDECAR_MISMATCH",
    )
    refs = m["sha256"]
    require(members(root / "normalized", 2) == {s + ".csv" for s in SYMBOLS}, "CSV_MEMBERS")
    # 归档脚本只参与字节比对，绝不导入或执行。
    for name in ("verify_corpus.py", "okx-api-contract.md"):
        reader.read(root / name, expected=refs[name])
    hashes = inventory(root, reader.read(root / "raw-inventory.json", expected=refs["raw-inventory.json"]))
    quality = decode(reader.read(root / "data-quality-report.json", expected=refs["data-quality-report.json"]))
    require(
        quality["coverage"] == "COMPLETE"
        and quality["imputation"] is False
        and set(quality["symbols"]) == set(SYMBOLS),
        "QUALITY",
    )
    pages: list[Document] = []
    index: Document = {}
    csv_ids = {s: refs[f"normalized/{s}.csv"] for s in SYMBOLS}
    for symbol in SYMBOLS:
        stats, calls, days = verify_symbol(root, reader, hashes, symbol, start, hours, csv_ids[symbol])
        require(canonical(stats) == canonical(quality["symbols"][symbol]), "QUALITY_MISMATCH")
        pages.extend(calls)
        index[symbol] = days
    require(len(pages) * 3 == len(hashes), "EXTRA_ATTEMPT")
    mapping = dict(order="descending", rowMapping="(hi-ts)/3600000-1", attempts=pages)
    core = dict(
        schemaVersion=REGISTRATION,
        corpusVersion=m["version"],
        archiveContract=ARCHIVE,
        sourceManifestSha256=expected,
        rawInventorySha256=refs["raw-inventory.json"],
        csvSha256=csv_ids,
        qualitySha256=identity(quality),
        pagesSha256=identity(mapping),
        dayIndexSha256=identity(index),
        fieldContract="OKX_SPOT_9_DECIMAL_V1",
        clockContract="CLOSED_HOURLY_BOUNDARY_V1",
        utcHalfOpen=m["utcHalfOpen"],
        hoursPerSymbol=hours,
    )
    registration = dict(**core, corpusId=identity(core), sourceDirectory=str(root))
    require(m["version"] != ORIGINAL or registration["corpusId"] == EXPOSURE_CORPUS, "VERSION_CONFLICT")
    with fresh_directory(output) as stage:
        for name, value in (
            ("registration", registration),
            ("quality", quality),
            ("pages", mapping),
            ("day-index", index),
        ):
            write_doc(stage / (name + ".json"), value)
        read_registration(stage / "registration.json")
    return dict(
        corpusId=registration["corpusId"],
        registrationSha256=identity(registration),
        totalBars=2 * hours,
        barsPerSymbol=hours,
        successfulPages=sum(p["count"] > 0 for p in pages),
        clientCalls=len(pages),
        failedCalls=sum(p["count"] == 0 for p in pages),
        quality="PASS",
    )


def read_registration(path: Path) -> tuple[Document, Document]:
    require(path.name == "registration.json" and members(path.parent, 4) == OUTPUTS, "REGISTRATION_MEMBERS")
    raw = Reader().read(path)
    reg = decode(raw)
    require(isinstance(reg, dict) and raw == canonical(reg), "REGISTRATION_IDENTITY")
    core = {k: v for k, v in reg.items() if k not in ("sourceDirectory", "corpusId")}
    require(
        reg["schemaVersion"] == REGISTRATION
        and reg["corpusId"] == identity(core)
        and reg["archiveContract"] == ARCHIVE
        and reg["fieldContract"] == "OKX_SPOT_9_DECIMAL_V1"
        and reg["clockContract"] == "CLOSED_HOURLY_BOUNDARY_V1",
        "REGISTRATION_IDENTITY",
    )
    require(reg["corpusVersion"] != ORIGINAL or reg["corpusId"] == EXPOSURE_CORPUS, "VERSION_CONFLICT")
    reader = Reader()
    for name, key in (("pages", "pagesSha256"), ("quality", "qualitySha256")):
        reader.read(path.parent / (name + ".json"), expected=reg[key])
    index = decode(reader.read(path.parent / "day-index.json", expected=reg["dayIndexSha256"]))
    start, end = map(instant, reg["utcHalfOpen"])
    hours = reg["hoursPerSymbol"]
    require(0 < hours <= 26304 and end - start == timedelta(hours=hours) and set(index) == set(SYMBOLS), "INDEX_RANGE")
    for symbol in SYMBOLS:
        offset = len(HEADER)
        require(len(index[symbol]) * 24 == hours, "INDEX_COVERAGE")
        for i, day in enumerate(index[symbol]):
            require(
                day["offset"] == offset
                and day["firstRow"] == 24 * i
                and 0 < day["length"] <= 24 * 2 * KIB
                and day["startMs"] == millis(start) + 24 * i * HOUR,
                "INDEX_ORDER",
            )
            check_hash(day["sha256"])
            offset += day["length"]
        require(offset <= CSV_LIMIT, "LIMIT_EXCEEDED")
    return reg, index
