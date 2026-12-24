"""按冻结身份组织本地研究证据。可变草稿与不可变输入、顺序回执分开保存。"""

from __future__ import annotations

import os
from contextlib import contextmanager
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from . import corpus, protocol, design, examples, samples, synthetic
from .evidence import (
    CSV_LIMIT,
    SYNTHETIC,
    Invalid,
    local_path,
    publish_exclusive,
    workspace_meta,
    KIB,
    Document,
    Reader,
    canonical,
    checked,
    decode,
    digest,
    fresh_directory,
    identity,
    check_hash,
    implementation_id,
    package_version,
    runtime,
    members,
    now,
    put,
    receipt,
    regular_size,
    require,
    verify_receipt,
    write_doc,
    writer,
)

ARCHIVE_EXPOSURE = "d395ba2a5d9bc50d0676a52e831ca2f699db025dd9a88dc28f87bb61fc89325d"
EXTENDED_EXPOSURE = "ab4cf01df51fdfd4f4c6156c1be951f82b5a52bb3a8d6e11e15c38bedae9e35b"
FOLDERS = ("exposure", "frozen", "inputs", "runs", "dispositions", "evidence")
WORKSPACE = "research-workspace.v1"
SYNTHETIC_FOLDERS = ("frozen", "inputs", "runs", "dispositions", "evidence")


def exposure_chain(archive: bytes, extended: bytes) -> Document:
    original, extension = decode(archive), decode(extended)
    require(extension["priorSha256"] == digest(archive) and extension["priorRegister"] == original, "EXPOSURE_PRIOR")
    # 旧清单未绑定暴露登记。以已验收的两份外部摘要固定 v1 继承规则，不能自行替换历史。
    require(digest(archive) == ARCHIVE_EXPOSURE and digest(extended) == EXTENDED_EXPOSURE, "EXPOSURE_IDENTITY")
    chain: list[Document] = []

    def append(source: str, symbols: list[str], window: list[str], kinds: list[str], purpose: str) -> None:
        body = dict(
            ordinal=len(chain) + 1,
            previous=chain[-1]["id"] if chain else None,
            sourceSha256=source,
            symbols=symbols,
            utcHalfOpen=window,
            labelKinds=kinds,
            purpose=purpose,
        )
        chain.append({**body, "id": identity(body)})

    # 只解释已核过的旧版结构，自由文本不赋予独立性，未知标签保留未知。
    for row in original["known"]:
        version = row["version"]
        symbols = [s.strip() + "-USDT" for s in row["symbols"].split(",")]
        if version == "V108":
            kinds = ["FEATURE", "EVENT", "RETURN"]
        elif row["labels"].partition("；")[0] == "RAW_QC_ONLY":
            kinds = ["RAW_QC"]
        elif version == "历史默认":
            kinds = ["UNKNOWN_PRIOR_EXPOSURE"]
        elif (version == "V103" and symbols == ["ETH-USDT"]) or row["labels"] == "96小时真实种子。":
            kinds = ["RAW_QC", "UNKNOWN_PRIOR_EXPOSURE"]
        else:
            kinds = ["RETURN"]
        append(ARCHIVE_EXPOSURE, symbols, row["utcHalfOpen"], kinds, version)
    append(ARCHIVE_EXPOSURE, [], [], ["SYNTHETIC"], "nonMarketTests")
    append(
        EXTENDED_EXPOSURE,
        list(corpus.SYMBOLS),
        ["2023-12-02", protocol.SEALED_FROM],
        ["FEATURE", "UTILITY", "CENTERED_STATISTIC"],
        "EXPLORATION",
    )
    append(
        EXTENDED_EXPOSURE,
        list(corpus.SYMBOLS),
        [protocol.SEALED_FROM, protocol.SEALED_TO],
        [],
        "SEALED_FOR_NEW_RESEARCH_LABELS",
    )
    return dict(schemaVersion="research-exposure.v1", entries=chain, independence="UNKNOWN_PRIOR_EXPOSURE")


def init_outputs(meta: Document) -> dict[str, str]:
    outputs = {
        "workspace.json": identity(meta),
        "exposure/archive.json": ARCHIVE_EXPOSURE,
        "exposure/extension.json": EXTENDED_EXPOSURE,
        "exposure/register.json": meta["exposureRegisterSha256"],
    }
    if meta["parentProtocolSha256"] is not None:
        outputs["evidence/parent-protocol.json"] = meta["parentProtocolSha256"]
    return outputs


