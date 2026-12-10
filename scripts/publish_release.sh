#!/usr/bin/env bash

set -euo pipefail

# Resolve the project root.
projectRoot="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$projectRoot"

files=("definitions/cairo.d.lua" "definitions/conky.d.lua")
archive="cairo-luals-definitions.zip"

# Validate required environment variables.
: "${GH_REPO:?Repository is not configured}"
: "${GITHUB_SHA:?Commit SHA is not configured}"

# Validate generated definitions and compare their contents, not ZIP timestamps.
for file in "${files[@]}"; do
    if [[ ! -s "$file" ]] || ! grep -q -- '^---@meta' "$file"; then
        echo "::error::Missing or invalid metadata: $file"
        exit 1
    fi
done

# Create a temporary working directory.
tempDir=$(mktemp -d)
trap 'rm -rf "$tempDir"' EXIT

# Check whether a previous stable release exists.
releaseCount=$(gh api \
    "repos/$GH_REPO/releases" \
    --paginate \
    --jq '.[] | select(.draft == false and .prerelease == false) | .id' \
    | wc -l)

if [ "$releaseCount" -gt 0 ]; then
    # Older releases only contain cairo.d.lua. Publish once to add conky.lua.
    assets=$(gh release view --json assets --jq '.assets[].name')
    if grep -Fxq 'cairo.d.lua' <<< "$assets" && grep -Fxq 'conky.d.lua' <<< "$assets"; then
        gh release download --pattern 'cairo.d.lua' --pattern 'conky.d.lua' --dir "$tempDir"
        if cmp -s "${files[0]}" "$tempDir/cairo.d.lua" && cmp -s "${files[1]}" "$tempDir/conky.d.lua"; then
            echo "Definitions unchanged. Skipping release."
            exit 0
        fi
    fi
fi

# Retain the existing archive name for compatibility.
zip -j "$tempDir/$archive" "${files[@]}"

# Generate checksums.
(
    cd "$tempDir"
    sha256sum "$archive" > "$archive.sha256"
)

# Create a unique release tag.
releaseDate=$(date -u +%Y.%m.%d)
releaseId="${GITHUB_RUN_ID:-$(date +%s)}"
releaseAttempt="${GITHUB_RUN_ATTEMPT:-1}"

tag="definitions-${releaseDate}-${releaseId}-${releaseAttempt}"

# Publish the release.
gh release create "$tag" \
    "${files[@]}" \
    "$tempDir/$archive" \
    "$tempDir/$archive.sha256" \
    --target "$GITHUB_SHA" \
    --title "Conky and Cairo Definitions $(date -u +%Y-%m-%d)" \
    --notes "Automatically generated Conky core and Cairo type definitions for LuaLS." \
    --latest

echo "Release published successfully."
