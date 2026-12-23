"""独立事前设计只接受申报条件，不能生成观察样本或工作区凭证。"""

from __future__ import annotations

import ctypes
import errno
import os
import re
import sys
import tempfile
from decimal import Decimal, localcontext
from pathlib import Path

from nq_research.factors.numeric import numeric_context

from . import design, evidence, protocol
from .evidence import Document, Reader, canonical, decode, digest, identity, require

FILENAME = "preflight.json"
PARAMETERS = {"minimumEffect", "alternative", "assumedSigma", "sigmaFloor", "assumedDesignEffect", "alpha", "power"}


def _input(value: object) -> Document:
    if not isinstance(value, dict):
        raise evidence.Invalid("INPUT_FIELDS")
    fields = dict(
        schemaVersion="research-design-input.v1",
        hypothesis=value.get("hypothesis"),
        primaryEndpoint=value.get("primaryEndpoint"),
        assumptionBasis=value.get("assumptionBasis"),
        unit=value.get("unit"),
        design=value.get("design"),
        budget=value.get("budget"),
        availableCalendarPairs=value.get("availableCalendarPairs"),
    )
    require(value == fields, "INPUT_FIELDS")
    for key in ("hypothesis", "primaryEndpoint", "assumptionBasis"):
        protocol.validate_description(value[key])
    unit = value["unit"]
    require(isinstance(unit, str) and re.fullmatch(r"[\w%]{1,32}(?:/day)?", unit), "UNIT_REQUIRED")
    protocol.validate_description(unit.removesuffix("/day"))
    params, budget = value["design"], value["budget"]
    require(isinstance(params, dict) and set(params) == PARAMETERS, "DESIGN_FIELDS")
    require(isinstance(budget, dict) and set(budget) == {"comparisons"}, "BUDGET_FIELDS")
    return fields


def _explain(table: Document, gap: int, unit: str) -> str:
    with localcontext(numeric_context()):
        target = design.stable(Decimal(table["targetPower"]) * 100)
        power = f"{Decimal(table['power']):.2%}"
        effective = format(Decimal(table["projectedEffective"]), ".8g")
        difference = format(Decimal(table["mdeDifference"]), ".6g")
        level = format(Decimal(table["mdeEffectLevel"]), ".6g")
    need = f"还差{gap}个。" if gap else "申报日数已足够。"
    action = "先核实能否补足样本。保持原假设，暂停推进。" if gap else "下一步请核查数据来源和可用日历。"
    return (
        f"申报{table['availableCalendar']}个可用日对，预计相当于{effective}个有效日对。"
        f"达到{target}%目标功效需要{table['requiredCalendar']}个可用日对，{need}"
        f"当前预计功效为{power}，{action}"
        f"所需有效日对为{table['requiredEffective']}个。最小可检测差额约为{difference} {unit}，"
        f"加上最低效应后的水平约为{level} {unit}。仅评估申报条件下的容量，未验证策略效果。"
    )


def _calculate(data: Document) -> Document:
    params = {k: protocol.decimal_value(v) for k, v in data["design"].items()}
    require(params["sigmaFloor"] > 0, "DESIGN_RANGE")
    table = design.stable(
        design.capacity(
            params["minimumEffect"],
            params["alternative"],
            params["assumedSigma"],
            params["sigmaFloor"],
            params["assumedDesignEffect"],
            params["alpha"],
            data["budget"]["comparisons"],
            params["power"],
            data["availableCalendarPairs"],
        )
    )
    gap = max(0, table["requiredCalendar"] - table["availableCalendar"])
    return dict(
        method=design.METHOD,
        mode="PRE_DATA_DESIGN",
        sourceKind="ASSUMPTION_ONLY",
        estimateSource="ASSUMPTION",
        tradingAuthorization=False,
        unit=data["unit"],
        assumedStandardDeviation=data["design"]["assumedSigma"],
        minimumDesignStandardDeviation=data["design"]["sigmaFloor"],
        minimumEffect=data["design"]["minimumEffect"],
        alternative=data["design"]["alternative"],
        capacity=table,
        calendarShortfall=gap,
        reasonCodes=[] if table["sufficient"] else ["CALENDAR_CAPACITY"],
        status="DESIGN_READY" if table["sufficient"] else "INSUFFICIENT_EVIDENCE",
        explanation=_explain(table, gap, data["unit"]),
    )