def initialize(root: Path, registration: Path, exposures: list[Path], parent: Path | None = None) -> Document:
    require(len(exposures) == 2, "TWO_EXPOSURES_REQUIRED")
    reg, _ = corpus.read_registration(registration)
    require(reg["corpusId"] == corpus.EXPOSURE_CORPUS, "UNKNOWN_PRIOR_EXPOSURE")
    registration = checked(registration)
    source = Path(reg["sourceDirectory"])
    require(
        not any(
            root.absolute().is_relative_to(p)
            for p in (source, registration.parent, *(checked(f).parent for f in exposures))
        ),
        "READ_ONLY_SOURCE",
    )
    parent_hash = None
    if parent is not None:
        parent = checked(parent)
        require(parent.name == "protocol.json" and parent.parents[1].name == "frozen", "PARENT_PROTOCOL")
        prior = verify(parent.parents[2])
        parent_hash = prior.protocol_id
        require(
            parent_hash
            and parent.parent.name == parent_hash
            and not prior.independent
            and prior.meta["corpusId"] == reg["corpusId"]
            and not root.absolute().is_relative_to(parent.parents[2].absolute()),
            "PARENT_PROTOCOL",
        )
    reader = Reader()
    archive, extension = (reader.read(f) for f in exposures)
    chain = exposure_chain(archive, extension)
    metadata = dict(
        schemaVersion=WORKSPACE,
        createdAt=now(),
        nonce=uuid4().hex,
        corpusId=reg["corpusId"],
        corpusVersion=reg["corpusVersion"],
        registrationSha256=identity(reg),
        registrationFile=str(registration),
        exposureRegisterSha256=identity(chain),
        parentProtocolSha256=parent_hash,
    )
    meta = {**metadata, "workspaceId": identity(metadata)}
    with fresh_directory(root) as stage:
        for folder in FOLDERS:
            (stage / folder).mkdir()
        put(stage / "exposure/archive.json", archive)
        put(stage / "exposure/extension.json", extension)
        write_doc(stage / "exposure/register.json", chain)
        write_doc(stage / "workspace.json", meta)
        if parent is not None:
            put(stage / "evidence/parent-protocol.json", reader.read(parent, expected=parent_hash))
        write_doc(stage / "draft.json", {})
        first = receipt(1, "workspace.init", None, init_outputs(meta), {"registration": identity(reg)})
        write_doc(stage / "evidence/0001.json", first)
        verify(stage)
    return {key: meta[key] for key in ("workspaceId", "corpusId", "registrationSha256", "exposureRegisterSha256")}


def initialize_synthetic(root: Path) -> Document:
    local_path(root)
    parent = checked(root.parent, directory=True)
    for folder in (parent, *parent.parents):
        try:
            (folder / "workspace.json").lstat()
        except FileNotFoundError:
            continue
        raise Invalid("WORKSPACE_OUTPUT")
    meta = synthetic.metadata()
    try:
        with fresh_directory(root) as stage:
            for name in SYNTHETIC_FOLDERS:
                (stage / name).mkdir()
            write_doc(stage / "workspace.json", meta)
            write_doc(stage / "draft.json", {})
            outputs = {"workspace.json": identity(meta), "draft.json": identity({})}
            first = receipt(1, "workspace.init-synthetic", None, outputs, {})
            write_doc(stage / "evidence/0001.json", first)
            verify(stage)
    except FileExistsError as exc:
        # 目标占用已由排他发布翻译。暂存或同步错误不能误报为竞争失败。
        raise Invalid("IO_ERROR") from exc
    return dict(
        workspaceId=meta["workspaceId"], sourceKind=meta["sourceKind"],
        receiptSha256=first["receiptSha256"], evidenceHeadSha256=identity(first),
    )


@dataclass
class State:
    meta: Document
    registration: Document
    index: Document
    draft: Document
    receipts: list[Document]
    protocol_id: str | None

    results: dict[str, Document] = field(default_factory=dict)
    slices: Document = field(default_factory=dict)
    disposition: Document | None = None

    @property
    def independent(self) -> bool:
        return self.meta.get("schemaVersion") == SYNTHETIC

    def blank(self, case: str | None = None, *, statistical: bool = True) -> Document:
        if self.independent:
            if case is None:
                raise Invalid("EXAMPLE_REQUIRED")
            return synthetic.template(self.meta["workspaceId"], case)
        corpus_id = self.meta["corpusId"]
        exposure = self.meta["exposureRegisterSha256"]
        parent = self.meta["parentProtocolSha256"]
        if case is not None:
            return examples.example_protocol(corpus_id, exposure, parent, case)
        return protocol.template(corpus_id, exposure, parent, statistical=statistical)


