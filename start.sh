#!/usr/bin/env bash
# 一键启动：后端 (8765) + 前端 (5173)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"

echo "==> 准备后端虚拟环境..."
cd "$HERE/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt

echo "==> 初始化数据库（如果尚未初始化）..."
if [ ! -f demo.db ]; then
  .venv/bin/python -m app.init_data
fi

echo "==> 启动后端 (http://127.0.0.1:8765) ..."
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8765 > "$HERE/backend.log" 2>&1 &
BACKEND_PID=$!
echo "    backend PID=$BACKEND_PID, log=$HERE/backend.log"

echo "==> 安装前端依赖（首次较慢）..."
cd "$HERE/frontend"
if [ ! -d node_modules ]; then
  npm install
fi

echo "==> 启动前端 (http://localhost:5173) ..."
echo "    医生端：http://localhost:5173/doctor"
echo "    患者端：http://localhost:5173/patient （需医生先发起邀请获得 token 链接）"
echo "    Demo 账号：13800138000 / demo1234"
echo
echo "Ctrl+C 同时停止前后端"
trap "kill $BACKEND_PID 2>/dev/null" EXIT
npm run dev
