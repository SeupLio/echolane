# 🏮 回声里 · EchoLane

**一个由活态 AI 数字人、动态四维关系网与嵌入式社交小游戏驱动的 16-bit 像素微缩社区。**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Async%20%2B%20WS-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)
![Tailwind](https://img.shields.io/badge/Tailwind%20CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-WAL%20Zero--Config-003B57?logo=sqlite&logoColor=white)
![LLM](https://img.shields.io/badge/LLM-OpenAI%20Compatible%20%2B%20Mock-F59E0B)

> **📌 项目说明（个人练手项目）**
> 本仓库是一个**个人练手与黑客松原型探索项目**，用于实践「多智能体社会仿真 × 动态关系图谱 × 真人破冰轻社交游戏」的全栈工程落地。
> 当前版本已打通前后端完整交互闭环，并内置了**无需 API Key 的离线 Mock 演练引擎**，开箱即可体验全部核心玩法；同时也已预留通用 **OpenAI 兼容协议** 接口，可随时接入任意主流大模型。项目仍在持续折腾与迭代中，欢迎 Star、Fork 或提 Issue 交流想法！

---

## ✨ 为什么做《回声里》？

大多数 AI NPC / AI 小镇 Demo 往往存在两个问题：要么像“看蚂蚁”一样只能上帝视角旁观，要么沦为 1v1 孤立聊天框。

**《回声里》尝试探索另一个问题：当智能体拥有自己的生活、秘密和脾气时，它们能否反过来成为「真人与真人之间破冰的催化剂」？**

在这里，你和街坊说的每一句话都不会石沉大海——它会在 **NPC↔NPC、NPC↔玩家、玩家↔玩家** 的不对称关系网里发酵、失真传播，最终把真人玩家和活灵活现的 AI 邻居一起拉到老街桌游吧的同一张牌桌上。

---

## 🎮 核心特性一览

### 1. 16-bit 像素微缩街区 & 动画像素小人
- **纯 Canvas 2D 整数倍清晰像素场景**（`384 × 256` 虚拟像素 `2×` 近邻放大）：涵盖 **失眠咖啡馆、老街桌游吧、旧物杂货铺、街角公告栏广场** 四大据点，配齐瓦片屋顶、条纹雨棚、霓虹灯牌、红灯笼、动态水花喷泉、烟囱雾气与白天 / 傍晚 / 深夜三态氛围光影。
- **8 套 `16 × 20` 像素小人精灵**：自带待机眨眼、四帧迈步摆臂、左右朝向翻转、招牌随身道具及沿青石板街道寻路，且全站头像与关系星图节点统一采用像素小人形象。

### 2. 认知隔离的活态 AI 住民
每位初始住民都内置了**性格缺陷、隐藏秘密、私密日记与独立认知账本（`ACTOR_KNOWLEDGE`）**——NPC 只能谈论自己真正听说过的消息，彻底杜绝“全知剧透”：

| 住民 | 常驻据点 | 性格与定位 | 内置秘密/暗线 |
| :--- | :--- | :--- | :--- |
| **阿哲** | ☕ 失眠咖啡馆 | 嘴毒心软、死要面子的咖啡主理人 | 咖啡馆连亏三月下周房租告急，嘴上硬撑要转型夜咖 |
| **林姨** | 🪧 街角公告栏 | 嗓门大、藏不住秘密的热心包租婆 & 撮合王 | 悄悄拒掉了高价抢租咖啡馆的连锁奶茶店，暗中护短 |
| **小满** | 🎲 老街桌游吧 | 慢热社恐插画师，高信任后极度护短 | 公告栏匿名连载讽刺漫画的画手「夜猫子」正是她本人 |
| **老周** | 🏮 旧物杂货铺 | 精明油滑、信奉等价交换的前调查记者 | 箱底锁着老街改造旧档案，且握着小满马甲的把柄 |

### 3. 动态四维不对称关系星图（Cytoscape.js）
- 任意两人之间的连接为**有向不对称边**（`A → B` 与 `B → A` 独立计算），记录 **亲密度 / 信任度 / 摩擦张力 / 人情把柄 / 动态标签**。
- 支持一键切换 **「玩家迷雾视角」** 与 **「上帝全知视角」**，实时查看八卦传播时的边色渐变（鎏金挚友 / 青绿信任 / 琥珀摩擦 / 绯红猜忌）与光脉冲动画，并在上帝视角偷看 NPC 私密日记与失真传闻对比。

### 4. 真人联机 × AI 局主破冰 & 《回声早报》
- 支持多浏览器标签页/局域网双人实时同屏逛街与聊天；当多名真人入驻后，AI 局主（如林姨）会根据兴趣标签自动拉起 **「2 真人 + 1 NPC」破冰小群** 暖场。
- 跨日自动生成复古排版 **《回声早报》**，点名播报昨日真人玩家与街坊的恩怨战绩，提供全服共享吃瓜话题。

### 5. 两款与大世界关系网双向联动的小游戏
- **🎲 《谁在说谎》**：从街区真实事实与失真流言中动态抽卡开局；AI 根据对你的信任/张力值决定护短还是带头拆台；支持**牌桌悄悄话**（给低信任或大嘴巴林姨发悄悄话会被当场公屏反水抖出！），散局恩怨反写回关系星图。
- **📢 《偏见传话筒》**：写下一句普通街区见闻，经各位街坊性格滤镜逐棒添油加醋传歪，全民指认幕后 **「最大造谣王」**；最终诞生的离谱谣言会直接写入街区事实库，供后续早报与《谁在说谎》复用。

---

## 🏗 系统架构

采用 **快慢双通道解耦** 与 **单进程零重型依赖** 设计：对话先走快车道流式推送保证低延迟，落盘后后台异步裁决关系变化与涟漪传播，并通过 WebSocket 实时驱动前端星图动画。

```mermaid
flowchart LR
    subgraph Frontend["前端 SPA (React 19 + Vite + Tailwind v4)"]
        Canvas["16-bit 像素街区 Canvas"]
        Graph["Cytoscape 不对称关系星图"]
        Panels["流式聊天 / 检视器 / 双款小游戏"]
    end

    subgraph Backend["后端服务 (FastAPI + asyncio)"]
        WS["WebSocket Hub & REST API"]
        Chat["快车道流式对话 + 慢车道异步裁决"]
        Sim["八卦失真涟漪 / 昼夜仿真 / AI破冰"]
        Games["小游戏确定性状态机 (谁在说谎 / 偏见传话筒)"]
    end

    subgraph DataLLM["持久化与模型网关"]
        DB["SQLite WAL (11张表 · 认知隔离账本)"]
        LLM["OpenAI 兼容双模型路由 / 离线 Mock 引擎"]
    end

    Frontend <-->|"HTTP + WS"| WS
    WS <--> Chat
    WS <--> Sim
    WS <--> Games
    Chat <--> DB
    Sim <--> DB
    Games <--> DB
    Chat --> LLM
    Sim --> LLM
    Games --> LLM
```

---

## 🚀 快速开始（免 API Key 即可完整试玩）

### 环境要求
- **Python 3.11+** 及包管理工具 [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** 及 `npm`

### 方式一：一键开发启动（推荐，前后端热重载）

**macOS / Linux：**
```bash
git clone https://github.com/SeupLio/echolane.git
cd echolane
chmod +x scripts/dev.sh
./scripts/dev.sh
```

**Windows (PowerShell)：**
```powershell
git clone https://github.com/SeupLio/echolane.git
cd echolane
.\scripts\dev.ps1
```

启动后访问 **`http://localhost:5173`** 即可进入街区！

### 方式二：单端口构建运行（适合局域网双设备联机演示）
```bash
cd frontend && npm install && npm run build
cd ../backend && uv sync && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```
浏览器打开 **`http://127.0.0.1:8000`**（或同局域网 `<本机IP>:8000`）即可零跨域直连。

---

## 🧭 推荐 3 分钟试玩路线

1. **拎包入住**：选一个像素小人形象与兴趣标签进入街区（默认运行在 `Mock 演练模式`，无需配置任何 Key）。
2. **用分类快捷选项触发剧情**：点击失眠咖啡馆的像素小人 **阿哲** 或右侧聊天栏，试试点选不同分类的快捷话题（如先追问房租看星图信任暴跌变红，再向他揭露“林姨推掉高价奶茶店”触发解开心结反转！）。
3. **观察八卦失真与涟漪脉冲**：点右上角 **【演示 & 模型】** → 强制触发「林姨与阿哲咖啡馆碰面」，观察右侧星图脉冲与 **【日记 & 秘密】** 面板里被林姨添油加醋后的失真版本。
4. **双标签页真人联机**：再开一个浏览器标签页用不同昵称登录「玩家 B」，点击 **【触发 AI 破冰建群】**，看林姨自动把两位真人拉进 3 人群暖场！
5. **桌游吧畅玩两款小游戏**：点顶栏 **🎲 谁在说谎**（试试在讨论阶段给林姨发悄悄话看她当场反水！）与 **📢 偏见传话筒**（体验原话传歪与抓捕造谣王）。

---

## 🔌 接入真实大模型（通用 OpenAI 兼容协议）

后端网关已兼容任意支持 OpenAI Chat Completions 协议的服务商（OpenAI、DeepSeek、Gemini OpenAI Endpoint、通义千问 Qwen、OpenRouter、本地 Ollama/vLLM 等），并支持快/慢双模型分别路由：

- **网页内热切换（推荐）**：点击顶栏右上角 **【演示 & 模型】 → 【🔌 OpenAI 协议模型配置】**，切换为 `Live 真实大模型` 并填写 `Base URL`、`API Key` 与模型名，保存即生效。
- **通过 `.env` 配置**：复制 `backend/.env.example` 为 `backend/.env`，修改 `LLM_MODE=live` 并填入对应参数。

---

## 📂 目录结构

```text
echolane/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI REST 路由与 WebSocket Hub
│   │   ├── db/             # SQLite WAL 异步模型与 Day 0 种子世界
│   │   ├── game/           # 《谁在说谎》与《偏见传话筒》状态机
│   │   ├── llm/            # OpenAI 兼容网关、Prompt 模板与 Mock 引擎
│   │   ├── services/       # 聊天、关系图谱、八卦涟漪、昼夜仿真与早报
│   │   └── main.py         # 应用入口与后台心跳
│   ├── tests/              # 端到端集成测试 (pytest)
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── components/     # 像素街区、Cytoscape 星图、聊天、检视器、双游戏弹窗
│       ├── services/       # REST 客户端与自动重连 WebSocket
│       ├── stores/         # Zustand 全局状态
│       └── utils/          # 16-bit 像素精灵引擎 & 像素地图渲染器
└── scripts/                # dev.sh (macOS/Linux) 与 dev.ps1 (Windows)
```

---

## 🧪 测试与校验

```bash
# 后端端到端集成测试（覆盖认知隔离、关系裁决、八卦失真、AI破冰、两款小游戏反写与早报）
cd backend && uv run pytest -v

# 前端 TypeScript 严格检查与生产构建
cd frontend && npm run build
```

---

## 🗺 已知局限与后续计划（Roadmap）

作为个人练手项目，目前仍有不少可以继续打磨的空间：
- [ ] 接入真实大模型后的深度 Prompt 压测与多角色口癖微调
- [ ] 支持玩家自定义创建/领养新的像素 AI 住民
- [ ] 为 NPC 增加语音合成（TTS）与环境背景白噪音（咖啡机声、雨声、酒馆轻音乐）
- [ ] 新增第 3 款深度玩法《深夜悬案 · 10 分钟微剧本杀》

---

## 📄 开源与交流

本项目仅作个人学习、技术实验与创意原型交流使用，代码遵循 **MIT License** 开源。如果你对 AI Agent 社交仿真或像素互动社区感兴趣，欢迎提 Issue 或一起讨论！