def _canonical_file(path: Path) -> Document:
    raw = Reader().read(path)
    value = decode(raw)
    require(isinstance(value, dict) and raw == canonical(value), "NON_CANONICAL_EVIDENCE")
    return value


def _folder(root: Path, expected: set[str]) -> None:
    require(members(root, len(expected) + 1) == expected, "EVIDENCE_MEMBERS")


def _freeze_files(state: State, draft_hash: str) -> dict[str, bytes]:
    data = canonical(state.draft)
    pid = digest(data)
    bindings = dict(
        protocolId=pid,
        workspaceId=state.meta["workspaceId"],
        draftSha256=draft_hash,
    )
    if not state.independent:
        bindings.update(
            registrationSha256=state.meta["registrationSha256"],
            exposureRegisterSha256=state.meta["exposureRegisterSha256"],
        )
    return {
        "protocol.json": data,
        "protocol.json.sha256": f"{pid}  protocol.json\n".encode(),
        "bindings.json": canonical(bindings),
    }


def _file_hashes(directory: str, files: dict[str, bytes]) -> dict[str, str]:
    return {f"{directory}/{name}": digest(data) for name, data in files.items()}


def _slice_metadata(state: State, symbol: str) -> tuple[list[Document], Document, Document]:
    selected, info = protocol.slice_plan(state.draft, symbol, state.index)
    info.update(protocolId=state.protocol_id, corpusId=state.meta["corpusId"])
    reads = dict(
        symbol=symbol,
        headerBytes=len(corpus.HEADER),
        offset=selected[0]["offset"],
        length=sum(day["length"] for day in selected),
        firstRow=selected[0]["firstRow"],
        rows=len(selected) * 24,
        utcHalfOpen=info["utcHalfOpen"],
        dayRangeSha256=identity(selected),
    )
    return selected, info, reads


def _read_days(path: Path, days: list[Document], *, source: bool) -> bytes:
    # 禁止预读跨越探索上限；逐日请求已签入的精确字节范围。
    size = regular_size(path, CSV_LIMIT)
    with path.open("rb", buffering=0) as stream:
        header = stream.read(len(corpus.HEADER))
        require(header == corpus.HEADER, "HEADER")
        if source:
            stream.seek(days[0]["offset"])
        chunks = [header]
        for day in days:
            if source:
                require(stream.tell() == day["offset"], "INDEX_ORDER")
            data = stream.read(day["length"])
            require(len(data) == day["length"] and digest(data) == day["sha256"], "DAY_DIGEST")
            chunks.append(data)
        require(source or stream.tell() == size, "SLICE_LENGTH")
    return b"".join(chunks)


def _slice_files(info: Document, data: bytes) -> dict[str, bytes]:
    return {"bars.csv": data, "calendar.json": canonical({**info, "csvSha256": digest(data)})}


def _registered(root: Path, meta: Document, reader: Reader) -> tuple[Document, Document]:
    _folder(root / "exposure", {"archive.json", "extension.json", "register.json"})
    reader = Reader()
    chain = exposure_chain(reader.read(root / "exposure/archive.json"), reader.read(root / "exposure/extension.json"))
    require(reader.read(root / "exposure/register.json") == canonical(chain), "EXPOSURE_CHAIN")
    require(
        set(meta)
        == {
            "schemaVersion",
            "createdAt",
            "nonce",
            "corpusId",
            "corpusVersion",
            "registrationSha256",
            "registrationFile",
            "exposureRegisterSha256",
            "parentProtocolSha256",
            "workspaceId",
        }
        and meta["schemaVersion"] == WORKSPACE
        and meta["workspaceId"] == identity({k: v for k, v in meta.items() if k != "workspaceId"})
        and meta["exposureRegisterSha256"] == identity(chain),
        "WORKSPACE_IDENTITY",
    )
    reg_path = Path(meta["registrationFile"])
    require(reg_path.is_absolute() and reg_path.name == "registration.json", "REGISTRATION_PATH")
    reg, index = corpus.read_registration(reg_path)
    require(
        identity(reg) == meta["registrationSha256"]
        and reg["corpusId"] == meta["corpusId"] == corpus.EXPOSURE_CORPUS
        and reg["corpusVersion"] == meta["corpusVersion"],
        "REGISTRATION_MISMATCH",
    )
    return reg, index


