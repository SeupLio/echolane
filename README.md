# 回声里 · EchoLane

> **AI 活态住民驱动的多维社交关系网与轻娱乐微社区**
> 对应黑客松赛道：**屏端相遇 · 社交与游戏**（*“智能体成为对话对象后，人与人的连接会变成什么样？”*）

---

## 核心特色

1. **16-bit 像素风微缩街区与像素小人（HTML5 Canvas）**：失眠咖啡馆、老街桌游吧、旧物杂货铺、街角公告栏四大像素据点（带瓦片屋顶、条纹雨棚、霓虹灯牌、红灯笼、动态喷泉、烟囱雾气与夜幕萤火虫）；8 套 16×20 像素小人精灵带眨眼、四向迈步帧与沿街寻路。
2. **认知隔离的 AI 数字人**：阿哲、林姨、小满、老周各自拥有独立性格缺陷、隐藏秘密、私密日记与 `ACTOR_KNOWLEDGE` 认知账本（杜绝剧透自己没听过的秘密）；每位 NPC 配备 8 条分类快捷对话选项，零 Key 下即可体验多分支互动。
3. **动态四维不对称关系星图（Cytoscape.js）**：像素小人节点 + 亲密度 / 信任度 / 摩擦张力 / 人情把柄四维有向边实时演化；支持**玩家迷雾视角 / 上帝全知视角**切换与八卦传播脉冲动效。
4. **AI 局主真人破冰**：多真人同时在线时，AI 住民（如林姨）依据兴趣标签与互动上下文自动拉起 **「2 真人 + 1 NPC」破冰小群**，并每日生成点名真人的复古《回声早报》。
5. **双款关系网联动社交小游戏**：
   - **🎲 《谁在说谎》**：从街区事实与失真流言抽卡博弈，支持牌桌悄悄话与低信任/大嘴巴当场反水拆台，散局恩怨反写关系网；
   - **📢 《偏见传话筒》**：写下原始见闻经街坊性格滤镜层层传歪，全民指认幕后【最大造谣王】，诞生的新谣言自动流入街区事实库与早报！
6. **通用 OpenAI 兼容协议 + 零 Key Mock 模式**：支持任意 OpenAI 兼容厂商（OpenAI / DeepSeek / Gemini OpenAI Endpoint / Qwen / OpenRouter / Ollama），且内置离线 `mock` 演练引擎，支持在前端右上角【演示 & 模型】面板实时热切换。

---

## 快速开始（Windows `E:\Gemini\26-12` 与 macOS 通用）

### 环境要求
- Python `>= 3.11` 与 [`uv`](https://docs.astral.sh/uv/)
- Node.js `>= 20` 与 `npm`

### 方式 A：一键开发启动（推荐，前后端热重载）

**Windows (PowerShell)**：
```powershell
cd E:\Gemini\26-12\echolane
.\scripts\dev.ps1
```

**macOS / Linux**：
```bash
cd /path/to/echolane
chmod +x scripts/dev.sh
./scripts/dev.sh
```

启动后访问 **`http://localhost:5173`**（再开第二个浏览器标签页用另一个昵称登录，即可体验双人同屏联机 + AI 自动破冰建群 + 同桌《谁在说谎》！）。

### 方式 B：单端口生产/演示模式（适合局域网双设备演示）
```bash
cd frontend && npm run build
cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```
访问 **`http://127.0.0.1:8000`**（或同局域网 IP:8000）即可零跨域直连！

---

## 接入任意 OpenAI 兼容大模型

有两种方式（任选其一）：
1. **网页热配置（最方便）**：点击顶栏右上角 **【演示 & 模型】 → 【🔌 OpenAI 协议模型配置】**，选择 `Live 真实大模型`，填入任意兼容 OpenAI 协议的 `Base URL`、`API Key` 与快/强模型名，保存即刻生效。
2. **环境变量配置**：复制 `backend/.env.example` 为 `backend/.env`，将 `LLM_MODE=live` 并填入你的接口配置。

---

## 自动化测试

```bash
# 后端端到端集成测试（认知隔离、流式对话、八卦失真、AI破冰、完整3轮游戏反写、早报生成）
cd backend && uv run pytest -v

# 前端 TypeScript 严格校验与构建
cd frontend && npm run build
```
