#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -s)" = Darwin ] || exit 0
source_file=scripts/detect_dogs.swift
helper=.runtime/detect-dogs
if [ -x "$helper" ] && [ "$helper" -nt "$source_file" ]; then exit 0; fi
mkdir -p .runtime
if /usr/bin/xcode-select -p >/dev/null 2>&1 &&
    /usr/bin/xcrun swiftc -module-cache-path .runtime/swift-cache "$source_file" -o "$helper.$$"; then
    mv "$helper.$$" "$helper"
else
    echo 'Dog detection unavailable. Install the Xcode Command Line Tools and restart. Breed guesses will stay hidden.' >&2
fi