def verify(root: Path, *, locked: bool = False, recompute: bool = False) -> State:
    """重建合法操作顺序和每个文件的预期身份。验真不打开原始行情。"""
    meta = workspace_meta(root)
    if meta["schemaVersion"] == SYNTHETIC:
        synthetic.validate(meta)
        try:
            return _verify(root, meta, locked, recompute)
        except Invalid as exc:
            exc.source_kind = "SYNTHETIC_ONLY"
            raise
    return _verify(root, meta, locked, recompute)


def _verify(root: Path, meta: Document, locked: bool, recompute: bool) -> State:
    independent = meta["schemaVersion"] == SYNTHETIC
    folders = SYNTHETIC_FOLDERS if independent else FOLDERS
    expected = {*folders, "workspace.json", "draft.json"}
    if locked:
        expected.add(".writer")
        _folder(root / ".writer", set())
    _folder(root, expected)
    reader = Reader()
    if independent:
        reg: Document = {}
        index: Document = {}
    else:
        reg, index = _registered(root, meta, reader)
    draft_raw = reader.read(root / "draft.json")
    draft = decode(draft_raw)
    require(isinstance(draft, dict), "DRAFT")
    evidence = root / "evidence"
    evidence_names = members(evidence, 10)
    names = evidence_names.copy()
    if not independent and meta["parentProtocolSha256"] is not None:
        prior = _canonical_file(evidence / "parent-protocol.json")
        require(identity(prior) == meta["parentProtocolSha256"], "PARENT_PROTOCOL")
        protocol.validate(prior, reg, meta["exposureRegisterSha256"], prior["parentProtocolSha256"])
        names.remove("parent-protocol.json")
    require(
        1 <= len(names) <= (6 if independent else 8) and names == {f"{i + 1:04}.json" for i in range(len(names))},
        "INCOMPLETE_OPERATION",
    )
    records = []
    for name in sorted(names):
        raw = reader.read(evidence / name, 16 * KIB)
        record = decode(raw)
        require(raw == canonical(record), "NON_CANONICAL_EVIDENCE")
        records.append(record)
    times = [corpus.instant(meta["createdAt"]), *(corpus.instant(r["completedAt"]) for r in records)]
    require(times == sorted(times), "RECEIPT_ORDER")
    state = State(meta, reg, index, draft, records, None)
    if independent:
        outputs = {"workspace.json": identity(meta), "draft.json": identity({})}
        verify_receipt(records[0], 1, None, "workspace.init-synthetic", outputs, {})
    else:
        verify_receipt(records[0], 1, None, "workspace.init", init_outputs(meta), {"registration": identity(reg)})
    if len(records) == 1:
        require(draft_raw == b"{}", "UNPREPARED_DRAFT")
    if len(records) >= 2:
        # 旧草稿没有统计声明。仅按原回执复原其模板，不能借旧协议启动新研究。
        prepare_reads: Document = {"workspace": meta["workspaceId"]}
        statistical = "template" in records[1]["reads"]
        case = records[1]["reads"].get("example")
        if independent:
            blank = synthetic.check_template(draft_raw, draft, meta["workspaceId"], case)
            prepare_reads.update(example=case)
        else:
            if statistical:
                prepare_reads.update(template=protocol.TEMPLATE, example=case)
            blank = state.blank(case, statistical=statistical)
        verify_receipt(
            records[1],
            2,
            identity(records[0]),
            "protocol.prepare",
            {"draft.json": identity(blank)},
            prepare_reads,
        )
    if len(records) >= 3:
        if not independent:
            require(("study" in draft) == statistical and draft.get("example") == case, "TEMPLATE_BINDING")
            protocol.validate(draft, reg, meta["exposureRegisterSha256"], meta["parentProtocolSha256"])
        state.protocol_id = identity(draft)
        sub = "frozen/" + state.protocol_id
        files = _freeze_files(state, digest(draft_raw))
        _folder(root / sub, set(files))
        for name, content in files.items():
            require(reader.read(root / sub / name) == content, "FROZEN_MISMATCH")
        verify_receipt(
            records[2],
            3,
            identity(records[1]),
            "protocol.freeze",
            _file_hashes(sub, files),
            {"draftSha256": digest(draft_raw)},
        )
    _folder(root / "frozen", {state.protocol_id} if state.protocol_id else set())
    if recompute and not independent:
        require(state.protocol_id and draft["sourceKind"] == "SYNTHETIC_ONLY", "REPLAY_UNAVAILABLE")
    symbols: set[str] = set()
    for number, record in enumerate(records[3:], 4):
        require(state.disposition is None, "WORKSPACE_CLOSED")
        if independent:
            expected_action = ("design.requirements", "design.feasibility", "disposition.record")[number - 4]
            require(record["operation"] == expected_action, "INVALID_ORDER")
        if record["operation"] != "corpus.slice":
            _verify_operation(root, state, number, record, recompute and not independent)
            continue
        require(
            "feasibility" not in state.results
            and state.results.get("requirements", {}).get("status", "DESIGN_READY") == "DESIGN_READY",
            "INVALID_ORDER",
        )
        symbol = record["reads"]["symbol"]
        require(symbol in corpus.SYMBOLS and symbol not in symbols, "SLICE_SYMBOL")
        symbols.add(symbol)
        sub = "inputs/" + symbol
        _folder(root / sub, {"bars.csv", "calendar.json"})
        days, info, reads = _slice_metadata(state, symbol)
        data = _read_days(root / sub / "bars.csv", days, source=False)
        files = _slice_files(info, data)
        require(reader.read(root / sub / "calendar.json") == files["calendar.json"], "CALENDAR_MISMATCH")
        verify_receipt(record, number, identity(records[number - 2]), "corpus.slice", _file_hashes(sub, files), reads)
        state.slices[symbol] = {k: digest(v) for k, v in files.items()}
    _folder(root / "inputs", symbols)
    _folder(root / "runs", set(state.results))
    _folder(root / "dispositions", {"final"} if state.disposition else set())
    if recompute:
        require("feasibility" in state.results, "REPLAY_UNAVAILABLE")
        if independent:
            # 先查完整性，避免把损坏的后续记录误报为旧环境不可复算。
            _check_runtime(records[3]["reads"], "REPLAY_UNAVAILABLE")
            sample = samples.stored(draft, {}, root / "runs/feasibility")
            require(sample.files == samples.generate(draft), "SYNTHETIC_INPUT_MISMATCH")
            for kind, observed in (("requirements", None), ("feasibility", sample)):
                require(canonical(_calculate(state, observed)) == canonical(state.results[kind]), "RECOMPUTE_MISMATCH")
    if not locked:
        # 验真不能创建读锁。读取期间写者可能已提交回执却在解锁前中断，
        # 只有同一实例、同一链头且仍无 pending 和写锁时才能返回成功。
        require(canonical(workspace_meta(root)) == canonical(meta), "WORKSPACE_CHANGED")
        reader.read(evidence / f"{len(records):04}.json", 16 * KIB, identity(records[-1]))
        _folder(evidence, evidence_names)
        _folder(root, expected)
    return state


