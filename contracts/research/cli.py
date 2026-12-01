"""Offline command interface for discover-sources."""

import argparse
import json
import sys
from pathlib import Path


class _SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "E_USAGE: Invalid command or arguments. See --help.\n")


class _InputError(Exception):
    """JSON loading failure described without the input or its filename."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _InputError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _invalid_constant(_):
    raise _InputError("JSON must contain finite values")


def _read(path, field):
    try:
        try:
            content = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        except UnicodeError:
            raise _InputError("Use UTF-8 encoded JSON") from None
        except (OSError, ValueError):
            raise _InputError("Cannot read input. Check that it exists and is readable") from None
        try:
            return json.loads(content, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
        except (ValueError, RecursionError):
            raise _InputError("Use well-formed JSON within supported size and nesting limits") from None
    except _InputError as error:
        raise _InputError(f"{field}: {error}") from None


def _fail(code, description):
    print(f"{code}: {description}", file=sys.stderr)
    return 1


def main(argv=None):
    parser = _SafeArgumentParser(prog="python -m contracts.research.cli", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("begin").add_argument("assignment")
    commands.add_parser("utc-now")
    commands.add_parser("identify").add_argument("input", help='JSON string containing the verified URL')
    check = commands.add_parser("validate-catalog")
    check.add_argument("catalog")
    check.add_argument("--assignment")
    publish = commands.add_parser("publish")
    publish.add_argument("--workspace-root", required=True)
    publish.add_argument("--run", required=True)
    publish.add_argument("--assignment", required=True)
    publish.add_argument("evidence")
    args = parser.parse_args(argv)
    if list(vars(args).values()).count("-") > 1:
        parser.exit(2, "E_USAGE: Use stdin for at most one JSON input.\n")

    try:
        from jsonschema import SchemaError, ValidationError
    except ImportError:
        return _fail("E_SETUP", "Research utilities unavailable. Check dependencies.")

    try:
        from .execution import begin, build_catalog, utc_now, validate_for_publication
        from .persistence import PublicationUnverifiedError, persist_catalog
        from .validation import (
            ContractViolation, effective_preferences, normalize_url, source_id, validate_catalog,
        )
    except (ImportError, KeyError, OSError, RuntimeError, SchemaError, ValueError):
        return _fail("E_SETUP", "Research utilities unavailable. Check schemas and dependencies.")

    try:
        if args.command == "utc-now":
            result = utc_now()
        elif args.command == "identify":
            url = _read(args.input, "input")
            if not isinstance(url, str):
                raise ContractViolation("Supply the verified URL as a JSON string")
            result = {"normalized_url": normalize_url(url), "source_id": source_id(url)}
        elif args.command == "begin":
            run = begin(_read(args.assignment, "assignment"))
            result = {"run": run, "effective_preferences": effective_preferences(run["assignment"])}
        elif args.command == "validate-catalog":
            catalog = _read(args.catalog, "catalog")
            if args.assignment is None:
                validate_catalog(catalog)
            else:
                validate_for_publication(catalog, _read(args.assignment, "assignment"))
            result = {"validated_schema_version": catalog["schema_version"]}
        else:
            run = _read(args.run, "run")
            catalog = build_catalog(run, _read(args.evidence, "evidence"))
            path = persist_catalog(args.workspace_root, catalog, _read(args.assignment, "assignment"))
            result = {"artifact_path": path, "verified": True, "source_count": len(catalog["sources"])}
        print(json.dumps(result, ensure_ascii=False))
    except _InputError as error:
        return _fail("E_INPUT", str(error))
    except ContractViolation as error:
        return _fail("E_VALIDATION", f"{error.json_path}: {error.message}")
    except ValidationError as error:
        # The bundled schemas validate named properties and array entries.
        # The schema keyword and path are safe, but the message may quote input.
        return _fail("E_SCHEMA", f"{error.json_path}: failed the {error.validator} rule")
    except PublicationUnverifiedError:
        return _fail("E_PUBLISH_UNVERIFIED", "The destination may exist. Inspect it before retrying.")
    except FileExistsError:
        return _fail("E_COLLISION", "The artifact destination already exists or aliases an existing path.")
    except OSError:
        return _fail("E_IO", "File operation failed. Check workspace access, filesystem support and available space.")
    except (ImportError, RuntimeError):
        return _fail("E_RUNTIME", "Operation could not complete. Check dependencies and safe filesystem support.")
    except (ValueError, KeyError, OverflowError):
        return _fail("E_VALUE", "Operation rejected input. Check the document and command parameters.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
