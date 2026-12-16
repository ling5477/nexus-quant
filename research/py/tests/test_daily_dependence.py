"""独立日历与重抽样向量，不接入行情。"""

import math
import random
from datetime import date, timedelta
from decimal import Decimal as D, localcontext

import numpy as np
import pytest

from nq_research.workbench import dependence as dep, design, examples, samples
from nq_research.workbench.evidence import Invalid, canonical, identity


def calendar(n):
    return [date(2023, 12, 27) + timedelta(days=i) for i in range(n)]


def iid():
    rng = random.Random(20261214)
    return [D(str(rng.gauss(0, 1))) for _ in range(338)]


def test_iid_autocorrelation_and_overlapping_diagnostics():
    z = iid()
    days = calendar(333)
    assert days[0].weekday() == 2 and date(2024, 2, 29) in days and days[-1].weekday() != 6
    x = D(0)
    ar = []
    for v in z[:333]:
        x = D(".85") * x + v
        ar.append(x)
    result = dep.estimate(days, z[:333])
    assert math.isclose(float(result["designEffect"]), 1.1746456710666903, rel_tol=1e-12)
    assert result["weeks"] == 48 and result["standardError"] > 0
    for v in (ar, [sum(z[i : i + 6]) for i in range(333)]):
        r = dep.estimate(days, v)
        assert 1 <= r["designEffect"] and r["effective"] < result["effective"]
        assert r["selected"] == max(r["variance"].values())
    with localcontext() as ctx:
        ctx.prec = 4
        assert dep.estimate(days, z[:333]) == result


def test_uncompressed_state_lags_short_weeks_and_centering():
    days = calendar(10)
    mask = [i % 2 == 0 for i in range(10)]
    values = [D(100 + i) if mask[i] else D(99999) for i in range(10)]
    r = dep.estimate(days, values, mask)
    assert (r["days"], r["weeks"]) == (5, 2)
    # 周三至周日三个入组日，随后两个。组内中心化值为 -4,-2,0,2,4。
    assert r["variance"]["iid"] == 10 and r["variance"]["weekly"] == D(2) * (6**2 + 6**2) / 5
    for lag in [7, 28]:
        expected = 10 + 2 * sum((1 - k / (lag + 1)) * v / 5 for k, v in [(2, 16), (4, -4), (6, -16), (8, -16)])
        assert math.isclose(float(r["variance"][f"hac{lag}"]), expected, abs_tol=1e-12)
    cover = dep.coverage(days, mask, 729, 105, r["designEffect"])
    assert cover["projected"]["days"] == 364 and cover["projected"]["weeks"] == 105
    assert cover["leaveOneWeek"] == dict(days=[291, 437], weeks=[105, 105])
    assert dep.estimate(days, values, [i < 4 for i in range(10)])["reason"] == "TOO_FEW_DAYS_OR_WEEKS"
    assert dep.estimate(days, values)["reason"] == "TOO_FEW_DAYS"
    assert dep.estimate(days, [D(1)] * 10)["reason"] == "ZERO_VARIANCE"


def test_calendar_and_numerics():
    days = calendar(70)
    for invalid in [days[:5] + days[6:], days[:5] + days[4:]]:
        with pytest.raises(Invalid, match="DAILY_GRID"):
            dep.estimate(invalid, [D(1)] * len(invalid))
    with pytest.raises(Invalid):
        dep.estimate(days, [D("Infinity")] * 70)
    for x in ("1e500", "1e-500", "NaN"):
        with pytest.raises(Invalid):
            dep.finite_float(D(x))
    with pytest.raises(Invalid, match="JOINT_CALENDAR"):
        dep.bootstrap([iid(), iid()[:-1]], 1, D(".025"))


def test_joint_blocks_independent_reference(monkeypatch):
    col = iid()[:333]
    cols = [col, [x * 2 for x in col]]
    a = dep.bootstrap(cols, 20261209, D(".025"))
    assert a["batchLimit"] <= 64 and a["repetitions"] == 5000 and a["blocks"] == [7, 28]
    monkeypatch.setattr(dep, "BATCH", 37)
    assert a["bounds"] == dep.bootstrap(cols, 20261209, D(".025"))["bounds"]
    rng = np.random.Generator(np.random.PCG64(20261209))
    for length in (7, 28):
        # 单列、非批量、逐块独立构造日期索引。验证随机流推进与尾块截断。
        first, second = a["bounds"][str(length)]
        assert [2 * float(x) for x in first] == [float(x) for x in second]
        rows = np.asarray(col, dtype=float)
        starts = rng.integers(0, 334 - length, size=(5000, math.ceil(333 / length)))
        means = [np.concatenate([rows[s : s + length] for s in row])[:333].mean() for row in starts]
        np.testing.assert_allclose(
            np.asarray(first, dtype=float), np.quantile(means, [0.025, 0.975]), atol=1e-10, rtol=1e-10
        )
    assert dep.bootstrap([[D(0)] * 140], 1, D(".025"))["reason"] == "DEGENERATE_BOOTSTRAP"
    assert dep.bootstrap([[D(1)] * 139], 1, D(".025"))["reason"] == "INSUFFICIENT_BLOCKS"


def test_state_limits_and_method_scope():
    p = examples.example_protocol("c", "e", None, "iid")
    s = samples.parse(p, {}, samples.generate(p))
    states = [["a" if i % 2 else "b" for i in range(333)]] * 2
    p["study"]["states"] = ["a", "b"]
    p["study"]["coverage"]["stateDays"] = 500
    result = design.feasibility(p, s.sample_id, s.days, s.columns, states)
    assert result["status"] == "INSUFFICIENT_EVIDENCE" and "STATE_COVERAGE" in result["reasonCodes"]
    assert result["series"]["SYN_A"]["states"]["a"]["days"] == 166
    p["study"]["dependenceDays"] = 29
    assert design.feasibility(p, s.sample_id, s.days, s.columns, states)["status"] == "METHOD_NOT_APPLICABLE"


@pytest.mark.parametrize(
    "case,expected", [("iid", "FEASIBLE"), ("constant", "INSUFFICIENT_EVIDENCE"), ("overlap", "METHOD_NOT_APPLICABLE")]
)
def test_stable_examples(case, expected):
    p = examples.example_protocol("a" * 64, "b" * 64, None, case)
    sample = samples.parse(p, {}, samples.generate(p))
    r = design.feasibility(p, sample.sample_id, sample.days, sample.columns, sample.states)
    assert r["status"] == expected and r["protocolId"] == identity(p)
    assert r["originalMeanEffect"] == r["originalEconomicConfidenceInterval"] == "UNAVAILABLE"
    assert canonical(r) == canonical(
        design.feasibility(p, sample.sample_id, sample.days, sample.columns, sample.states)
    )
    if case == "overlap":
        assert not r["series"] and "bootstrap" not in r
    if case == "constant":
        assert all("capacity" not in series for series in r["series"].values())