def _check_runtime(request: Document, reason: str) -> None:
    require(
        request["implementationSha256"] == implementation_id()
        and request["runtime"] == runtime()
        and request["packageVersion"] == package_version(),
        reason,
    )


@contextmanager
def _writing(root: Path) -> Iterator[State]:
    with writer(root) as initial:
        meta = workspace_meta(root)
        require(canonical(initial) == canonical(meta), "WORKSPACE_CHANGED")
        if meta["schemaVersion"] == SYNTHETIC:
            synthetic.validate(meta)
        try:
            state = _verify(root, meta, locked=True, recompute=False)
            yield state
        except Invalid as exc:
            if meta["schemaVersion"] == SYNTHETIC:
                exc.source_kind = "SYNTHETIC_ONLY"
            raise
        except FileExistsError as exc:
            # 已存在的发布目标和锁由专门的排他原语处理，其他暂存失败是 I/O 故障。
            raise Invalid("IO_ERROR") from exc


def _publish(
    root: Path,
    state: State,
    action: str,
    folder: str,
    files: dict[str, bytes],
    reads: Document,
    *,
    reserved: bool = False,
) -> Document:
    number = len(state.receipts) + 1
    evidence = root / "evidence"
    pending = evidence / f"{number:04}.pending"
    if not reserved:
        pending.mkdir()
    # 先预占编号。失败留存 pending，缺少最后的回执不能当作成功。
    target = pending / "payload"
    target.mkdir()
    for name, data in files.items():
        if reserved and name == "request.json":
            require(Reader().read(pending / "reservation.json") == data, "REQUEST_MISMATCH")
            publish_exclusive(pending / "reservation.json", target / name)
        else:
            put(target / name, data)
    outputs = _file_hashes(folder, files) if folder else {"draft.json": digest(files["draft.json"])}
    record = receipt(number, action, identity(state.receipts[-1]), outputs, reads)
    require(corpus.instant(record["completedAt"]) >= corpus.instant(state.receipts[-1]["completedAt"]), "RECEIPT_ORDER")
    write_doc(pending / "receipt.json", record)
    verify_receipt(
        _canonical_file(pending / "receipt.json"), number, identity(state.receipts[-1]), action, outputs, reads
    )
    if folder:
        require(not os.path.lexists(root / folder), "OUTPUT_EXISTS")
        publish_exclusive(target, root / folder)
        # Windows 可能允许目录改名却无法再打开过长的子路径。读回失败则保留未完成编号。
        for name, data in files.items():
            require(Reader().read(root / folder / name, len(data)) == data, "PUBLISH_MISMATCH")
    else:
        require(Reader().read(root / "draft.json") == b"{}", "DRAFT_CONFLICT")
        (target / "draft.json").replace(root / "draft.json")
        target.rmdir()
        require(Reader().read(root / "draft.json") == files["draft.json"], "PUBLISH_MISMATCH")
    publish_exclusive(pending / "receipt.json", evidence / f"{number:04}.json")
    pending.rmdir()
    publication = dict(receiptSha256=record["receiptSha256"], operationNumber=number, files=outputs)
    if state.independent:
        publication["evidenceHeadSha256"] = identity(record)
    return publication


