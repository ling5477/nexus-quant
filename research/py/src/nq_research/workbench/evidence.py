"""有界文件读写、规范身份和顺序回执。外部文件名与原始内容不进入错误信息。"""

from __future__ import annotations

import ctypes
import errno
import hashlib
import sys
import json
import os
import platform
import re
import stat
import tempfile
import tomllib
from importlib.metadata import version
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy

from nq_research.dataset.frozen import compact

Document = dict[str, Any]
KIB = 1024
MIB = 1024 * KIB
DOCUMENT = 2 * MIB
CSV_LIMIT = 8 * MIB
TOTAL = 64 * MIB


class Invalid(ValueError):
    """仅使用受控错误码跨越 CLI 边界。"""

    source_kind: str


def require(ok: object, code: str = "INVALID_INPUT") -> None:
    if not ok:
        raise Invalid(code)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: object) -> bytes:
    return compact(value, sort=True).encode("utf-8")


def identity(value: object) -> str:
    return digest(canonical(value))


def implementation_id() -> str:
    # 指纹只绑定计算与验真代码，不混入本机路径和运行时间。
    root = Path(__file__).parent
    names = ("design", "dependence", "samples", "examples", "protocol", "workspace", "evidence", "cli", "corpus", "synthetic")
    hashes = {name: digest(Reader().read(root / (name + ".py"))) for name in names}
    hashes["dataset/frozen"] = digest(Reader().read(root.parent / "dataset/frozen.py"))
    hashes["factors/numeric"] = digest(Reader().read(root.parent / "factors/numeric.py"))
    return identity(hashes)


def runtime() -> Document:
    return dict(python=platform.python_version(), numpy=numpy.__version__)


def package_version() -> str:
    # 可编辑安装的元数据可能滞后，源码运行用同项目声明；安装包使用分发元数据。
    src = Path(__file__).parents[2]
    if src.name == "src" and (src.parent / "pyproject.toml").is_file():
        return str(tomllib.loads(Reader().read(src.parent / "pyproject.toml").decode())["project"]["version"])
    return version("nexus-quant-research")


def check_hash(value: object) -> None:
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "INVALID_DIGEST")


def now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _unique(pairs: list[tuple[str, Any]]) -> Document:
    result: Document = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _integer(text: str) -> int:
    require(len(text) <= 64, "LIMIT_EXCEEDED")
    return int(text)


def _reject_number(text: str) -> None:
    raise Invalid("INVALID_NUMBER")


def decode(raw: bytes, *, page: bool = False) -> Any:
    # 在解析前约束嵌套与原始行长度，避免递归过深或超长空白绕过字段上限。
    quoted = escaped = False
    depth = start = 0
    for i, byte in enumerate(raw):
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte in (91, 123):
            depth += 1
            require(depth <= 16, "LIMIT_EXCEEDED")
            if page and depth == 3:
                start = i
        elif byte in (93, 125):
            if page and depth == 3:
                require(i - start + 1 <= 2 * KIB, "LIMIT_EXCEEDED")
            depth -= 1
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique,
        parse_int=_integer,
        parse_float=_reject_number,
        parse_constant=_reject_number,
    )


def checked(path: Path, *, directory: bool = False) -> Path:
    """逐级 lstat。先拒绝重解析点，再向下访问；不通过 resolve 跟随链接。"""
    require(not str(path).startswith(("//", "\\\\")) and ".." not in path.parts, "UNSAFE_PATH")
    path = path.absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        require(":" not in part and part.rstrip(" .") == part, "UNSAFE_PATH")
        current /= part
        info = current.lstat()
        require(
            not stat.S_ISLNK(info.st_mode)
            and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "UNSAFE_PATH",
        )
        if current != path or directory:
            require(stat.S_ISDIR(info.st_mode), "UNSAFE_PATH")
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "UNSAFE_PATH")
    if os.name == "nt":
        # 此时已逐级排除重解析点，再拒绝 Windows 的短文件名和大小写别名。
        require(str(path.resolve(strict=True))[2:] == str(path)[2:], "PATH_ALIAS")
    return path


def members(root: Path, maximum: int) -> set[str]:
    checked(root, directory=True)
    names: set[str] = set()
    folded: set[str] = set()
    with os.scandir(root) as it:
        for entry in it:
            require(len(names) < maximum, "LIMIT_EXCEEDED")
            require(entry.name.casefold() not in folded, "PATH_ALIAS")
            names.add(entry.name)
            folded.add(entry.name.casefold())
    return names


def regular_size(path: Path, limit: int) -> int:
    size = checked(path).stat().st_size
    require(0 <= size <= limit, "LIMIT_EXCEEDED")
    return size


class Reader:
    """单次操作的共享字节预算，流式 CSV 在打开前预留全部输入。"""

    def __init__(self) -> None:
        self.remaining = TOTAL

    def reserve(self, path: Path, limit: int) -> int:
        size = regular_size(path, min(self.remaining, limit))
        self.remaining -= size
        return size

    def read(self, path: Path, limit: int = DOCUMENT, expected: str | None = None) -> bytes:
        size = self.reserve(path, limit)
        with path.open("rb") as stream:
            data = stream.read(size + 1)
        require(len(data) == size, "SIZE_CHANGED")
        require(not data.startswith((b"PK\x03\x04", b"\x1f\x8b", b"BZh", b"\xfd7zXZ", b"7z\xbc\xaf")), "COMPRESSED")
        if expected is not None:
            require(digest(data) == expected, "IDENTITY_MISMATCH")
        return data


