"""先验明声明和允许的时间网格，再读取有界的中心化日对文件。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D, localcontext
from pathlib import Path

from nq_research.factors.numeric import numeric_context
from . import examples, protocol
from .design import stable
from .evidence import DOCUMENT, KIB, MIB, Document, Reader, canonical, check_hash, decode, digest, identity, require

HEADER = b"date,seriesId,centeredDifferenceBp,state\n"
LIMIT = 4 * MIB


@dataclass
class Sample:
    files: dict[str, bytes]
    days: list[date]
    columns: list[list[D]]
    states: list[list[str]]

    @property
    def sample_id(self) -> str:
        return identity({k: digest(v) for k, v in self.files.items()})


def calendar(p: Document) -> list[date]:
    start, end = map(date.fromisoformat, p["exploration"])
    if p["sourceKind"] == "SYNTHETIC_ONLY":
        require(start == examples.START and p["symbols"] == ["SYN_A", "SYN_B"], "VIRTUAL_SERIES")
        n = examples.COUNT
    else:
        require(
            p["sourceKind"] == "OFFLINE_CORPUS"
            and date(2023, 12, 2) <= start < end <= date.fromisoformat(protocol.SEALED_FROM),
            "SEALED_WINDOW",
        )
        start += timedelta(days=p["warmupDays"] + 1)
        n = (end - start).days - 1
    require(1 <= n <= 4096, "SAMPLE_SIZE")
    return [start + timedelta(days=i) for i in range(n)]


def label_end(day: date, p: Document) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC) + timedelta(
        hours=p["executionHourUTC"] + p["horizonHours"]
    )


def _label_limit(p: Document) -> date:
    # 虚拟样例只在观察日期后留出结算时间。市场样本绝不向探索窗外延伸。
    if p["sourceKind"] == "SYNTHETIC_ONLY":
        return date.fromisoformat(p["virtualLabelEndExclusive"])
    return date.fromisoformat(p["exploration"][1])


def _declared_days(p: Document, missing: list[str]) -> list[date]:
    grid = calendar(p)
    require(
        isinstance(missing, list) and len(missing) < len(grid) and all(isinstance(d, str) for d in missing),
        "MISSING_DATES",
    )
    missing_set = set(missing)
    require(
        missing == sorted(missing_set)
        and missing_set.issubset(d.isoformat() for d in grid)
        and (not missing or p["sourceKind"] == "OFFLINE_CORPUS"),
        "MISSING_DATES",
    )
    return [d for d in grid if d.isoformat() not in missing_set]


def manifest(
    p: Document, slices: Document, csv_sha: str, upstream: str, *, missing: list[str] | None = None
) -> Document:
    check_hash(csv_sha)
    check_hash(upstream)
    days = _declared_days(p, [] if missing is None else missing)
    study = p["study"]
    last = label_end(days[-1], p)
    require(last.date() < _label_limit(p), "SEALED_WINDOW")
    synthetic = p["sourceKind"] == "SYNTHETIC_ONLY"
    require(set(slices) == (set() if synthetic else set(p["symbols"])), "SLICE_BINDINGS")
    return dict(
        schemaVersion="research-paired-sample.v1",
        protocolId=identity(p),
        sourceKind=p["sourceKind"],
        generator=study["generator"],
        generatorVersion=study["generatorVersion"],
        primaryEndpoint=p["primaryEndpoint"],
        unit=p["unit"],
        seriesIds=p["symbols"],
        legs=study["legs"],
        weighting="EQUAL_DAILY",
        centering="FULL_SERIES_PER_SYMBOL",
        firstDate=days[0].isoformat(),
        lastDate=days[-1].isoformat(),
        sampleDays=len(days),
        rows=len(days) * len(p["symbols"]),
        horizonHours=p["horizonHours"],
        strideHours=p["strideHours"],
        entryHourUTC=p["executionHourUTC"],
        lastLabelAvailableAt=last.isoformat().replace("+00:00", "Z"),
        calendarSha256=identity([d.isoformat() for d in days]),
        csvSha256=csv_sha,
        corpusId=None if synthetic else p["corpusId"],
        slices=slices,
        upstreamEvidenceSha256=upstream,
        **({"missingDates": missing} if missing else {}),
    )


def _validate_source(p: Document, slices: Document, raw: bytes) -> Document:
    require(len(raw) <= DOCUMENT, "LIMIT_EXCEEDED")
    source = decode(raw)
    require(isinstance(source, dict), "SAMPLE_SOURCE")
    require("csvSha256" in source and "upstreamEvidenceSha256" in source, "SAMPLE_SOURCE")
    expected = manifest(
        p, slices, source["csvSha256"], source["upstreamEvidenceSha256"], missing=source.get("missingDates")
    )
    for key in ("firstDate", "lastDate", "lastLabelAvailableAt"):
        require(source.get(key) == expected[key], "SEALED_WINDOW")
    require(canonical(source) == canonical(expected), "SAMPLE_BINDING")
    if p["sourceKind"] == "SYNTHETIC_ONLY":
        require(source["upstreamEvidenceSha256"] == examples.generator_id(p), "GENERATOR_BINDING")
        require(raw == canonical(expected), "NON_CANONICAL_EVIDENCE")
    return source


def _read(p: Document, slices: Document, source_path: Path) -> dict[str, bytes]:
    require(source_path.name == "source.json", "SOURCE_NAME")
    reader = Reader()
    raw = reader.read(source_path)
    source = _validate_source(p, slices, raw)
    data = reader.read(source_path.with_name("pairs.csv"), LIMIT - len(raw), source["csvSha256"])
    return {"source.json": raw, "pairs.csv": data}


def generate(p: Document) -> dict[str, bytes]:
    columns, upstream = examples.values(p)
    data = bytearray(HEADER)
    for i, day in enumerate(calendar(p)):
        for symbol, col in zip(p["symbols"], columns, strict=True):
            data.extend(f"{day},{symbol},{stable(col[i])},ALL\n".encode("ascii"))
    raw = canonical(manifest(p, {}, digest(bytes(data)), upstream))
    return {"source.json": raw, "pairs.csv": bytes(data)}


def parse(p: Document, slices: Document, files: dict[str, bytes]) -> Sample:
    raw, data = files["source.json"], files["pairs.csv"]
    source = _validate_source(p, slices, raw)
    require(len(raw) + len(data) <= LIMIT and digest(data) == source["csvSha256"], "SAMPLE_DIGEST")
    require(data.startswith(HEADER) and data.endswith(b"\n") and b"\r" not in data, "CSV_FORMAT")
    days = _declared_days(p, source.get("missingDates", []))
    names = p["symbols"]
    columns: list[list[D]] = [[] for _ in names]
    states: list[list[str]] = [[] for _ in names]
    offset = len(HEADER)
    for day in days:
        require(label_end(day, p).date() < _label_limit(p), "SEALED_WINDOW")
        for i, name in enumerate(names):
            end = data.find(b"\n", offset, offset + 2 * KIB)
            require(end >= offset, "CSV_ROW")
            fields = data[offset:end].decode("ascii").split(",")
            offset = end + 1
            require(len(fields) == 4 and fields[:2] == [day.isoformat(), name], "DAILY_GRID")
            value, state = fields[2:]
            require(len(value) <= 64 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value), "SAMPLE_DECIMAL")
            require(state in p["study"]["states"], "STATE")
            columns[i].append(D(value))
            states[i].append(state)
    require(offset == len(data), "CSV_COUNT")
    with localcontext(numeric_context()):
        for col in columns:
            residual = sum(col, D(0)) / len(col)
            scale = max(abs(v) for v in col)
            require(abs(residual) <= scale * D("1e-12"), "NOT_CENTERED")
            col[:] = [v - residual for v in col]
    return Sample(files, days, columns, states)


def external(p: Document, slices: Document, path: Path) -> Sample:
    require(p["sourceKind"] == "OFFLINE_CORPUS", "SOURCE_KIND")
    return parse(p, slices, _read(p, slices, path))


def stored(p: Document, slices: Document, folder: Path) -> Sample:
    return parse(p, slices, _read(p, slices, folder / "source.json"))
