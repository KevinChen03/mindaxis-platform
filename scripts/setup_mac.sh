#!/usr/bin/env bash
# 一键在 macOS 上准备运行环境。用法：
#   cd <项目根目录>
#   bash scripts/setup_mac.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
echo "▶ 项目根目录: $ROOT"

# ---------- 1. 检查 Python（需 >= 3.10，建议 3.12） ----------
PY=""
for cand in python3.12 python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then
  echo "✗ 未找到 python3。请先安装 Python 3.12：  brew install python@3.12"; exit 1
fi
PYV="$($PY -c 'import sys;print("%d.%d"%sys.version_info[:2])')"
echo "▶ 使用 Python: $PY ($PYV)"
$PY -c 'import sys; raise SystemExit(0 if sys.version_info[:2] >= (3,10) else 1)' \
  || { echo "✗ 需要 Python 3.10+（代码用到 X | None 语法）。当前 $PYV"; exit 1; }

# ---------- 2. 检查 Node / npm ----------
command -v node >/dev/null 2>&1 || { echo "✗ 未找到 node。请安装：  brew install node"; exit 1; }
command -v npm  >/dev/null 2>&1 || { echo "✗ 未找到 npm。"; exit 1; }
echo "▶ Node: $(node --version) / npm: $(npm --version)"

# ---------- 3. 创建虚拟环境并装依赖 ----------
if [ ! -d ".venv" ]; then
  echo "▶ 创建虚拟环境 .venv"
  $PY -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
if [ -f requirements-lock.txt ]; then
  echo "▶ 安装锁定版本依赖 (requirements-lock.txt)"
  pip install -r requirements-lock.txt
else
  echo "▶ 安装依赖 (requirements.txt)"
  pip install -r requirements.txt
fi

# ---------- 4. 准备 .env ----------
if [ ! -f src/.env ]; then
  cp src/.env.example src/.env
  echo "⚠ 已生成 src/.env（占位）。请填入 DASHSCOPE_API_KEY 等密钥后再启用 AI 功能。"
else
  echo "▶ 已存在 src/.env，跳过。"
fi

# ---------- 5. 构建前端 ----------
echo "▶ 安装并构建前端"
( cd frontend && { [ -f package-lock.json ] && npm ci || npm install; } && npm run build )

# ---------- 6. 初始化数据库（按配置创建数据库） ----------
echo "▶ 初始化数据库 schema"
python -c "from src.database import init_db; init_db()"

echo ""
echo "✅ 环境就绪。启动："
echo "    bash scripts/run_mac.sh"
echo "  然后访问 http://127.0.0.1:8000"
echo "  如需管理员，在 src/.env 配置专属邮箱与随机初始密码后启动。"
