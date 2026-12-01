#!/bin/sh
set -eu

case "${1-}" in
    /*) ;;
    *) printf 'Usage: %s /absolute/path/to/new-bundle\n' "$0" >&2; exit 2 ;;
esac
stage=$1
manifest=$stage.sha256
if [ "$#" -ne 1 ] || [ "${stage%/}" != "$stage" ]; then
    printf 'Supply one absolute bundle path without a trailing slash.\n' >&2
    exit 2
fi
if [ -e "$stage" ] || [ -L "$stage" ] || [ -e "$manifest" ] || [ -L "$manifest" ]; then
    printf 'The bundle and its manifest must have new paths.\n' >&2
    exit 1
fi

repo=$(CDPATH='' cd "$(dirname "$0")/.." && pwd)
cd "$repo"
umask 077
mkdir "$stage"
mkdir -p "$stage/contracts/research"

# This allowlist is also the manifest inventory.
set -- SKILL.md EXECUTION.md \
    contracts/research/README.md \
    contracts/research/cli.py contracts/research/execution.py \
    contracts/research/persistence.py contracts/research/validation.py \
    contracts/research/research-assignment-1.1.0.schema.json \
    contracts/research/source-catalog-1.0.0-read-profile.schema.json \
    contracts/research/source-catalog-1.1.0.schema.json \
    requirements.txt requirements-macos-arm64-py39.lock

for path do
    case "$path" in
        SKILL.md|EXECUTION.md) source=agents/a01-explorer/skills/discover-sources/$path ;;
        requirements*) source=tests/contracts/$path ;;
        *) source=$path ;;
    esac
    if [ ! -f "$source" ] || [ -L "$source" ]; then
        printf 'Expected a regular source file at %s\n' "$source" >&2
        exit 1
    fi
    cat "$source" > "$stage/$path"
done

cd "$stage"
set -C
shasum -a 256 "$@" > "$manifest"
shasum -a 256 -c "$manifest"
