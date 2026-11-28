#!/usr/bin/env bash
# 启动主应用（FastAPI + 已构建的 React 前端，同一个 8000 端口）。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -d ".venv" ]; then
  echo "✗ 未找到 .venv，请先运行：bash scripts/setup_mac.sh"; exit 1
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# 若前端尚未构建，给出提示（仍可运行，会回退到旧模板）
if [ ! -f frontend/dist/index.html ]; then
  echo "⚠ 未发现 frontend/dist，建议先：(cd frontend && npm run build)"
fi

exec uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
