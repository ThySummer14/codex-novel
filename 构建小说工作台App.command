#!/bin/zsh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
WORKSPACE="${1:-$(cd "$ROOT/.." && pwd)}"
APP="$ROOT/Codex 小说工作台.app"
BUILD="$ROOT/.build/v4"
CONTENTS="$APP/Contents"
MACOS="$CONTENTS/MacOS"
RESOURCES="$CONTENTS/Resources"
PYTHON="$(command -v python3)"

rm -rf "$BUILD" "$APP"
mkdir -p "$BUILD" "$MACOS" "$RESOURCES"

xcrun swiftc \
  -swift-version 5 \
  -parse-as-library \
  -O \
  -framework AppKit \
  -framework WebKit \
  "$ROOT/desktop/CodexNovelApp.swift" \
  -o "$MACOS/CodexNovel"

cp "$ROOT/desktop/Info.plist" "$CONTENTS/Info.plist"
/usr/libexec/PlistBuddy -c "Set :DefaultWorkspace $WORKSPACE" "$CONTENTS/Info.plist"
/usr/libexec/PlistBuddy -c "Set :PythonExecutable $PYTHON" "$CONTENTS/Info.plist"
ditto --norsrc "$ROOT/skills/novel-workflow" "$RESOURCES/novel-workflow"

codesign --force --deep --sign - "$APP" >/dev/null
echo "已构建：$APP"
open "$APP"
