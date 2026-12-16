"""日历位置不压缩。长期方差只在指定的日频依赖假设内解释。"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D, localcontext

import numpy as np

from nq_research.factors.numeric import numeric_context
from .evidence import Document, require

BLOCKS = (7, 28)
REPETITIONS = 5000
BATCH = 64


def finite_float(x: D) -> float:
    require(x.is_finite() and x.copy_abs() <= D("1.7976931348623157e308"), "FLOAT_RANGE")
    value = float(x)
    require(math.isfinite(value) and (value != 0 or x == 0), "FLOAT_RANGE")
    return value


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def calendar_check(days: list[date]) -> None:
    require(1 <= len(days) <= 4096 and all((b - a).days == 1 for a, b in zip(days, days[1:])), "DAILY_GRID")


def estimate(days: list[date], values: list[D], mask: list[bool] | None = None) -> Document:
    calendar_check(days)
    active = [True] * len(days) if mask is None else mask
    require(len(days) == len(values) == len(active) and all(type(i) is bool for i in active), "SERIES_SHAPE")
    require(all(v.is_finite() for v in values), "NON_FINITE")
    n = sum(active)
    weeks = [monday(d) for d in days]
    g = len({week for week, keep in zip(weeks, active) if keep})
    result: Document = dict(days=n, weeks=g)
    if n < 2 or g < 2:
        return dict(**result, reason="TOO_FEW_DAYS_OR_WEEKS")
    with localcontext(numeric_context()):
        included = [v for v, keep in zip(values, active) if keep]
        constant = min(included) == max(included)
        avg = included[0] if constant else sum(included, D(0)) / n
        # 仅求和时给非组日零权重，保留滞后的真实时间间距。
        y = [v - avg if keep else D(0) for v, keep in zip(values, active)]
        s2 = sum((v * v for v in y), D(0)) / (n - 1)
        variances = {"iid": s2}
        for lag in BLOCKS:
            cross = D(0)
            for k in range(1, lag + 1):
                products = sum((a * b for a, b in zip(y[k:], y)), D(0))
                cross += (1 - D(k) / (lag + 1)) * products / n
            variances[f"hac{lag}"] = s2 + 2 * cross
        sums: dict[date, D] = defaultdict(D)
        for week, v in zip(weeks, y):
            sums[week] += v
        variances["weekly"] = D(g) / (g - 1) * sum((x * x for x in sums.values()), D(0)) / n
        selected = max(variances.values())
        result.update(
            sd=s2.sqrt(),
            variance=variances,
            selected=selected,
            selectedBy=[k for k, v in variances.items() if v == selected],
        )
        if not s2:
            return dict(**result, reason="ZERO_VARIANCE")
        effect = selected / s2
        result.update(designEffect=effect, effective=D(n) / effect, standardError=(selected / n).sqrt())
        if mask is None and n < 60:
            result["reason"] = "TOO_FEW_DAYS"
        return result


def coverage(days: list[date], mask: list[bool], capacity: int, weeks: int, effect: D | None) -> Document:
    calendar_check(days)
    require(len(days) == len(mask) and capacity > 0 and weeks > 0, "COVERAGE_INPUT")
    total = Counter(monday(day) for day in days)
    group = Counter(monday(day) for day, keep in zip(days, mask) if keep)
    n = sum(mask)
    projected = capacity * n // len(days)
    occupied = weeks * len(group) // len(total)
    # 逐周删除仅对占用比例作诊断，主方差和设计效应不重新选择。
    day_range = []
    week_range = []
    if len(total) > 1:
        for w, count in total.items():
            day_range.append(capacity * (n - group[w]) // (len(days) - count))
            week_range.append(weeks * (len(group) - int(w in group)) // (len(total) - 1))
    with localcontext(numeric_context()):
        return dict(
            observed=dict(days=n, weeks=len(group)),
            projected=dict(days=projected, weeks=occupied, effective=D(projected) / effect if effect else None),
            leaveOneWeek=dict(days=[min(day_range), max(day_range)], weeks=[min(week_range), max(week_range)])
            if day_range
            else None,
        )


def bootstrap(columns: list[list[D]], seed: int, alpha: D) -> Document:
    require(1 <= len(columns) <= 2 and type(seed) is int and 0 <= seed < 2**32, "BOOTSTRAP_INPUT")
    n = len(columns[0])
    require(n <= 4096 and all(len(v) == n for v in columns), "JOINT_CALENDAR")
    q = finite_float(alpha)
    require(0 < q < 0.5 and 1 - q < 1, "ALPHA_RANGE")
    info: Document = dict(
        method="NON_CIRCULAR_MOVING_BLOCK_V1",
        rng="NumPy.PCG64",
        seed=seed,
        blocks=list(BLOCKS),
        repetitions=REPETITIONS,
        batchLimit=BATCH,
        quantileMethod="linear",
        alpha=alpha,
        bounds={},
    )
    if n < 5 * max(BLOCKS):
        return dict(**info, reason="INSUFFICIENT_BLOCKS")
    matrix = np.array([[finite_float(v) for v in col] for col in columns], dtype=np.float64).T
    rng = np.random.Generator(np.random.PCG64(seed))
    with np.errstate(over="raise", invalid="raise", under="raise"):
        for length in BLOCKS:
            blocks = (n + length - 1) // length
            means = np.empty((REPETITIONS, len(columns)), dtype=np.float64)
            for pos in range(0, REPETITIONS, BATCH):
                size = min(BATCH, REPETITIONS - pos)
                starts = rng.integers(0, n - length + 1, size=(size, blocks))
                idx = (starts[:, :, None] + np.arange(length)).reshape(size, -1)[:, :n]
                means[pos : pos + size] = matrix[idx].mean(axis=1)
            bounds = np.quantile(means, [q, 1 - q], axis=0, method="linear")
            require(np.isfinite(means).all() and np.isfinite(bounds).all(), "NON_FINITE")
            info["bounds"][str(length)] = [[D(str(float(a))), D(str(float(b)))] for a, b in bounds.T]
            if (bounds[0] >= bounds[1]).any():
                info["reason"] = "DEGENERATE_BOOTSTRAP"
    return info