def prepare(root: Path, case: str | None = None) -> Document:
    with _writing(root) as state:
        require(len(state.receipts) == 1, "ALREADY_PREPARED")
        reads = dict(workspace=state.meta["workspaceId"], example=case)
        if not state.independent:
            reads["template"] = protocol.TEMPLATE
        return _publish(
            root,
            state,
            "protocol.prepare",
            "",
            {"draft.json": canonical(state.blank(case))},
            reads,
        )


def freeze(root: Path) -> Document:
    with _writing(root) as state:
        require(len(state.receipts) == 2, "ALREADY_FROZEN" if state.protocol_id else "NOT_PREPARED")
        if not state.independent:
            reads = state.receipts[1]["reads"]
            require(
                ("study" in state.draft) == ("template" in reads) and state.draft.get("example") == reads.get("example"),
                "TEMPLATE_BINDING",
            )
            protocol.validate(
                state.draft, state.registration, state.meta["exposureRegisterSha256"], state.meta["parentProtocolSha256"]
            )
        raw = Reader().read(root / "draft.json")
        require(canonical(decode(raw)) == canonical(state.draft), "DRAFT_CHANGED")
        if state.independent:
            require(raw == canonical(state.draft), "NON_CANONICAL_EVIDENCE")
        pid = identity(state.draft)
        record = _publish(
            root,
            state,
            "protocol.freeze",
            "frozen/" + pid,
            _freeze_files(state, digest(raw)),
            {"draftSha256": digest(raw)},
        )
        return dict(protocolId=pid, sourceKind=state.draft["sourceKind"], **record)


def slice_corpus(root: Path, symbol: str) -> Document:
    with _writing(root) as state:
        require(not state.independent, "SOURCE_KIND")
        require(state.protocol_id, "PROTOCOL_NOT_FROZEN")
        require(
            state.disposition is None
            and "feasibility" not in state.results
            and state.results.get("requirements", {}).get("status", "DESIGN_READY") == "DESIGN_READY",
            "WORKSPACE_CLOSED",
        )
        require(symbol in corpus.SYMBOLS and not (root / "inputs" / symbol).exists(), "SLICE_CONFLICT")
        days, info, reads = _slice_metadata(state, symbol)
        source = Path(state.registration["sourceDirectory"]) / "normalized" / (symbol + ".csv")
        last = state.index[symbol][-1]
        require(regular_size(source, CSV_LIMIT) == last["offset"] + last["length"], "SOURCE_SIZE")
        data = _read_days(source, days, source=True)
        record = _publish(root, state, "corpus.slice", "inputs/" + symbol, _slice_files(info, data), reads)
        return dict(
            protocolId=state.protocol_id,
            rows=info["rows"],
            eligibleDays=info["eligibleDays"],
            csvSha256=digest(data),
            **record,
        )


def _admit(state: State, kind: str) -> None:
    require(state.disposition is None, "WORKSPACE_CLOSED")
    require(state.protocol_id, "PROTOCOL_NOT_FROZEN")
    require("study" in state.draft, "STATISTICAL_PROTOCOL_REQUIRED")
    require(kind in ("requirements", "feasibility"), "OPERATION")
    require(kind not in state.results, "BUDGET_EXHAUSTED")
    if kind == "feasibility":
        require(state.results.get("requirements", {}).get("status") == "DESIGN_READY", "DESIGN_REQUIRED")
        if state.draft["sourceKind"] == "OFFLINE_CORPUS":
            require(set(state.slices) == set(state.draft["symbols"]), "SLICE_BINDINGS")


