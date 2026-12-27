#!/bin/sh
# Replace the complete runtime so libraries from different releases cannot mix.
set -eu
cd "$(dirname "$0")/.."
version=0.40.26
archive_sha=9398294c675959cbe0e01aa87682dc01efd36a38d307eaa7ce1ba4bae040ab3c
binary_sha=eb6748dab8cc8ce7500ab0be0b7004b0b57fe888d8733087650ab5c928d9efe5
target=.runtime/ollama
if [ -x "$target/ollama" ] && echo "$binary_sha  $target/ollama" | shasum -a 256 -c - >/dev/null 2>&1; then
  exit 0
fi

mkdir -p .runtime
stage=$(mktemp -d .runtime/install-ollama.XXXXXXXX)
cleanup() {
  if [ -d "$stage/previous" ] && [ ! -e "$target" ]; then
    mv "$stage/previous" "$target" || return 1
  fi
  rm -rf "$stage"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
curl -fsSL "https://github.com/ollama/ollama/releases/download/v$version/ollama-darwin.tgz" -o "$stage/archive.tgz"
echo "$archive_sha  $stage/archive.tgz" | shasum -a 256 -c -
mkdir "$stage/new"
tar xzf "$stage/archive.tgz" -C "$stage/new"
echo "$binary_sha  $stage/new/ollama" | shasum -a 256 -c -
test -x "$stage/new/ollama"
if [ -d "$target" ]; then mv "$target" "$stage/previous"; fi
mv "$stage/new" "$target"