def document(path: Path) -> Document:
    data = decode(Reader().read(path))
    require(isinstance(data, dict))
    return data


def put(path: Path, data: bytes) -> None:
    require(len(data) <= (CSV_LIMIT if path.suffix == ".csv" else DOCUMENT), "LIMIT_EXCEEDED")
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(Reader().read(path, len(data)) == data, "WRITE_MISMATCH")


def write_doc(path: Path, value: object) -> None:
    put(path, canonical(value))


def local_path(path: Path) -> None:
    require(not path.drive or path.is_absolute(), "UNSAFE_PATH")
    if sys.platform == "win32":
        require(not path.absolute().drive.startswith("\\"), "UNSAFE_PATH")
        is_reserved = getattr(os.path, "isreserved", None)
        require(not (is_reserved(path) if is_reserved else path.is_reserved()), "UNSAFE_PATH")
        # 映射盘即使看起来有本机盘符，也不能作为离线输入或输出。
        require(ctypes.windll.kernel32.GetDriveTypeW(path.absolute().anchor) in (2, 3, 6), "UNSAFE_PATH")


def rename_exclusive(stage: Path, output: Path, *, platform_name: str = sys.platform) -> None:
    # Windows 的普通改名已拒绝替换。Linux 普通改名能覆盖空目录，必须由内核同时检查并发布。
    if platform_name == "win32":
        stage.rename(output)
        return
    require(platform_name == "linux", "ATOMIC_PUBLISH_UNAVAILABLE")
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise Invalid("ATOMIC_PUBLISH_UNAVAILABLE")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    at_fdcwd, rename_noreplace = -100, 1
    if rename(at_fdcwd, os.fsencode(stage), at_fdcwd, os.fsencode(output), rename_noreplace) != 0:
        error = ctypes.get_errno()
        if error in (errno.ENOSYS, errno.EOPNOTSUPP, errno.EINVAL):
            raise Invalid("ATOMIC_PUBLISH_UNAVAILABLE")
        raise OSError(error, os.strerror(error))


def publish_exclusive(stage: Path, output: Path) -> None:
    try:
        rename_exclusive(stage, output)
    except OSError as exc:
        if exc.errno in (errno.EEXIST, errno.ENOTEMPTY):
            raise Invalid("OUTPUT_EXISTS") from exc
        raise


@contextmanager
def fresh_directory(output: Path) -> Iterator[Path]:
    """同卷暂存，发布前出现错误不会把半成品暴露为注册或工作空间。"""
    checked(output.parent, directory=True)
    require(output.name.rstrip(" .") == output.name and ":" not in output.name, "UNSAFE_PATH")
    require(not os.path.lexists(output), "OUTPUT_EXISTS")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".nq-stage-") as temp:
        stage = Path(temp) / "ready"
        stage.mkdir()
        yield stage
        require(not os.path.lexists(output), "OUTPUT_EXISTS")
        publish_exclusive(stage, output)


def receipt(number: int, action: str, previous: str | None, files: dict[str, str], reads: Document) -> Document:
    body = dict(
        schemaVersion="research-evidence.v1",
        runtime=runtime(),
        number=number,
        operation=action,
        previousSha256=previous,
        completedAt=now(),
        status="COMPLETE",
        reads=reads,
        outputs=files,
    )
    return {**body, "receiptSha256": identity(body)}


def verify_receipt(
    record: Document, number: int, previous: str | None, action: str, outputs: dict[str, str], reads: Document
) -> None:
    stamp = record["completedAt"]
    require(stamp.endswith("Z") and datetime.fromisoformat(stamp).utcoffset() == UTC.utcoffset(None))
    runtime = record["runtime"]
    require(
        set(runtime) == {"python", "numpy"}
        and runtime["numpy"] == "2.3.5"
        and re.fullmatch(r"3\.(?:1[1-9]|[2-9]\d)\.\d+", runtime["python"]),
        "RUNTIME_MISMATCH",
    )
    body = dict(
        schemaVersion="research-evidence.v1",
        runtime=runtime,
        number=number,
        operation=action,
        previousSha256=previous,
        completedAt=stamp,
        status="COMPLETE",
        reads=reads,
        outputs=outputs,
    )
    require(canonical(record) == canonical({**body, "receiptSha256": identity(body)}), "RECEIPT_MISMATCH")


REGISTERED = "research-workspace.v1"
SYNTHETIC = "research-synthetic-workspace.v1"


def workspace_meta(root: Path) -> Document:
    local_path(root)
    checked(root, directory=True)
    raw = Reader().read(root / "workspace.json")
    meta = decode(raw)
    require(isinstance(meta, dict) and raw == canonical(meta), "NON_CANONICAL_EVIDENCE")
    require(meta.get("schemaVersion") in (REGISTERED, SYNTHETIC), "WORKSPACE_REQUIRED")
    return meta


@contextmanager
def writer(root: Path) -> Iterator[Document]:
    # 加锁前限定来源，锁内再次核对整个实例，禁止并发换成另一类工作区。
    meta = workspace_meta(root)
    require(not members(root / "dispositions", 1), "WORKSPACE_CLOSED")
    lock = root / ".writer"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise Invalid("WORKSPACE_BUSY") from exc
    try:
        yield meta
    finally:
        lock.rmdir()
