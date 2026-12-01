#!/bin/sh
set -eu

case "${1-}" in
    /*) ;;
    *) printf 'Usage: %s /absolute/path/to/new-bundle [staging]\n' "$0" >&2; exit 2 ;;
esac
stage=$1
manifest=$stage.sha256
mode=${2-canonical}
if [ "$#" -gt 2 ] || [ "${stage%/}" != "$stage" ]; then
    exit 2
fi
case "$mode" in canonical|staging) ;; *) exit 2 ;; esac
if [ -e "$stage" ] || [ -L "$stage" ] || [ -e "$manifest" ] || [ -L "$manifest" ]; then
    printf 'The bundle and its manifest must have new paths.\n' >&2
    exit 1
fi

repo=$(CDPATH='' cd "$(dirname "$0")/.." && pwd)
cd "$repo"
umask 077
mkdir "$stage"
mkdir -p "$stage/contracts/research" "$stage/contracts/extraction" "$stage/prompts"

set -- SKILL.md EXECUTION.md \
    prompts/extract-content-0.1.0.md prompts/verify-extraction-fidelity-0.1.0.md \
    prompts/flag-potential-conflicts-0.1.0.md \
    contracts/extraction/README.md \
    contracts/extraction/cli.py contracts/extraction/execution.py contracts/extraction/contract.py \
    contracts/extraction/acquisition.py contracts/extraction/storage.py contracts/extraction/batch.py \
    contracts/extraction/verification.py \
    contracts/extraction/extraction-types-0.1.0.schema.json \
    contracts/extraction/extraction-assignment-0.1.0.schema.json \
    contracts/extraction/extraction-batch-0.1.0.schema.json \
    contracts/extraction/extraction-operations-0.1.0.schema.json \
    contracts/research/cli.py contracts/research/execution.py \
    contracts/research/persistence.py contracts/research/validation.py \
    contracts/research/research-assignment-1.1.0.schema.json \
    contracts/research/source-catalog-1.0.0-read-profile.schema.json \
    contracts/research/source-catalog-1.1.0.schema.json \
    requirements.txt requirements-macos-arm64-py39.lock

for path do
    case "$path" in
        SKILL.md|EXECUTION.md|prompts/*) source=agents/a01-explorer/skills/extract-knowledge/$path ;;
        requirements*) source=tests/contracts/$path ;;
        *) source=$path ;;
    esac
    if [ ! -f "$source" ] || [ -L "$source" ]; then
        printf 'Expected a regular source file at %s\n' "$source" >&2
        exit 1
    fi
    if [ "$path" = SKILL.md ] && [ "$mode" = staging ]; then
        sed 's/^name: extract-knowledge$/name: extract-knowledge-staging/' "$source" > "$stage/$path"
    else
        cat "$source" > "$stage/$path"
    fi
done

cd "$stage"
set -C
shasum -a 256 "$@" > "$manifest"
shasum -a 256 -c "$manifest"
