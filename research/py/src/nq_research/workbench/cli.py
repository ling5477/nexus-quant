"""工作台仅输出结构化、无原始载荷的本地操作摘要。"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Never

from . import corpus, design, examples, preflight, workspace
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
        ("workspace", ("init", "init-synthetic")),
        ("protocol", ("prepare", "freeze")),
        ("design", ("requirements", "feasibility", "preflight", "verify-preflight")),
        ("disposition", ("record",)),
        ("evidence", ("verify",)),
    ):
        sub = groups.add_parser(group).add_subparsers(required=True)
        for verb in verbs:
            action = group + "." + verb
            p = sub.add_parser(verb)
            p.set_defaults(operation=action)
            if action == "design.preflight":
                p.add_argument("--input", type=Path, required=True)
                p.add_argument("--out", type=Path, required=True)
                continue
            if action == "design.verify-preflight":
                p.add_argument("--file", type=Path, required=True)
                p.add_argument("--expect-sha256", required=True)
                continue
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
                choice = p.add_mutually_exclusive_group(required=True)
                choice.add_argument("--template", choices=("daily-paired",))
                choice.add_argument("--example", choices=examples.CASES)
            elif action == "design.feasibility":
                choice = p.add_mutually_exclusive_group(required=True)
                choice.add_argument("--sample-manifest", type=Path)
                choice.add_argument("--example", choices=examples.CASES)
            elif action == "disposition.record":
                p.add_argument(
                    "--decision",
                    required=True,
                    choices=("CLOSE_SYNTHETIC", "CLOSE_INSUFFICIENT", "CLOSE_NOT_APPLICABLE", "SUBMIT_FOR_REVIEW"),
                )
            elif action == "evidence.verify":
                p.add_argument("--recompute", action="store_true")
            elif action == "corpus.slice":
                p.add_argument("--symbol", required=True, choices=corpus.SYMBOLS)
    return root


def dispatch(args: argparse.Namespace) -> tuple[str, Document, list[str]]:
    if args.operation == "design.preflight":
        result = preflight.run(args.input, args.out)
        return result["status"], result, [preflight.FILENAME]
    if args.operation == "design.verify-preflight":
        return "VERIFIED", preflight.verify(args.file, args.expect_sha256), []
    if args.operation == "corpus.verify":
        return "VERIFIED", corpus.register(args.manifest, args.expect_sha256, args.out), sorted(corpus.OUTPUTS)
    root = args.workspace
    if args.operation == "workspace.init-synthetic":
        info = workspace.initialize_synthetic(root)
        return "INITIALIZED", info, ["workspace.json", "draft.json", "evidence/0001.json"]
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
        state = workspace.verify(root, recompute=args.recompute)
        info = {}
        if state.independent:
            info["sourceKind"] = "SYNTHETIC_ONLY"
        else:
            info.update(
                registrationSha256=state.meta["registrationSha256"],
                exposureRegisterSha256=state.meta["exposureRegisterSha256"],
            )
        if state.protocol_id and "study" in state.draft:
            info.update(
                sourceKind=state.draft["sourceKind"],
                resultHashes={name: identity(value) for name, value in state.results.items()},
                dispositionSha256=identity(state.disposition) if state.disposition else None,
            )
        return (
            "VERIFIED",
            dict(
                workspaceId=state.meta["workspaceId"],
                protocolId=state.protocol_id,
                **info,
                verifiedFiles=sorted(
                    {
                        name
                        for item in state.receipts
                        for name in item["outputs"]
                        if name != "draft.json" or state.protocol_id
                    }
                ),
                draftBound=state.protocol_id is not None,
                verification="SYNTHETIC_RECOMPUTED" if args.recompute else "BYTE_AND_REFERENCE_CLOSURE",
                operations=len(state.receipts),
                evidenceHeadSha256=identity(state.receipts[-1]),
            ),
            [],
        )
    if args.operation == "protocol.prepare":
        status, result = "PREPARED", workspace.prepare(root, args.example)
        if args.example:
            result["sourceKind"] = "SYNTHETIC_ONLY"
    elif args.operation.startswith("design."):
        result = workspace.run_design(
            root,
            args.operation.split(".")[1],
            case=getattr(args, "example", None),
            manifest=getattr(args, "sample_manifest", None),
        )
        status = result["status"]
    elif args.operation == "disposition.record":
        status, result = "RECORDED", workspace.record_disposition(root, args.decision)
    elif args.operation == "protocol.freeze":
        status, result = "FROZEN", workspace.freeze(root)
    else:
        status, result = "SLICED", workspace.slice_corpus(root, args.symbol)
    return status, result, [*result["files"], f"evidence/{result['operationNumber']:04}.json"]


def main(argv: Sequence[str]) -> int:
    op = "workbench"
    standalone = len(argv) >= 2 and argv[0] == "design" and argv[1] in ("preflight", "verify-preflight")
    source = "ASSUMPTION_ONLY" if standalone else "UNKNOWN"
    code = 0
    reason = ""
    result: Document = {}
    outputs: list[str] = []
    try:
        if tuple(argv[:2]) == ("workspace", "init-synthetic"):
            source = "SYNTHETIC_ONLY"
            op = "workspace.init-synthetic"
        options = [token.partition("=")[0] for token in argv if token.startswith("--")]
        options = [key for key in options if key != "--exposure"]
        if len(set(options)) != len(options):
            raise UsageError
        args = parser().parse_args(argv)
        op = args.operation
        status, result, outputs = dispatch(args)
        code = design.CODES.get(status, 0)
    except HelpRequested as help_request:
        status, result = "HELP", {"usage": str(help_request)}
    except UsageError:
        code, status, reason = 2, "CLI_USAGE_ERROR", "CLI_USAGE_ERROR"
    except Invalid as exc:
        source = getattr(exc, "source_kind", source)
        code, status, reason = 1, "FAILED", str(exc)
        if reason == "REPLAY_UNAVAILABLE":
            status = reason
    except FileExistsError:
        code, status, reason = 1, "FAILED", "OUTPUT_EXISTS"
    except OSError:
        code, status, reason = 1, "FAILED", "IO_ERROR"
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError):
        code, status, reason = 1, "FAILED", "INVALID_INPUT"
    if reason:
        print(f"{op}: {reason}", file=sys.stderr)
    if not reason and source == "UNKNOWN":
        source = "OFFLINE_CORPUS"
    print(
        json.dumps(
            dict(
                schemaVersion="workbench-response.v1",
                operation=op,
                status=status,
                reasonCodes=[reason] if reason else result.get("reasonCodes", []),
                sourceKind=result.get("sourceKind", source),
                hashes={k: v for k, v in result.items() if k.endswith(("Id", "Sha256")) and v},
                outputs=outputs,
                result=result,
            ),
            sort_keys=True,
            ensure_ascii=not standalone or sys.stdout.encoding != "utf-8",
            allow_nan=False,
        )
    )
    return code
