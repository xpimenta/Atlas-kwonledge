"""Offline preflight, blocked-run diagnostics and trusted-journal recovery."""

import sys
from pathlib import Path

from ..research.cli import _SafeArgumentParser, _fail


def read_input(path, decode):
    cap = 2097152
    with Path(path).open("rb") as stream:
        return decode(stream.read(cap + 1), cap)


def main(argv=None):
    parser = _SafeArgumentParser(prog="python -m contracts.extraction.cli", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("preflight", "run", "recover"):
        command = commands.add_parser(name)
        command.add_argument("--workspace-root", required=True)
        command.add_argument("--assignment", required=True)
        command.add_argument("--originals", required=True)
        if name == "recover":
            command.add_argument("--execution-id", required=True)
            command.add_argument("--test-mode", action="store_true")
    args = parser.parse_args(argv)
    try:
        from jsonschema import ValidationError
        from ..research.persistence import PublicationUnverifiedError
        from .contract import Rejected, decode, encode, validate_assignment
        from .execution import Extraction, recover
        from .verification import load_prompts
    except (ImportError, OSError, RuntimeError, ValueError):
        return _fail("E_SETUP", "Check the packaged schemas and declared dependencies.")

    try:
        assignment = read_input(args.assignment, decode)
        originals = read_input(args.originals, decode)
        validate_assignment(assignment)
        if args.command == "recover":
            batch = recover(args.workspace_root, assignment, originals, args.execution_id, test_mode=args.test_mode)
        else:
            bundle = Path(__file__).resolve().parents[2]
            source = bundle / "agents/a01-explorer/skills/extract-knowledge"
            prompts = load_prompts(bundle if (bundle / "prompts").is_dir() else source)
            runner = Extraction(args.workspace_root, assignment, originals, prompts=prompts)
            if args.command == "preflight":
                runner.preflight()
                result = {"validated_contract_version": assignment["contract_version"], "source_count": len(runner.rows)}
            else:
                batch = runner.run()
        if args.command != "preflight":
            result = {"outcome": batch["outcome"], "artifact_path": batch["context"]["artifact_path"],
                      "verified_publication": True, "accepted_units": len(batch["units"]),
                      "test_mode": batch["context"]["test_mode"],
                      "coverage_gaps": batch["coverage_gaps"], "accounting": batch["accounting"]}
        print(encode(result).decode("utf-8"))
    except PublicationUnverifiedError:
        return _fail("E_PUBLISH_UNVERIFIED", "Reconcile the execution before attempting another publication.")
    except FileExistsError:
        return _fail("E_COLLISION", "The execution destination exists or has a case alias.")
    except Rejected as error:
        return _fail(error.code, "The execution contract rejected this operation.")
    except ValidationError:
        return _fail("E_SCHEMA", "An input or result failed schema or domain validation.")
    except OSError:
        return _fail("E_IO", "Check authorized workspace access and filesystem support.")
    except (ValueError, KeyError, TypeError, RecursionError, RuntimeError):
        return _fail("E_RUNTIME", "The operation could not complete within the extraction contract.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
