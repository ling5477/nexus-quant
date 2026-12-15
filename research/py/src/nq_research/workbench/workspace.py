"""按冻结身份组织本地研究证据。可变草稿与不可变输入、顺序回执分开保存。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from . import corpus, protocol
from .evidence import (
    CSV_LIMIT,
    KIB,
    Document,
    Reader,
    canonical,
    checked,
    decode,
    digest,
    fresh_directory,
    identity,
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


@dataclass
class State:
    meta: Document
    registration: Document
    index: Document
    draft: Document
    receipts: list[Document]
    protocol_id: str | None

    def blank(self) -> Document:
        return protocol.template(
            self.meta["corpusId"], self.meta["exposureRegisterSha256"], self.meta["parentProtocolSha256"]
        )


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
        registrationSha256=state.meta["registrationSha256"],
        draftSha256=draft_hash,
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


def verify(root: Path, *, locked: bool = False) -> State:
    """重建合法操作顺序和每个文件的预期身份。验真不打开原始行情。"""
    expected = {*FOLDERS, "workspace.json", "draft.json"}
    if locked:
        expected.add(".writer")
    _folder(root, expected)
    for name in ("runs", "dispositions"):
        _folder(root / name, set())
    _folder(root / "exposure", {"archive.json", "extension.json", "register.json"})
    reader = Reader()
    chain = exposure_chain(reader.read(root / "exposure/archive.json"), reader.read(root / "exposure/extension.json"))
    require(reader.read(root / "exposure/register.json") == canonical(chain), "EXPOSURE_CHAIN")
    meta = _canonical_file(root / "workspace.json")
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
    draft_raw = reader.read(root / "draft.json")
    draft = decode(draft_raw)
    require(isinstance(draft, dict), "DRAFT")
    evidence = root / "evidence"
    names = members(evidence, 7)
    if meta["parentProtocolSha256"] is not None:
        prior = _canonical_file(evidence / "parent-protocol.json")
        require(identity(prior) == meta["parentProtocolSha256"], "PARENT_PROTOCOL")
        protocol.validate(prior, reg, identity(chain), prior["parentProtocolSha256"])
        names.remove("parent-protocol.json")
    require(1 <= len(names) <= 5 and names == {f"{i + 1:04}.json" for i in range(len(names))}, "INCOMPLETE_OPERATION")
    records = []
    for name in sorted(names):
        raw = reader.read(evidence / name, 16 * KIB)
        record = decode(raw)
        require(raw == canonical(record), "NON_CANONICAL_EVIDENCE")
        records.append(record)
    times = [corpus.instant(meta["createdAt"]), *(corpus.instant(r["completedAt"]) for r in records)]
    require(times == sorted(times), "RECEIPT_ORDER")
    state = State(meta, reg, index, draft, records, None)
    verify_receipt(records[0], 1, None, "workspace.init", init_outputs(meta), {"registration": identity(reg)})
    if len(records) == 1:
        require(draft_raw == b"{}", "UNPREPARED_DRAFT")
    if len(records) >= 2:
        verify_receipt(
            records[1],
            2,
            identity(records[0]),
            "protocol.prepare",
            {"draft.json": identity(state.blank())},
            {"workspace": meta["workspaceId"]},
        )
    if len(records) >= 3:
        protocol.validate(draft, reg, identity(chain), meta["parentProtocolSha256"])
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
    symbols: set[str] = set()
    for number, record in enumerate(records[3:], 4):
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
    _folder(root / "inputs", symbols)
    return state


def _publish(root: Path, state: State, action: str, folder: str, files: dict[str, bytes], reads: Document) -> Document:
    number = len(state.receipts) + 1
    evidence = root / "evidence"
    pending = evidence / f"{number:04}.pending"
    pending.mkdir()
    # 先预占编号。失败留存 pending，缺少最后的回执不能当作成功。
    target = pending / "payload"
    target.mkdir()
    for name, data in files.items():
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
        target.rename(root / folder)
        # Windows 可能允许目录改名却无法再打开过长的子路径。读回失败则保留未完成编号。
        for name, data in files.items():
            require(Reader().read(root / folder / name, len(data)) == data, "PUBLISH_MISMATCH")
    else:
        require(Reader().read(root / "draft.json") == b"{}", "DRAFT_CONFLICT")
        (target / "draft.json").replace(root / "draft.json")
        target.rmdir()
    (pending / "receipt.json").rename(evidence / f"{number:04}.json")
    pending.rmdir()
    return dict(receiptSha256=record["receiptSha256"], operationNumber=number, files=outputs)


def prepare(root: Path) -> Document:
    with writer(root):
        state = verify(root, locked=True)
        require(len(state.receipts) == 1, "ALREADY_PREPARED")
        return _publish(
            root,
            state,
            "protocol.prepare",
            "",
            {"draft.json": canonical(state.blank())},
            {"workspace": state.meta["workspaceId"]},
        )


def freeze(root: Path) -> Document:
    with writer(root):
        state = verify(root, locked=True)
        require(len(state.receipts) == 2, "ALREADY_FROZEN" if state.protocol_id else "NOT_PREPARED")
        protocol.validate(
            state.draft, state.registration, state.meta["exposureRegisterSha256"], state.meta["parentProtocolSha256"]
        )
        raw = Reader().read(root / "draft.json")
        require(canonical(decode(raw)) == canonical(state.draft), "DRAFT_CHANGED")
        pid = identity(state.draft)
        record = _publish(
            root,
            state,
            "protocol.freeze",
            "frozen/" + pid,
            _freeze_files(state, digest(raw)),
            {"draftSha256": digest(raw)},
        )
        return dict(protocolId=pid, **record)


def slice_corpus(root: Path, symbol: str) -> Document:
    with writer(root):
        state = verify(root, locked=True)
        require(state.protocol_id, "PROTOCOL_NOT_FROZEN")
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
