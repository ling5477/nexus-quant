"""虚拟日历只用于确定性方法验证，随机流与重抽样隔离。"""

from datetime import date, timedelta
from decimal import Decimal as D, localcontext
import random

from nq_research.factors.numeric import numeric_context
from . import protocol
from .evidence import Document, identity, require

CASES = ("iid", "constant", "overlap")
START = date(2000, 1, 5)
COUNT = 333


def example_protocol(corpus_id: str, exposure_id: str, parent: str | None, case: str) -> Document:
    require(case in CASES, "EXAMPLE")
    p = protocol.template(corpus_id, exposure_id, parent, statistical=True)
    horizon = 48 if case == "overlap" else 24
    stop = START + timedelta(days=COUNT + horizon // 24)
    p.update(
        example=case,
        sourceKind="SYNTHETIC_ONLY",
        symbols=["SYN_A", "SYN_B"],
        hypothesis="合成日频配对容量演练",
        primaryEndpoint="centered paired difference",
        costBasis="SYNTHETIC_NOT_ECONOMIC",
        costAssumptions={"feeBps": "0", "slippageBps": "0"},
        exploration=[START.isoformat(), (START + timedelta(days=COUNT)).isoformat()],
        virtualLabelEndExclusive=stop.isoformat(),
        evaluation=[stop.isoformat(), (stop + timedelta(days=730)).isoformat()],
        evaluationStatus="VIRTUAL_ONLY",
        warmupDays=0,
        precedingClose=False,
        horizonHours=horizon,
        design=dict(
            minimumEffect="1",
            alternative="4",
            assumedSigma="20",
            sigmaFloor="20",
            assumedDesignEffect="1",
            alpha="0.05",
            power="0.9",
        ),
        budget=dict(familyId="synthetic-" + case, comparisons=2, maxAttempts=1),
        seed=20261209,
        stopCondition="仅可关闭合成演练",
    )
    p["study"].update(
        generator="constant.zero" if case == "constant" else "python.random.gauss",
        generatorVersion="1",
        generatorSeed=20261214,
        legs=["synthetic-left", "synthetic-right"],
        sampleDays=COUNT,
    )
    return p


def generator_id(p: Document) -> str:
    return identity(dict(example=p["example"], generator=p["study"], symbols=p["symbols"]))


def values(p: Document) -> tuple[list[list[D]], str]:
    require(p["sourceKind"] == "SYNTHETIC_ONLY" and p["example"] in CASES, "EXAMPLE")
    rng = random.Random(p["study"]["generatorSeed"])
    with localcontext(numeric_context()):
        first = [D(0) if p["example"] == "constant" else D(str(rng.gauss(0, 1))) for _ in range(COUNT)]
        columns = []
        for scale in (1, 2):
            raw = [x * scale for x in first]
            mean = sum(raw, D(0)) / COUNT
            columns.append([v - mean for v in raw])
    return columns, generator_id(p)
