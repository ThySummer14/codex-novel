#!/bin/zsh
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
WORKSPACE="${1:-$(cd "$ROOT/.." && pwd)}"
PORT="${CODEX_NOVEL_PORT:-8765}"
URL="http://127.0.0.1:${PORT}/"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  open "$URL"
  echo "小说工作台已经在运行：$URL"
  exit 0
fi

(sleep 1; open "$URL") &
echo "正在打开 Codex 小说工作台：$URL"
echo "工作区：$WORKSPACE"
echo "关闭此终端窗口即可停止工作台。"
exec python3 "$ROOT/skills/novel-workflow/scripts/novel_project.py" serve "$WORKSPACE" --port "$PORT"
