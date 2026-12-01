"""Offline command interface for discover-sources."""

import argparse
import json
import sys
from pathlib import Path


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("JSON must contain finite values")


def _read(path):
    return json.loads(sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=_unique_object, parse_constant=_invalid_constant)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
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
        parser.error("Use stdin for at most one JSON input")

    try:
        from jsonschema import SchemaError, ValidationError
    except ImportError as error:
        print(f"Research utilities unavailable: {error}. Check dependencies.", file=sys.stderr)
        return 1

    try:
        from .execution import begin, build_catalog, utc_now, validate_for_publication
        from .persistence import persist_catalog
        from .validation import effective_preferences, normalize_url, source_id, validate_catalog
    except (ImportError, KeyError, OSError, RuntimeError, SchemaError, ValueError) as error:
        print(f"Research utilities unavailable: {error}. Check schemas and dependencies.", file=sys.stderr)
        return 1

    try:
        if args.command == "utc-now":
            result = utc_now()
        elif args.command == "identify":
            url = _read(args.input)
            if not isinstance(url, str):
                raise ValueError("Supply the verified URL as a JSON string")
            result = {"normalized_url": normalize_url(url), "source_id": source_id(url)}
        elif args.command == "begin":
            run = begin(_read(args.assignment))
            result = {"run": run, "effective_preferences": effective_preferences(run["assignment"])}
        elif args.command == "validate-catalog":
            catalog = _read(args.catalog)
            if args.assignment is None:
                validate_catalog(catalog)
            else:
                validate_for_publication(catalog, _read(args.assignment))
            result = {"validated_schema_version": catalog["schema_version"]}
        else:
            run = _read(args.run)
            catalog = build_catalog(run, _read(args.evidence))
            path = persist_catalog(args.workspace_root, catalog, _read(args.assignment))
            result = {"artifact_path": path, "verified": True, "source_count": len(catalog["sources"])}
    except ValidationError as error:
        print(f"Invalid document at {error.json_path}: {error.message}", file=sys.stderr)
        return 1
    except (ImportError, OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"Research operation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
