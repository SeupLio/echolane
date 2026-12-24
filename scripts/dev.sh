#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "🏮 正在启动《回声里 · EchoLane》本地全栈开发环境..."

if [ ! -f "$BACKEND_DIR/.env" ]; then
  cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
  echo "已生成 backend/.env（默认 Mock 演练模式，可在网页右上角【演示 & 模型】随时热切换 OpenAI 协议 Key）"
fi

(cd "$BACKEND_DIR" && uv sync)
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  (cd "$FRONTEND_DIR" && npm install)
fi

cleanup() {
  echo "正在停止前后端服务..."
  kill "${BACK_PID:-}" "${FRONT_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(cd "$BACKEND_DIR" && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
BACK_PID=$!

(cd "$FRONTEND_DIR" && npm run dev) &
FRONT_PID=$!

echo "✅ 启动成功！浏览器访问：http://localhost:5173 （再开一个标签页即可双人实时联机）"
wait
