"""独立演练只承认固定模板和本实例的操作链，不继承注册研究的任何来源。"""

from decimal import Decimal
from uuid import UUID, uuid4

from . import corpus, examples
from .evidence import Document, Invalid, canonical, check_hash, identity, now, require


def metadata() -> Document:
    body = dict(
        schemaVersion="research-synthetic-workspace.v1",
        sourceKind="SYNTHETIC_ONLY",
        createdAt=now(),
        nonce=uuid4().hex,
    )
    return {**body, "workspaceId": identity(body)}


def validate(meta: Document) -> None:
    stamp, nonce = meta.get("createdAt"), meta.get("nonce")
    if not isinstance(stamp, str) or not isinstance(nonce, str):
        raise Invalid("WORKSPACE_IDENTITY")
    corpus.instant(stamp)
    require(stamp.endswith("Z") and len(nonce) == 32, "WORKSPACE_IDENTITY")
    try:
        token = UUID(nonce)
    except ValueError as exc:
        raise Invalid("WORKSPACE_IDENTITY") from exc
    require(token.hex == nonce and token.version == 4, "WORKSPACE_IDENTITY")
    expected = dict(
        schemaVersion="research-synthetic-workspace.v1",
        sourceKind="SYNTHETIC_ONLY",
        createdAt=stamp,
        nonce=nonce,
    )
    require(canonical(meta) == canonical({**expected, "workspaceId": identity(expected)}), "WORKSPACE_IDENTITY")


def template(workspace_id: str, case: str) -> Document:
    check_hash(workspace_id)
    # 仅复用虚拟统计参数。注册路径的来源字段不能进入独立协议或参与其身份。
    fields = examples.example_protocol("", "", None, case)
    for key in ("schemaVersion", "corpusId", "exposureRegisterSha256", "parentProtocolSha256"):
        del fields[key]
    return dict(schemaVersion="research-synthetic-protocol.v1", workspaceId=workspace_id, **fields)


def check_template(raw: bytes, draft: Document, workspace_id: str, case: str) -> Document:
    expected = template(workspace_id, case)
    require(draft.get("schemaVersion") == "research-synthetic-protocol.v1", "PROTOCOL_CONTRACT")
    require(raw == canonical(expected), "TEMPLATE_BINDING")
    return expected


def check_result(p: Document, result: Document, observed: bool) -> None:
    # 普通验真核对裁决语义和不可授予的权限。数值真伪另由严格复算判断。
    require(
        result["schemaVersion"] == "research-design-result.v1"
        and result["tradingAuthorization"] is False
        and result["marketIndependence"] == "NOT_ESTABLISHED"
        and result["originalMeanEffect"] == result["originalEconomicConfidenceInterval"] == "UNAVAILABLE"
        and result["seriesIds"] == p["symbols"]
        and result["familyId"] == p["budget"]["familyId"]
        and result["hypothesisId"] == identity(p["hypothesis"])
        and result["primaryEndpoint"] == p["primaryEndpoint"]
        and result["parameterVariants"] == p["study"]["parameterVariants"]
        and result["unit"] == p["unit"],
        "RESULT_MISMATCH",
    )
    if not observed:
        require(
            result["status"] == "DESIGN_READY" and result["reasonCodes"] == []
            and result["estimateSource"] == "ASSUMPTION" and "sampleId" not in result
            and result["capacity"]["availableCalendar"] == p["study"]["availableCalendarPairs"],
            "RESULT_MISMATCH",
        )
        return
    case = p["example"]
    status, reasons = {
        "iid": ("FEASIBLE", []),
        "constant": ("INSUFFICIENT_EVIDENCE", ["ZERO_VARIANCE"]),
        "overlap": ("METHOD_NOT_APPLICABLE", ["UNSUPPORTED_TIME_STRUCTURE"]),
    }[case]
    series = result["series"]
    require(
        result["status"] == status and result["reasonCodes"] == reasons
        and result["estimateSource"] == "CENTERED_PAIRED_SAMPLE"
        and isinstance(series, dict)
        and set(series) == (set() if case == "overlap" else set(p["symbols"]))
        and all(s["days"] == p["study"]["sampleDays"] for s in series.values()),
        "RESULT_MISMATCH",
    )


def explain(result: Document) -> str:
    if result["status"] == "FEASIBLE":
        series = result["series"]["SYN_A"]
        table = series["capacity"]
        message = (
            f"每列观察 {series['days']} 日，折合约 {Decimal(series['effective']):.2f} 个有效日对，"
            f"仍少于所需的 {table['requiredEffective']} 个。按观察依赖估计需要 {table['requiredCalendar']} 个可用日对，"
            f"未来 {table['availableCalendar']} 日可投影约 {Decimal(table['projectedEffective']):.2f} 个有效日对，"
            "仅在虚拟假设下容量足够。SYN_B 是同源序列的两倍，两列不能相加。"
        )
    elif result["status"] == "INSUFFICIENT_EVIDENCE":
        message = "常数列方差为零，无法估计所需的不确定性，不能推断为零风险。"
    else:
        message = "每 24 小时取一次 48 小时标签，区间重叠，日频方法不适用。未计算分列统计，不缩短标签重试。"
    return message + "本次观察已占用唯一尝试。请用 CLOSE_SYNTHETIC 关闭并复算，结果不授予交易权限。"