def _record(data: Document, result: Document) -> Document:
    # 独立文件还绑定自身与规范编码器，不给旧工作区增加对新文件的依赖。
    root = Path(__file__).parent
    fingerprint = identity(
        {
            "workbench": evidence.implementation_id(),
            "preflight": digest(Reader().read(root / "preflight.py")),
            "compact": digest(Reader().read(root.parent / "dataset/frozen.py")),
        }
    )
    return dict(
        schemaVersion="research-design-preflight.v1",
        input=data,
        inputId=identity(data),
        packageVersion=evidence.package_version(),
        runtime=evidence.runtime(),
        implementationSha256=fingerprint,
        result=result,
    )


def _summary(record: Document, raw: bytes) -> Document:
    return dict(**record["result"], inputId=record["inputId"], preflightSha256=digest(raw))


def _local(path: Path) -> None:
    require(not path.drive or path.is_absolute(), "UNSAFE_PATH")
    if sys.platform == "win32":
        require(not path.absolute().drive.startswith("\\"), "UNSAFE_PATH")
        is_reserved = getattr(os.path, "isreserved", None)
        require(not (is_reserved(path) if is_reserved else path.is_reserved()), "UNSAFE_PATH")
        # 映射盘即使看起来有本机盘符，也不能作为离线输入或输出。
        require(ctypes.windll.kernel32.GetDriveTypeW(path.absolute().anchor) in (2, 3, 6), "UNSAFE_PATH")


def _rename_exclusive(stage: Path, output: Path) -> None:
    # Windows 的普通改名已拒绝替换。Linux 普通改名能覆盖空目录，必须由内核同时检查并发布。
    if sys.platform == "win32":
        stage.rename(output)
        return
    require(sys.platform == "linux", "ATOMIC_PUBLISH_UNAVAILABLE")
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise evidence.Invalid("ATOMIC_PUBLISH_UNAVAILABLE")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    at_fdcwd, rename_noreplace = -100, 1
    if rename(at_fdcwd, os.fsencode(stage), at_fdcwd, os.fsencode(output), rename_noreplace) != 0:
        error = ctypes.get_errno()
        if error in (errno.ENOSYS, errno.EOPNOTSUPP, errno.EINVAL):
            raise evidence.Invalid("ATOMIC_PUBLISH_UNAVAILABLE")
        raise OSError(error, os.strerror(error))


def _publish(output: Path, raw: bytes) -> None:
    require(output.name.rstrip(" .") == output.name and ":" not in output.name, "UNSAFE_PATH")
    require(not os.path.lexists(output), "OUTPUT_EXISTS")
    # 仅最终改名的占用错误属于目标冲突。暂存或同步故障不能伪装成另一个写者成功。
    try:
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".nq-stage-") as temp:
            stage = Path(temp) / "ready"
            stage.mkdir()
            evidence.put(stage / FILENAME, raw)
            try:
                _rename_exclusive(stage, output)
            except OSError as exc:
                if exc.errno in (errno.EEXIST, errno.ENOTEMPTY):
                    raise evidence.Invalid("OUTPUT_EXISTS") from exc
                raise
    except FileExistsError as exc:
        raise evidence.Invalid("IO_ERROR") from exc


def run(source: Path, output: Path) -> Document:
    _local(source)
    _local(output)
    parent = evidence.checked(output.parent, directory=True)
    for folder in (parent, *parent.parents):
        try:
            (folder / "workspace.json").lstat()
        except FileNotFoundError:
            continue
        raise evidence.Invalid("WORKSPACE_OUTPUT")
    data = _input(decode(Reader().read(source, 32 * evidence.KIB)))
    record = _record(data, _calculate(data))
    raw = canonical(record)
    _publish(output, raw)
    return _summary(record, raw)


def verify(path: Path, expected: str) -> Document:
    evidence.check_hash(expected)
    _local(path)
    raw = Reader().read(path, 64 * evidence.KIB, expected)
    saved = decode(raw)
    require(isinstance(saved, dict) and raw == canonical(saved), "NON_CANONICAL_EVIDENCE")
    data = _input(saved.get("input"))
    current = _record(data, {})
    require(
        saved.keys() == current.keys()
        and saved["schemaVersion"] == current["schemaVersion"]
        and isinstance(saved["result"], dict),
        "PREFLIGHT_FIELDS",
    )
    require(saved["inputId"] == current["inputId"], "INPUT_ID_MISMATCH")
    require(
        all(saved[key] == current[key] for key in ("runtime", "packageVersion", "implementationSha256")),
        "REPLAY_UNAVAILABLE",
    )
    # 字节比较还区分 JSON 中布尔值和整数，不能只依赖 Python 的字典相等。
    current["result"] = _calculate(data)
    require(canonical(current) == raw, "RECOMPUTE_MISMATCH")
    return _summary(current, raw)
