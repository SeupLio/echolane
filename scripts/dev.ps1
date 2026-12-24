# EchoLane (回声里) Windows PowerShell 一键开发启动脚本
# 适用路径示例：E:\Gemini\26-12\echolane
# 用法：在仓库根目录运行 .\scripts\dev.ps1

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"

Write-Host "🏮 正在启动《回声里 · EchoLane》本地全栈开发环境..." -ForegroundColor Yellow

# 自动初始化 .env（默认 LLM_MODE=mock 免 Key 可直接试玩）
$EnvFile = Join-Path $BackendDir ".env"
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $BackendDir ".env.example") $EnvFile
    Write-Host "已生成 backend\.env（默认 Mock 演练模式，可在网页右上角【演示 & 模型】随时热切换 OpenAI 协议 Key）" -ForegroundColor Cyan
}

# 同步依赖
Write-Host "[1/3] 同步 Python 后端依赖 (uv sync)..." -ForegroundColor Green
Push-Location $BackendDir
uv sync
Pop-Location

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[2/3] 安装前端依赖 (npm install)..." -ForegroundColor Green
    Push-Location $FrontendDir
    npm install
    Pop-Location
}

Write-Host "[3/3] 启动 FastAPI (8000) 与 Vite (5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$BackendDir'; uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$FrontendDir'; npm run dev"

Write-Host "✅ 已打开前后端窗口！请访问：http://localhost:5173 （再开一个标签页可双人实时联机）" -ForegroundColor Yellow