def _request(
    state: State, kind: str, sample: samples.Sample | None, fingerprint: str, env: Document, package: str
) -> Document:
    p = state.draft
    check_hash(fingerprint)
    req: Document = dict(
        schemaVersion="research-design-request.v1",
        method=design.METHOD,
        mode=kind,
        protocolId=state.protocol_id,
        sourceKind=p["sourceKind"],
        runtime=env,
        implementationSha256=fingerprint,
        budget=p["budget"],
        attempt=1 if sample else 0,
        comparisonIds=[
            identity(
                [
                    p["budget"]["familyId"],
                    p["hypothesis"],
                    p["primaryEndpoint"],
                    symbol,
                    p["study"]["parameterVariants"],
                ]
            )
            for symbol in p["symbols"]
        ],
        marketRowsReadForStatistics=0,
        packageVersion=package,
    )
    if sample:
        req.update(
            sampleId=sample.sample_id,
            requirementsSha256=identity(state.results["requirements"]),
            sourceSha256=digest(sample.files["source.json"]),
            pairsSha256=digest(sample.files["pairs.csv"]),
            firstDate=sample.days[0].isoformat(),
            lastDate=sample.days[-1].isoformat(),
            rows=len(sample.days) * len(sample.columns),
            slices=state.slices,
        )
    return req


def _calculate(state: State, sample: samples.Sample | None) -> Document:
    if sample is None:
        return design.requirements(state.draft)
    return design.feasibility(state.draft, sample.sample_id, sample.days, sample.columns, sample.states)


def run_design(root: Path, kind: str, *, case: str | None = None, manifest: Path | None = None) -> Document:
    with _writing(root) as state:
        _admit(state, kind)
        sample = None
        if kind == "feasibility":
            # 不能把不同实现或环境下的设计表静默接到当前观察计算。
            prior = next(r["reads"] for r in state.receipts if r["operation"] == "design.requirements")
            require(not state.independent or manifest is None, "SOURCE_KIND")
            _check_runtime(prior, "DESIGN_RUNTIME_MISMATCH")
            require((case is None) != (manifest is None), "SOURCE_REQUIRED")
            if manifest is not None:
                sample = samples.external(state.draft, state.slices, manifest)
            else:
                require(case == state.draft.get("example"), "EXAMPLE_MISMATCH")
                sample = samples.parse(state.draft, {}, samples.generate(state.draft))
        else:
            require(case is None and manifest is None, "UNEXPECTED_SAMPLE")
        request = _request(state, kind, sample, implementation_id(), runtime(), package_version())
        if sample:
            require(_same_environment(prior, request), "DESIGN_RUNTIME_MISMATCH")
        # 在取得观察数据之前完成的需求声明校验不占研究预算。
        if sample is None:
            result = design.requirements(state.draft)
        # 来源无效时不读取统计值。接受输入后，先预占操作槽，异常退出保留尝试证据。
        pending = root / "evidence" / f"{len(state.receipts) + 1:04}.pending"
        pending.mkdir()
        write_doc(pending / "reservation.json", request)
        try:
            if sample is not None:
                result = _calculate(state, sample)
        except (ValueError, ArithmeticError, OSError):
            write_doc(pending / "failure.json", dict(status="FAILED", requestSha256=identity(request)))
            raise
        files = {"request.json": canonical(request), "result.json": canonical(result)}
        if sample:
            files.update(sample.files)
        publication = _publish(root, state, "design." + kind, "runs/" + kind, files, request, reserved=True)
        response = dict(**publication, resultSha256=identity(result), **result)
        if state.independent and sample:
            response["explanation"] = synthetic.explain(result)
        return response


def _disposition(state: State, decision: str, stamp: str) -> Document:
    require(state.disposition is None and state.results, "RESULT_REQUIRED")
    result = state.results.get("feasibility", state.results["requirements"])
    status = result["status"]
    require(status != "DESIGN_READY", "OBSERVATION_REQUIRED")
    expected = {
        "INSUFFICIENT_EVIDENCE": "CLOSE_INSUFFICIENT",
        "METHOD_NOT_APPLICABLE": "CLOSE_NOT_APPLICABLE",
        "FEASIBLE": "SUBMIT_FOR_REVIEW",
    }[status]
    synthetic = state.draft["sourceKind"] == "SYNTHETIC_ONLY"
    require(decision == ("CLOSE_SYNTHETIC" if synthetic else expected), "DISPOSITION_MISMATCH")
    corpus.instant(stamp)
    return dict(
        schemaVersion="research-disposition.v1",
        protocolId=state.protocol_id,
        sourceKind=result["sourceKind"],
        decision=decision,
        status=status,
        reasonCodes=result["reasonCodes"],
        resultSha256=identity(result),
        recordedAt=stamp,
        tradingAuthorization=False,
    )


