"""事前容量与观察样本分开裁决。误差边界不识别原始经济效应。"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal as D, localcontext
from fractions import Fraction
from math import ceil, isclose
from statistics import NormalDist
from typing import Any

from nq_research.factors.numeric import numeric_context

from . import dependence as dep
from .evidence import Document, identity, require

METHOD = "DAILY_PAIRED_CAPACITY_V1"
CODES = {"DESIGN_READY": 0, "FEASIBLE": 0, "INSUFFICIENT_EVIDENCE": 3, "METHOD_NOT_APPLICABLE": 4}
NORMAL = NormalDist()


def stable(value: Any) -> Any:
    if isinstance(value, D):
        require(value.is_finite(), "NON_FINITE")
        text = format(value, "f")
        return "0" if not value else text.rstrip("0").rstrip(".") if "." in text else text
    if isinstance(value, dict):
        return {k: stable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [stable(v) for v in value]
    return value


def capacity(
    mu0: D, mu1: D, sd: D, floor: D, effect: D, alpha: D, comparisons: int, power: D, available: int
) -> Document:
    require(all(x.is_finite() for x in (mu0, mu1, sd, floor, effect, alpha, power)), "NON_FINITE")
    require(mu1 > mu0 and sd > 0 and floor >= 0 and effect >= 1, "DESIGN_RANGE")
    require(0 < alpha < D(".5") < power < 1 and type(comparisons) is int and 1 <= comparisons <= 10000, "ALPHA_POWER")
    require(type(available) is int and 1 <= available <= 4096, "CALENDAR_CAPACITY")
    with localcontext(numeric_context()):
        delta = mu1 - mu0
        sigma = max(sd, floor)
        per = alpha / comparisons
        qa = 1 - dep.finite_float(per)
        qp = dep.finite_float(power)
        require(0.5 < qa < 1 and 0.5 < qp < 1, "QUANTILE_RANGE")
        # 极小尾概率做浮点补集后仍可能落在 (0,1)，但分位已显著偏移。利用对称性核对。
        upper, target = NORMAL.inv_cdf(qa), NORMAL.inv_cdf(qp)
        for quantile, tail in ((upper, per), (target, 1 - power)):
            reference = -NORMAL.inv_cdf(dep.finite_float(tail))
            require(isclose(quantile, reference, rel_tol=1e-10, abs_tol=1e-10), "QUANTILE_RANGE")
        critical = D(str(upper))
        z = critical + D(str(target))
        # 只在两个向上取整点保留十进制数的整数比，避免中间舍入抹掉跨越整数的微小余量。
        required = ceil((Fraction(z) * Fraction(sigma) / (Fraction(mu1) - Fraction(mu0))) ** 2)
        calendar = ceil(required * Fraction(effect))
        # 结果必须能按证据读取器的 64 位整数文本上限重新读回。
        require(calendar < 10**64, "LIMIT_EXCEEDED")
        effective = D(available) / effect
        gap = z * sigma / effective.sqrt()
        estimated = NORMAL.cdf(dep.finite_float(delta * effective.sqrt() / sigma - critical))
        return dict(
            delta=delta,
            sigmaDesign=sigma,
            designEffect=effect,
            familyAlpha=alpha,
            maximumComparisons=comparisons,
            alphaPerComparison=per,
            targetPower=power,
            criticalValue=critical,
            z=z,
            requiredEffective=required,
            requiredCalendar=calendar,
            availableCalendar=available,
            projectedEffective=effective,
            power=D(str(estimated)),
            mdeDifference=gap,
            mdeEffectLevel=mu0 + gap,
            sufficient=effective >= required and calendar <= available,
        )


def _capacity(p: Document, sd: D, effect: D) -> Document:
    d = p["design"]
    return capacity(
        D(d["minimumEffect"]),
        D(d["alternative"]),
        sd,
        D(d["sigmaFloor"]),
        effect,
        D(d["alpha"]),
        p["budget"]["comparisons"],
        D(d["power"]),
        p["study"]["availableCalendarPairs"],
    )


def _base(p: Document, mode: str) -> Document:
    return dict(
        schemaVersion="research-design-result.v1",
        method=METHOD,
        mode=mode,
        protocolId=identity(p),
        sourceKind=p["sourceKind"],
        unit=p["unit"],
        familyId=p["budget"]["familyId"],
        hypothesisId=identity(p["hypothesis"]),
        primaryEndpoint=p["primaryEndpoint"],
        seriesIds=p["symbols"],
        parameterVariants=p["study"]["parameterVariants"],
        originalMeanEffect="UNAVAILABLE",
        originalEconomicConfidenceInterval="UNAVAILABLE",
        tradingAuthorization=False,
        numericalContract=dict(
            decimalPrecision=40,
            rounding="HALF_EVEN",
            normal="statistics.NormalDist",
            bootstrap="numpy.float64",
            absoluteTolerance="0.0000000001",
            relativeTolerance="0.0000000001",
        ),
        marketIndependence="NOT_ESTABLISHED",
    )


def requirements(p: Document) -> Document:
    result = _base(p, "PRE_DATA_DESIGN")
    table = _capacity(p, D(p["design"]["assumedSigma"]), D(p["design"]["assumedDesignEffect"]))
    reasons = [] if table["sufficient"] else ["CALENDAR_CAPACITY"]
    return stable(
        dict(
            **result,
            estimateSource="ASSUMPTION",
            assumedStandardDeviation=p["design"]["assumedSigma"],
            minimumDesignStandardDeviation=p["design"]["sigmaFloor"],
            minimumEffect=p["design"]["minimumEffect"],
            alternative=p["design"]["alternative"],
            capacity=table,
            reasonCodes=reasons,
            status="INSUFFICIENT_EVIDENCE" if reasons else "DESIGN_READY",
        )
    )


def evaluation_weeks(p: Document) -> int:
    start = date.fromisoformat(p["evaluation"][0])
    return len({dep.monday(start + timedelta(days=i)) for i in range(p["study"]["availableCalendarPairs"])})


def _series(p: Document, days: list[date], values: list[D], states: list[str]) -> tuple[Document, list[str]]:
    study = p["study"]
    limits = study["coverage"]
    weeks = evaluation_weeks(p)
    n = study["availableCalendarPairs"]
    stats = dep.estimate(days, values)
    reasons = []
    if "reason" in stats:
        reasons.append(stats["reason"])
    if stats.get("designEffect"):
        table = _capacity(p, stats["sd"], stats["designEffect"])
        stats["capacity"] = table
        if not table["sufficient"]:
            reasons.append("CALENDAR_CAPACITY")
    stats["evaluationWeeks"] = weeks
    if weeks < limits["minimumWeeks"]:
        reasons.append("WEEK_COVERAGE")
    stats["states"] = {}
    for label in study["states"]:
        if label == "ALL":
            continue
        mask = [x == label for x in states]
        group = dep.estimate(days, values, mask)
        group["coverage"] = dep.coverage(days, mask, n, weeks, group.get("designEffect"))
        projected = group["coverage"]["projected"]
        group["sufficient"] = (
            "reason" not in group
            and projected["days"] >= limits["stateDays"]
            and projected["weeks"] >= limits["stateWeeks"]
            and projected["effective"] >= limits["stateEffectiveDays"]
        )
        if not group["sufficient"]:
            reasons.append("STATE_COVERAGE")
        stats["states"][label] = group
    return stats, reasons


def feasibility(
    p: Document, sample_id: str, days: list[date], columns: list[list[D]], states: list[list[str]]
) -> Document:
    result = _base(p, "OBSERVED_SAMPLE_FEASIBILITY")
    result.update(sampleId=sample_id, estimateSource="CENTERED_PAIRED_SAMPLE", series={})
    if p["horizonHours"] != 24 or p["strideHours"] != 24 or p["study"]["dependenceDays"] > 28:
        return dict(**result, status="METHOD_NOT_APPLICABLE", reasonCodes=["UNSUPPORTED_TIME_STRUCTURE"])
    if p["sourceKind"] == "OFFLINE_CORPUS":
        start, end = map(date.fromisoformat, p["exploration"])
        if len(days) != (end - start).days - p["warmupDays"] - 2:
            # 仅来源与逐行字节均核对过的显式缺日进入此分支，禁止压缩后估计。
            return dict(**result, status="INSUFFICIENT_EVIDENCE", reasonCodes=["MISSING_DAYS"], observedDays=len(days))
    dep.calendar_check(days)
    require(
        len(columns) == len(states) == len(p["symbols"]) and all(len(s) == len(days) for s in states), "JOINT_CALENDAR"
    )
    reasons = []
    with localcontext(numeric_context()):
        for symbol, values, groups in zip(p["symbols"], columns, states, strict=True):
            stats, errors = _series(p, days, values, groups)
            result["series"][symbol] = stats
            reasons.extend(errors)
        if all("designEffect" in x for x in result["series"].values()):
            alpha = D(p["design"]["alpha"]) / p["budget"]["comparisons"]
            boot = dep.bootstrap(columns, p["seed"], alpha)
            result["bootstrap"] = boot
            if "reason" in boot:
                reasons.append(boot["reason"])
            else:
                for index, s in enumerate(result["series"].values()):
                    bound = s["capacity"]["criticalValue"] * s["standardError"]
                    bands = [v[index] for v in boot["bounds"].values()]
                    s["normalError"] = [-bound, bound]
                    s["errorEnvelope"] = [min(-bound, *(v[0] for v in bands)), max(bound, *(v[1] for v in bands))]
    return stable(
        dict(**result, status="INSUFFICIENT_EVIDENCE" if reasons else "FEASIBLE", reasonCodes=sorted(set(reasons)))
    )
