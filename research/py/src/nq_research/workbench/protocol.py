"""日频配对研究的声明合同，仅验证输入约束和时间边界。"""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal

from .corpus import HOUR, SYMBOLS, instant, millis
from .evidence import Document, canonical, check_hash, require

SEALED_FROM = "2024-12-02"
SEALED_TO = "2026-12-02"
TEMPLATE = "daily-paired"


def template(corpus_id: str, exposure_id: str, parent: str | None, *, statistical: bool = False) -> Document:
    draft: Document = dict(
        schemaVersion="research-protocol.v1",
        template=TEMPLATE,
        corpusId=corpus_id,
        exposureRegisterSha256=exposure_id,
        parentProtocolSha256=parent,
        hypothesis="",
        primaryEndpoint="",
        unit="bp/day",
        measurementBasis="paired daily difference, equal weight per UTC day within symbol",
        costBasis="one-way bps on traded notional",
        symbols=list(SYMBOLS),
        sourceKind="OFFLINE_CORPUS",
        costAssumptions={"feeBps": "", "slippageBps": ""},
        exploration=["", ""],
        evaluation=[SEALED_FROM, SEALED_TO],
        evaluationStatus="SEALED",
        warmupDays=None,
        precedingClose=True,
        decisionHourUTC=0,
        executionHourUTC=1,
        horizonHours=24,
        strideHours=24,
        statisticalMethod="DAILY_PAIRED_CAPACITY_V1",
        design={
            "minimumEffect": "",
            "alternative": "",
            "sigmaFloor": "",
            "assumedSigma": "",
            "assumedDesignEffect": "",
            "alpha": "",
            "power": "",
        },
        budget={"familyId": "", "comparisons": None, "maxAttempts": None},
        stopCondition="",
        seed=None,
        runtime={"python": ">=3.11", "numpy": "2.3.5"},
    )
    if statistical:
        draft["study"] = dict(
            availableCalendarPairs=729,
            dependenceDays=28,
            states=["ALL"],
            parameterVariants=["primary"],
            generator="external.paired",
            generatorVersion="1",
            legs=["candidate", "reference"],
            coverage={"minimumWeeks": 0, "stateDays": 0, "stateWeeks": 0, "stateEffectiveDays": 0},
        )
    return draft


def validate_study(draft: Document) -> None:
    study = draft["study"]
    defaults = template("", "", None, statistical=True)["study"]
    require(isinstance(study, dict) and set(study) == set(defaults), "STUDY_FIELDS")
    for key, limit in (("availableCalendarPairs", 729), ("dependenceDays", 4096)):
        require(type(study[key]) is int and 1 <= study[key] <= limit, "STUDY_RANGE")
    cov = study["coverage"]
    require(
        isinstance(cov, dict)
        and set(cov) == set(defaults["coverage"])
        and all(type(v) is int and 0 <= v <= 4096 for v in cov.values()),
        "COVERAGE_FIELDS",
    )
    for key in ("parameterVariants", "states", "legs"):
        entries = study[key]
        require(
            isinstance(entries, list) and 1 <= len(entries) <= 2 and len(set(entries)) == len(entries), "STUDY_FIELDS"
        )
    require(
        len(study["legs"]) == 2
        and len(study["parameterVariants"]) == 1
        and (study["states"] == ["ALL"] or len(study["states"]) == 2 and "ALL" not in study["states"]),
        "STUDY_FIELDS",
    )
    for token in [
        study["generator"],
        study["generatorVersion"],
        *study["states"],
        *study["legs"],
        *study["parameterVariants"],
    ]:
        require(
            isinstance(token, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}(?:\.[A-Za-z0-9_-]+)?", token)
            and len(token) <= 64
            and not token.lower().endswith((".py", ".exe", ".sh", ".pkl", ".pickle")),
            "STUDY_TOKEN",
        )
    require(
        draft["budget"]["comparisons"] >= len(draft["symbols"]) and draft["budget"]["maxAttempts"] == 1, "FAMILY_BUDGET"
    )


def decimal_value(value: str) -> Decimal:
    require(
        isinstance(value, str)
        and len(value) <= 64
        and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]*[1-9])?", value)
        and value != "-0",
        "DECIMAL_REQUIRED",
    )
    return Decimal(value)


def validate_description(text: str) -> None:
    # 文本只能是有限长度的描述，不接受命令、路径或可执行模板。
    require(
        isinstance(text, str) and re.fullmatch(r"[\w ，。；、·（）(),.%-]{1,320}", text) and text.strip(),
        "DESCRIPTION_REQUIRED",
    )
    require(
        not re.search(
            r"(?i)\b(password|credential|secret|token|api[_ -]?key|bearer|powershell|cmd|python|bash)\b", text
        ),
        "UNSAFE_DESCRIPTION",
    )


def _date(value: str) -> date:
    day = date.fromisoformat(value)
    require(day.isoformat() == value, "INVALID_DATE")
    return day


