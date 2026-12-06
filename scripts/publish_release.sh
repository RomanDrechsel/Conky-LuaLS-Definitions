#!/usr/bin/env bash

set -euo pipefail

# Resolve the project root.
projectRoot="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$projectRoot"

file="definitions/cairo.lua"
archive="cairo-luals-definitions.zip"

# Validate required environment variables.
: "${GH_REPO:?Repository is not configured}"
: "${GITHUB_SHA:?Commit SHA is not configured}"

# Validate generated definitions.
if [[ ! -s "$file" ]]; then
    echo "::error::Definition file missing or empty: $file"
    exit 1
fi

if ! grep -q -- '^---@meta' "$file"; then
    echo "::error::Invalid LuaLS metadata header: $file"
    exit 1
fi

# Calculate the current checksum.
currentHash=$(sha256sum "$file" | cut -d ' ' -f1)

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
    gh release download \
        --pattern "cairo.lua" \
        --dir "$tempDir"

    previousHash=$(sha256sum \
        "$tempDir/cairo.lua" | cut -d ' ' -f1)

    if [ "$currentHash" = "$previousHash" ]; then
        echo "Definitions unchanged. Skipping release."
        exit 0
    fi
fi

# Create the release archive.
zip -j "$tempDir/$archive" "$file"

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
    "$file" \
    "$tempDir/$archive" \
    "$tempDir/$archive.sha256" \
    --target "$GITHUB_SHA" \
    --title "Cairo Definitions $(date -u +%Y-%m-%d)" \
    --notes "Automatically generated Cairo type definitions for LuaLS." \
    --latest

echo "Release published successfully."