def record_disposition(root: Path, decision: str) -> Document:
    with _writing(root) as state:
        value = _disposition(state, decision, now())
        publication = _publish(
            root,
            state,
            "disposition.record",
            "dispositions/final",
            {"disposition.json": canonical(value)},
            {"resultSha256": value["resultSha256"]},
        )
        return dict(
            **publication,
            protocolId=state.protocol_id,
            sourceKind=value["sourceKind"],
            decision=decision,
            dispositionSha256=identity(value),
            resultSha256=value["resultSha256"],
        )


def _same_environment(first: Document, second: Document) -> bool:
    return all(first[k] == second[k] for k in ("runtime", "implementationSha256", "packageVersion"))


def _verify_operation(root: Path, state: State, number: int, record: Document, recompute: bool) -> None:
    action = record["operation"]
    previous = identity(state.receipts[number - 2])
    if action == "disposition.record":
        folder = "dispositions/final"
        _folder(root / folder, {"disposition.json"})
        value = _canonical_file(root / folder / "disposition.json")
        expected = _disposition(state, value["decision"], value["recordedAt"])
        require(
            canonical(value) == canonical(expected)
            and corpus.instant(state.receipts[number - 2]["completedAt"])
            <= corpus.instant(value["recordedAt"])
            <= corpus.instant(record["completedAt"]),
            "DISPOSITION_MISMATCH",
        )
        verify_receipt(
            record,
            number,
            previous,
            action,
            {folder + "/disposition.json": identity(expected)},
            {"resultSha256": expected["resultSha256"]},
        )
        state.disposition = value
        return
    require(action in ("design.requirements", "design.feasibility"), "OPERATION")
    kind = action.split(".")[1]
    _admit(state, kind)
    sub = "runs/" + kind
    folder_path = root / sub
    names = {"request.json", "result.json"}
    if kind == "feasibility":
        names.update(("source.json", "pairs.csv"))
    _folder(folder_path, names)
    request = _canonical_file(folder_path / "request.json")
    result = _canonical_file(folder_path / "result.json")
    sample = samples.stored(state.draft, state.slices, folder_path) if kind == "feasibility" else None
    fingerprint = request["implementationSha256"]
    require(
        canonical(request)
        == canonical(_request(state, kind, sample, fingerprint, record["runtime"], request["packageVersion"])),
        "REQUEST_MISMATCH",
    )
    files = {"request.json": canonical(request), "result.json": canonical(result)}
    if sample:
        files.update(sample.files)
    verify_receipt(record, number, previous, action, _file_hashes(sub, files), request)
    modes = (
        ("OBSERVED_SAMPLE_FEASIBILITY", ("FEASIBLE", "INSUFFICIENT_EVIDENCE", "METHOD_NOT_APPLICABLE"))
        if sample
        else ("PRE_DATA_DESIGN", ("DESIGN_READY", "INSUFFICIENT_EVIDENCE"))
    )
    require(
        result["protocolId"] == state.protocol_id
        and result["sourceKind"] == state.draft["sourceKind"]
        and result["method"] == design.METHOD
        and result["mode"] == modes[0]
        and result["status"] in modes[1]
        and (sample is None or result["sampleId"] == sample.sample_id),
        "RESULT_MISMATCH",
    )
    if state.independent:
        require(isinstance(request["packageVersion"], str) and request["packageVersion"], "REQUEST_MISMATCH")
        if sample:
            require(_same_environment(state.receipts[3]["reads"], request), "REQUEST_MISMATCH")
        synthetic.check_result(state.draft, result, sample is not None)
    if recompute:
        require(
            request["runtime"] == runtime()
            and request["packageVersion"] == package_version()
            and fingerprint == implementation_id(),
            "REPLAY_UNAVAILABLE",
        )
        if sample:
            require(sample.files == samples.generate(state.draft), "SYNTHETIC_INPUT_MISMATCH")
        require(canonical(_calculate(state, sample)) == canonical(result), "RECOMPUTE_MISMATCH")
    state.results[kind] = result
