"""工作台仅输出结构化、无原始载荷的本地操作摘要。"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Never

from . import corpus, workspace
from .evidence import Document, Invalid, identity


class UsageError(Exception):
    pass


class HelpRequested(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> Never:
        # argparse 的原始消息可能回显用户提供的路径和额外参数。
        raise UsageError

    def print_help(self, file: Any = None) -> None:
        raise HelpRequested(self.format_help())


def parser() -> Parser:
    root = Parser(prog="nq-research workbench")
    groups = root.add_subparsers(required=True)
    for group, verbs in (
        ("corpus", ("verify", "slice")),
        ("workspace", ("init",)),
        ("protocol", ("prepare", "freeze")),
        ("evidence", ("verify",)),
    ):
        sub = groups.add_parser(group).add_subparsers(required=True)
        for verb in verbs:
            action = group + "." + verb
            p = sub.add_parser(verb)
            p.set_defaults(operation=action)
            if action == "corpus.verify":
                p.add_argument("--manifest", type=Path, required=True)
                p.add_argument("--expect-sha256", required=True)
                p.add_argument("--out", type=Path, required=True)
                continue
            p.add_argument("--workspace", type=Path, required=True)
            if action == "workspace.init":
                p.add_argument("--registration", type=Path, required=True)
                p.add_argument("--exposure", type=Path, required=True, action="append")
                p.add_argument("--parent-protocol", type=Path)
            elif action == "protocol.prepare":
                p.add_argument("--template", required=True, choices=("daily-paired",))
            elif action == "corpus.slice":
                p.add_argument("--symbol", required=True, choices=corpus.SYMBOLS)
    return root


def dispatch(args: argparse.Namespace) -> tuple[str, Document, list[str]]:
    if args.operation == "corpus.verify":
        return "VERIFIED", corpus.register(args.manifest, args.expect_sha256, args.out), sorted(corpus.OUTPUTS)
    root = args.workspace
    if args.operation == "workspace.init":
        info = workspace.initialize(root, args.registration, args.exposure, args.parent_protocol)
        return (
            "INITIALIZED",
            info,
            [
                "workspace.json",
                "draft.json",
                "exposure/register.json",
                "exposure/archive.json",
                "exposure/extension.json",
                "evidence/0001.json",
                *(["evidence/parent-protocol.json"] if args.parent_protocol else []),
            ],
        )
    if args.operation == "evidence.verify":
        state = workspace.verify(root)
        return (
            "VERIFIED",
            dict(
                workspaceId=state.meta["workspaceId"],
                protocolId=state.protocol_id,
                registrationSha256=state.meta["registrationSha256"],
                exposureRegisterSha256=state.meta["exposureRegisterSha256"],
                verifiedFiles=sorted(
                    {
                        name
                        for item in state.receipts
                        for name in item["outputs"]
                        if name != "draft.json" or state.protocol_id
                    }
                ),
                draftBound=state.protocol_id is not None,
                verification="BYTE_AND_REFERENCE_CLOSURE",
                operations=len(state.receipts),
                evidenceHeadSha256=identity(state.receipts[-1]),
            ),
            [],
        )
    if args.operation == "protocol.prepare":
        status, result = "PREPARED", workspace.prepare(root)
    elif args.operation == "protocol.freeze":
        status, result = "FROZEN", workspace.freeze(root)
    else:
        status, result = "SLICED", workspace.slice_corpus(root, args.symbol)
    return status, result, [*result["files"], f"evidence/{result['operationNumber']:04}.json"]


def main(argv: Sequence[str]) -> int:
    op = "workbench"
    code = 0
    reason = ""
    result: Document = {}
    outputs: list[str] = []
    try:
        args = parser().parse_args(argv)
        op = args.operation
        status, result, outputs = dispatch(args)
    except HelpRequested as help_request:
        status, result = "HELP", {"usage": str(help_request)}
    except UsageError:
        code, status, reason = 2, "CLI_USAGE_ERROR", "CLI_USAGE_ERROR"
    except Invalid as exc:
        code, status, reason = 1, "FAILED", str(exc)
    except FileExistsError:
        code, status, reason = 1, "FAILED", "OUTPUT_EXISTS"
    except OSError:
        code, status, reason = 1, "FAILED", "IO_ERROR"
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError):
        code, status, reason = 1, "FAILED", "INVALID_INPUT"
    if reason:
        print(f"{op}: {reason}", file=sys.stderr)
    print(
        json.dumps(
            dict(
                schemaVersion="workbench-response.v1",
                operation=op,
                status=status,
                reasonCodes=[reason] if reason else [],
                sourceKind="OFFLINE_CORPUS",
                hashes={k: v for k, v in result.items() if k.endswith(("Id", "Sha256")) and v},
                outputs=outputs,
                result=result,
            ),
            sort_keys=True,
            allow_nan=False,
        )
    )
    return code