def validate(draft: Document, reg: Document, exposure_id: str, parent: str | None) -> None:
    if draft.get("sourceKind") == "SYNTHETIC_ONLY":
        from .examples import example_protocol

        expected = example_protocol(reg["corpusId"], exposure_id, parent, draft["example"])
        require(canonical(expected) == canonical(draft), "EXAMPLE_PROTOCOL")
        return
    blank = template(reg["corpusId"], exposure_id, parent, statistical="study" in draft)
    require(set(draft) == set(blank), "PROTOCOL_FIELDS")
    for key, default in blank.items():
        if key == "study":
            continue
        if key == "symbols" and "study" in draft:
            require(draft[key] in ([SYMBOLS[0]], [SYMBOLS[1]], list(SYMBOLS)), "SERIES_IDS")
        elif key in ("costAssumptions", "design", "budget"):
            require(isinstance(draft[key], dict) and draft[key].keys() == default.keys(), "PROTOCOL_FIELDS")
        elif key not in (
            "hypothesis",
            "primaryEndpoint",
            "stopCondition",
            "warmupDays",
            "seed",
            "exploration",
        ):
            require(type(draft[key]) is type(default) and draft[key] == default, "PROTOCOL_CONTRACT")
    for text in (draft["hypothesis"], draft["primaryEndpoint"], draft["stopCondition"], draft["budget"]["familyId"]):
        validate_description(text)
    for value in draft["costAssumptions"].values():
        require(0 <= decimal_value(value) < 10000, "COST_RANGE")
    design = {k: decimal_value(v) for k, v in draft["design"].items()}
    require(
        design["alternative"] > design["minimumEffect"]
        and design["sigmaFloor"] > 0
        and design["assumedSigma"] > 0
        and design["assumedDesignEffect"] >= 1
        and 0 < design["alpha"] < Decimal(".5") < design["power"] < 1,
        "DESIGN_RANGE",
    )
    for key in ("comparisons", "maxAttempts"):
        count = draft["budget"][key]
        require(type(count) is int and 1 <= count <= 10000, "BUDGET_REQUIRED")
    require(type(draft["seed"]) is int and 0 <= draft["seed"] < 2**32, "SEED_REQUIRED")
    if parent is not None:
        check_hash(parent)
    require(isinstance(draft["exploration"], list) and len(draft["exploration"]) == 2, "EXPLORATION_RANGE")
    start, end = map(_date, draft["exploration"])
    lower, upper = map(_date, draft["evaluation"])
    first, last = (instant(x).date() for x in reg["utcHalfOpen"])
    require(first <= start < end <= lower < upper <= last and end <= _date(SEALED_FROM), "SEALED_WINDOW")
    warmup = draft["warmupDays"]
    require(type(warmup) is int and 0 <= warmup < (end - start).days - 2, "WARMUP_RANGE")
    if "study" in draft:
        validate_study(draft)


def check_endpoints(calendar: list[Document], end_ms: int) -> None:
    # 排除项只记理论索引，严禁解引用。所有允许项连同退出时点一起校验。
    for item in calendar:
        if item["status"] == "PAIR":
            require(item["decisionMs"] < item["entryMs"] < item["labelEndMs"] < end_ms, "LABEL_END_OUT_OF_RANGE")


def slice_plan(draft: Document, symbol: str, index: Document) -> tuple[list[Document], Document]:
    require(symbol in SYMBOLS, "SYMBOL")
    start, end = map(_date, draft["exploration"])
    require(end <= _date(SEALED_FROM) and end <= _date(draft["evaluation"][0]), "SEALED_WINDOW")
    require(draft["sourceKind"] == "OFFLINE_CORPUS" and symbol in draft["symbols"], "SOURCE_KIND")
    start_ms, end_ms = (millis(instant(day.isoformat() + "T00:00:00Z")) for day in (start, end))
    selected = [d for d in index[symbol] if start_ms <= d["startMs"] < end_ms]
    require(
        len(selected) == (end - start).days
        and selected[0]["startMs"] == start_ms
        and selected[-1]["startMs"] + 24 * HOUR == end_ms,
        "SLICE_RANGE",
    )
    calendar = []
    for i, day in enumerate(selected):
        entry = day["startMs"] + draft["executionHourUTC"] * HOUR
        endpoint = entry + draft["horizonHours"] * HOUR
        first_close = i * 24 - 24 * draft["warmupDays"] - 1
        if first_close < 0:
            status = "WARMUP_OR_PRECEDING_CLOSE"
        elif endpoint >= end_ms:
            status = "EXIT_OUTSIDE_SLICE"
        else:
            status = "PAIR"
        calendar.append(
            dict(
                date=(start + timedelta(days=i)).isoformat(),
                status=status,
                firstRow=day["firstRow"],
                firstCloseIndex=first_close,
                decisionMs=day["startMs"],
                entryMs=entry,
                labelEndMs=endpoint,
            )
        )
    check_endpoints(calendar, end_ms)
    allowed = [d for d in calendar if d["status"] == "PAIR"]
    require(allowed, "NO_ELIGIBLE_DAYS")
    excluded = [d["date"] for d in calendar if d["status"] != "PAIR"]
    return selected, dict(
        symbol=symbol,
        utcHalfOpen=draft["exploration"],
        warmupStartMs=start_ms,
        firstDecisionMs=allowed[0]["decisionMs"],
        lastDecisionMs=allowed[-1]["decisionMs"],
        lastLabelEndMs=allowed[-1]["labelEndMs"],
        indexBasis="firstRow: corpus; firstCloseIndex: slice; zero-based",
        calendar=calendar,
        rows=24 * len(selected),
        excludedDates=excluded,
        eligibleDays=len(selected) - len(excluded),
        visibility="CLOSED_HOURLY_BOUNDARY_V1",
        availableAt="ts+3600000 ms (assumed)",
        labelPolicy="calendar only; no feature or label computation",
    )
