"""容量计算独立公式、边界和封存汇总核对。"""

import json
import math
from decimal import Decimal as D, localcontext
from pathlib import Path
from statistics import NormalDist

import pytest

from nq_research.workbench import design
from nq_research.workbench.evidence import Invalid, digest

HISTORY = Path(__file__).resolve().parents[3] / "artifacts/nq-v108-risk-budget-01"


def table(**kwargs):
    inputs = dict(
        mu0=D(1),
        mu1=D(4),
        sd=D(20),
        floor=D(0),
        effect=D(1),
        alpha=D("0.05"),
        comparisons=2,
        power=D(".9"),
        available=729,
    )
    return design.capacity(**{**inputs, **kwargs})


@pytest.mark.parametrize("sd,n", [(10, 117), (20, 467), (40, 1868)])
def test_capacity(sd, n):
    result = table(sd=D(sd))
    z = NormalDist().inv_cdf(0.975) + NormalDist().inv_cdf(0.9)
    assert result["requiredEffective"] == n == math.ceil((z * sd / 3) ** 2)
    assert result["alphaPerComparison"] == D(".025")
    assert math.isclose(float(result["mdeDifference"]), z * sd / 27, rel_tol=1e-12)
    assert math.isclose(float(result["mdeEffectLevel"]), 1 + z * sd / 27, rel_tol=1e-12)
    assert math.isclose(float(result["power"]), NormalDist().cdf(81 / sd - NormalDist().inv_cdf(0.975)), rel_tol=1e-12)


def test_exact_calendar_ceiling_before_decimal_rounding():
    result = table(available=467, effect=D("1." + "0" * 40 + "1"))
    assert result["requiredCalendar"] == 468 and not result["sufficient"]


def test_exact_effective_ceiling_before_decimal_rounding():
    result = table(mu0=D(0), mu1=table()["z"], sd=D("1." + "0" * 40 + "1"), available=1)
    assert result["requiredEffective"] == 2 and not result["sufficient"]


@pytest.mark.parametrize("inputs", [dict(sd=D("1e33")), dict(effect=D("1e63"))])
def test_unreadable_requirement_rejected_before_publication(inputs):
    with pytest.raises(Invalid, match="LIMIT_EXCEEDED"):
        table(**inputs)


def test_thresholds_and_context():
    expected = table()
    with localcontext() as ctx:
        ctx.prec = 3
        assert table() == expected
        assert ctx.prec == 3
    assert table(sd=D(10), floor=D(20))["requiredEffective"] == 467
    assert table(available=467)["sufficient"] and not table(available=466)["sufficient"]
    insufficient = table(effect=D(2))
    assert not insufficient["sufficient"] and insufficient["requiredCalendar"] == 934
    assert insufficient["projectedEffective"] == D("364.5")
    assert table(effect=D("1.0000000000000000001"))["requiredCalendar"] == 468
    assert table(mu0=D(0), mu1=expected["z"], sd=D(1))["requiredEffective"] == 1
    assert table(mu0=D(0), mu1=expected["z"], sd=D("1.000000000000001"))["requiredEffective"] == 2


@pytest.mark.parametrize(
    "invalid",
    [
        dict(alpha=D(0)),
        dict(alpha=D("1e-40")),
        dict(alpha=D("1e-16"), comparisons=1),
        dict(power=D("0.9999999999999999")),
        dict(power=D("0.5")),
        dict(power=D(1)),
        dict(mu1=D(1)),
        dict(sd=D("NaN")),
        dict(sd=D("Infinity")),
        dict(effect=D(".99")),
        dict(available=0),
        dict(comparisons=True),
        dict(comparisons=0),
        dict(floor=D(-1)),
    ],
)
def test_invalid(invalid):
    with pytest.raises(Invalid):
        table(**invalid)


@pytest.mark.skipif(not HISTORY.exists(), reason="外部冻结汇总未随源码分发")
def test_frozen_summary_only():
    raw = (HISTORY / "feasibility-decision.json").read_bytes()
    assert digest(raw) == "3a79a1c780a585f7ddfd4be2537f80aedf4aab82a3ca12eef8cb2c0514a00d70"
    decision = json.loads(raw)
    protocol = (HISTORY / "research-protocol.json").read_bytes()
    assert digest(protocol) == decision["protocol"]
    assert json.loads(protocol)["design"]["projection"] == "729/DE"
    for name, expected in decision["resultSha256"].items():
        source = (HISTORY / name).read_bytes()
        assert digest(source) == expected
        data = json.loads(source, parse_float=D)
        assert data["protocol"] == decision["protocol"]
        stats = data["statistics"]
        result = table(sd=D(stats["sd"]), floor=D(20), effect=D(stats["designEffect"]))
        old = stats["capacity"]
        assert result["requiredEffective"] == old["requiredEffective"]
        assert result["requiredCalendar"] == old["requiredCalendar"]
        assert result["projectedEffective"] == D(old["projectedEffective"])
        assert not result["sufficient"]
        assert math.isclose(float(result["power"]), float(old["power"]), abs_tol=1e-10, rel_tol=1e-10)
